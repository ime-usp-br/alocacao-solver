# Infraestrutura e Regras do Worker

Este microserviço opera como executor matemático efêmero dentro da rede interna
privada, ao lado da aplicação Laravel. Esta página descreve o estado real da
memória compartilhada, do trabalhador de fila, das notificações de retorno, do
varredor de órfãos e do diagnóstico operacional. Os módulos de produção
envolvidos são `app/worker/tasks.py`, `app/worker/processor.py` e
`app/worker/sweeper.py`. Referências de linha abaixo correspondem ao commit
auditado.

## 1. Stack Tecnológica

- **Imagem Base (Obrigatória):** `python:3.14-slim-trixie` — Debian Trixie —
  em **estágio único** de build (`Dockerfile`), sem multi-stage.
  - *Nota Crítica:* Não utilizar Alpine Linux, pois a compilação de binários C++
    embarcados no OR-Tools via Alpine gera quebras e lentidão no build.
  - **Usuário de execução:** o `Dockerfile` não declara `USER`; o container roda
    com o usuário padrão do root, ou seja, **sem usuário restrito** (ver `DTC-013`
    e a Seção 11).
- **Gerenciador de Ambientes e Dependências:** `poetry` (`pyproject.toml`).
- **Framework de API:** `fastapi` e `uvicorn`, com validação `pydantic` v2.
  A imagem sobe dois processos Uvicorn (`--workers 2`).
- **Fila e Background Jobs:** `rq` (Redis Queue), executado por um **trabalhador
  serial em instância única** (`docker-compose.prod.yml`, serviço `worker`,
  `command: ["rq", "worker"]`).
- **Engine Matemática:** Google OR-Tools CP-SAT, resolvido em passo único por
  `app/solver/engine.py:run_solver`.
- **Nomes fixos de containers (`docker-compose.prod.yml`):** `alocacao-redis`
  (serviço `redis`), `alocacao-api` (serviço `api`), `alocacao-worker` (serviço
  `worker`, serial) e `alocacao-sweeper` (serviço `sweeper`, processo varredor).
  Os quatro serviços usam `restart: unless-stopped`; somente o `api` publica
  porta no host.

### 1.1 Inventário de Variáveis de Ambiente

Todas as variáveis efetivamente lidas pelo código Python e pelos arquivos de
composição, com os valores padrão reais:

| Variável | Lida em | Padrão no código | Padrão no compose / `.env.example` |
|---|---|---|---|
| `REDIS_URL` | `app/api/dependencies.py:6`, `app/worker/tasks.py:31`, `app/worker/sweeper.py:29` | `redis://localhost:6379/0` | `.env.example`: `redis://redis:6379` (nome do serviço no compose) |
| `SWEEP_INTERVAL_SECONDS` | `app/worker/sweeper.py:30` | `30` (segundos) | `docker-compose.prod.yml:64` (`${SWEEP_INTERVAL_SECONDS:-30}`) |
| `CP_SAT_NUM_SEARCH_WORKERS` | `app/solver/engine.py:141` | `4` | `docker-compose.prod.yml:48` e `.env.example`: `4` |
| `CP_SAT_MAX_MEMORY_MB` | `app/solver/engine.py:146` | ausente (sem teto quando não definido) | `docker-compose.prod.yml:49` e `.env.example`: `3500` |
| `API_HOST_PORT` | Somente `docker-compose.prod.yml:21` (não lida pelo Python) | — | `docker-compose.prod.yml:21` (`${API_HOST_PORT:-8015}`) e `.env.example`: `8015` |
| `WORKER_MEM_LIMIT` | Somente `docker-compose.prod.yml:45` (não lida pelo Python) | — | `docker-compose.prod.yml:45` e `.env.example`: `4g` |
| `WORKER_MEMSWAP_LIMIT` | Somente `docker-compose.prod.yml:46` (não lida pelo Python) | — | `docker-compose.prod.yml:46` e `.env.example`: `4g` |

- **Diferença de `REDIS_URL`:** o código assume `redis://localhost:6379/0`
  quando a variável não está definida, enquanto `.env.example` fornece
  `redis://redis:6379` para o ambiente de containers. Em containers o valor do
  `.env` é obrigatório, pois `localhost` apontaria para o próprio container.
- **`SWEEP_INTERVAL_SECONDS`:** controla apenas o intervalo do processo
  varredor (`python -m app.worker.sweeper`) e não é lida pela API nem pelo
  trabalhador RQ.
- **Não há variável para `job_timeout`:** ele é calculado em código
  (`time_limit_seconds + 180`, Seção 7).

## 2. Mapa Canônico das Chaves na Memória Compartilhada

O estado operacional vive exclusivamente no Redis. As cinco chaves usadas pelo
fluxo de produção são:

| Chave | Produtores | Consumidores | Expiração (TTL) |
|---|---|---|---|
| `result:{job_id}` | `app/worker/processor.py:_save_result_to_redis`, chamado por `app/worker/tasks.py:process_job` (sucesso e exceção), por `app/worker/tasks.py:on_job_failure` e por `app/worker/sweeper.py:_handle_orphan` | `app/api/routes.py:get_result` (rota de resgate) e as verificações de idempotência do `on_job_failure` e do varredor | **86400 s** (24 horas) |
| `job_meta:{job_id}` | `app/worker/tasks.py:_register_job_meta` (início do `process_job`) | `app/worker/sweeper.py:_sweep_once` e `_handle_orphan` | **86400 s**, removido no `finally` do `process_job` |
| `progress:job_{job_id}` | `app/solver/callbacks.py:StopAwareCallback._report_progress` (faixa parcial) e `app/worker/tasks.py:process_job` (marco de 100% ao final) | Frontend/Laravel via `progress_webhook_url` e leitura direta por clientes internos | **3600 s** |
| `stop_job:{job_id}` | `app/api/routes.py:stop_job` (rota `POST /api/v1/jobs/{job_id}/stop`) | `app/solver/callbacks.py:StopAwareCallback._check_stop` | **3600 s** |
| `job_alive:{job_id}` | Thread heartbeat de `app/worker/tasks.py:_start_heartbeat` | `app/worker/sweeper.py:_sweep_once` | **30 s**, renovados a cada **15 s** |

- **Sinal de vida:** `job_alive` usa `SETEX` com 30 s e é renovado a cada 15 s
  (`app/worker/tasks.py:35-36`). Se o *work-horse* morrer de forma abrupta
  (SIGKILL/OOM), a thread daemon morre, a chave expira e o varredor conclui que o
  job está órfão.
- **Sem expurgo sob demanda:** não existe rotina nem rota de expurgo manual. A
  única saída de dados é a expiração automática acima; `job_meta` e `job_alive`
  também são apagados no `finally` do `process_job` (`_cleanup_job_meta`). Logo,
  a retenção é integralmente por **sem expiração manual e sem política de
  expurgo sob demanda**.
- **Metadados:** `job_meta` guarda `webhook_url` e `progress_webhook_url` em
  JSON, sobrevivendo ao sinal de vida para que o varredor consiga notificar o
  Laravel após a morte do trabalhador (`app/worker/tasks.py:75-91`).
- **Redis sem senha:** o serviço (`redis:7-alpine`) não configura `requirepass`;
  a proteção é a rede privada e o volume persistente `redis_data`. O volume não
  possui teto de memória explícito (`maxmemory`) no compose de produção.

## 3. Ciclo de Vida do Job (`app/worker/tasks.py:process_job`)

`app/api/routes.py:solve` cria um `job_id` novo (sem deduplicação), enfileira
`process_job` com `on_failure=on_job_failure` e retorna `202 Accepted`. No
trabalhador:

1. O payload é validado por `SolveRequest` e convertido pelos helpers de
   `app/worker/processor.py` (formato de dias e referências falham aqui,
   assincronamente).
2. `_register_job_meta` grava `job_meta:{job_id}` (86400 s) e
   `_start_heartbeat` inicia a renovação de `job_alive:{job_id}`.
3. `StopAwareCallback` é criado com `progress_offset=15.0` e
   `progress_scale=70.0`, e `run_solver` executa o CP-SAT.
4. Em sucesso, `_build_solve_response` monta o payload, `_save_result_to_redis`
   grava `result:{job_id}` (86400 s), `progress:job_{job_id}` é reescrito com
   **100%** (3600 s) e o webhook de resultado é disparado.
5. Em exceção, o `except Exception` monta `SolveErrorResponse`, grava
   `result:{job_id}` e tenta o webhook de erro. O worker nunca "morre calado".
6. O `finally` sinaliza a thread, apaga `job_alive`/`job_meta` e fecha a conexão.

## 4. Progresso e Interrupção Cooperativa (`app/solver/callbacks.py`)

- **Progresso parcial:** `on_solution_callback` calcula
  `15 + (elapsed / time_limit_seconds) * 70`, limitado à faixa de **quinze a
  oitenta e cinco por cento**, grava `progress:job_{job_id}` (3600 s) e, quando
  há `progress_webhook_url`, abre uma thread daemon por notificação com timeout
  de **3 s**.
- **Marco de 100%:** gravado apenas no Redis por `process_job` ao final
  (`app/worker/tasks.py:199-205`), sem webhook de progresso.
- **Parada em melhor esforço:** `_check_stop` consulta `stop_job:{job_id}`
  somente quando o solucionador encontra uma nova solução intermediária; ao
  detectar o sinal, marca `was_stopped` e chama `self.StopSearch()`. A rota de
  parada **não cancela jobs na fila** e não remove o job do RQ — apenas sinaliza.
- **Resgate:** `GET /api/v1/jobs/{job_id}/result` lê `result:{job_id}` por **24
  horas** (86400 s), devolvendo `425 Too Early` enquanto o job não terminou e
  `404` quando o resultado expirou.

## 5. Notificações de Retorno (Webhooks)

O protocolo é de **tentativa única**, sem assinatura criptográfica e sem
retentativas:

- **Resultado final:** `app/worker/processor.py:_send_webhook` usa
  `httpx.Client(timeout=10.0)` e `raise_for_status()`. Falhas de rede
  (`httpx.RequestError`) e HTTP 4xx/5xx são isoladas e apenas registradas; não
  alteram o resultado já gravado no Redis.
- **Progresso:** `app/solver/callbacks.py:_send_progress_webhook` usa
  `httpx.post(..., timeout=3.0)` em thread paralela, na faixa de 15% a 85%;
  falhas são silenciosas no fluxo do CP-SAT.
- **Egress sem allowlist (vetor SSRF):** o trabalhador, o varredor e o callback
  disparam requisições **diretamente para os endereços informados no payload,
  sem lista interna de restrição de destinos no código** e sem validação de
  esquema/host. A mitigação é de infraestrutura: os containers devem ter
  **controle de saída** restrito ao servidor da aplicação principal por
  **firewall**/regra de egress, conforme `DTC-005`, `CTN-007` e `RRS-001`.
- **Implicação de fronteira:** como o destino é fornecido pelo cliente, a
  restrição de saída (e não o código) é o que impede o uso do serviço como proxy
  para a rede interna.

## 6. Varredor de Órfãos e Escrita Terminal (`app/worker/sweeper.py`)

- **Processo separado:** `python -m app.worker.sweeper` roda em container próprio
  (`alocacao-sweeper`) e sobrevive à morte do *work-horse*.
- **Ciclo:** `main` chama `_sweep_once` a cada `SWEEP_INTERVAL_SECONDS`
  (padrão **30 s**). A varredura percorre `job_meta:*`; se `job_alive` não existe
  e `result` também não, o job é órfão. Se há resultado, apenas remove
  `job_meta`. Se há órfão, `_handle_orphan` grava um `SolveErrorResponse`
  ("abortado pelo sistema, provável OOM"), dispara o webhook de erro e apaga
  `job_meta`.
- **Três escritores de `result:{job_id}`:** (1) `app/worker/tasks.py` no caminho
  de sucesso, (2) `app/worker/tasks.py` no `except` de falha geral (e também em
  `on_job_failure`, o callback de falha da fila) e (3) `app/worker/sweeper.py` no
  tratamento do órfão.
- **Verificação não atômica:** tanto `on_job_failure` (`exists` antes de gravar)
  quanto o varredor (`exists` antes de tratar o órfão) checam a existência prévia
  de resultado, mas a checagem e a escrita são operações separadas. Não há
  `SET NX` nem **trava atômica** de exclusividade.
- **Risco residual aceito:** existe a janela em que um erro tardio (fila ou
  varredor) pode sobrescrever um resultado de sucesso com erro. O risco é
  formalmente aceito em `RRS-002` e mitigado pela persistência do resultado por
  24 horas e pela consulta ativa do Laravel à rota de resgate (`DTC-008`).

## 7. Capacidade, Timeout e Proteção de Memória

- **`job_timeout`:** calculado em `app/api/routes.py:solve` como
  **`job_timeout = time_limit_seconds + 180`** (margem de **180 s** para build do
  modelo, I/O e encerramento). Sem isso o RQ aplicaria o default de 180 s e
  mataria o *work-horse* antes do CP-SAT concluir.
- **Processamento serial:** a fila é atendida por uma única instância de
  trabalhador; o paralelismo ocorre dentro do *solve* (workers do CP-SAT), não
  entre jobs.
- **Envelope de memória:** container do worker limitado a **4 GB**
  (`WORKER_MEM_LIMIT=4g` / `memswap_limit`), teto de **3500 MB** para o CP-SAT
  (`CP_SAT_MAX_MEMORY_MB`) e **4 fluxos paralelos** de busca
  (`CP_SAT_NUM_SEARCH_WORKERS`). O teto de 3500 MB deve permanecer menor que o
  limite de 4 GB para que o CP-SAT encerre de forma controlada (retornando
  `FEASIBLE`) antes do OOM killer matar o container.

## 8. Saúde e Configuração da Memória Compartilhada

- **Rota de saúde estática:** `GET /health` (`app/api/routes.py:health_check`)
  retorna sempre `{"status": "ok"}`. Ela **não testa a conexão com o Redis** nem
  o estado da fila; um Redis indisponível não altera a resposta.
- **Valor padrão divergente:** `app/api/dependencies.py:6`,
  `app/worker/tasks.py:31` e `app/worker/sweeper.py:29` usam
  `REDIS_URL` com default `redis://localhost:6379/0`, enquanto `.env.example`
  define `redis://redis:6379` (nome do serviço no compose). Em containers, o
  valor do `.env` é obrigatório.
- **Persistência:** o Redis usa o volume nomeado `redis_data`, sem política
  explícita de teto de memória; a persistência é a padrão da imagem.

## 9. Retenção, Calibração Local e Pendências Externas

- **Retenção automática:** conforme a matriz da Seção 2, resultado e metadados
  expiram em 86400 s (24 horas), progresso e parada em 3600 s, e o sinal de vida
  em 30 s renovados a cada 15 s. O serviço não oferece expurgo sob demanda.
- **Armazenamento local de calibração (`DOS-004`, `PLN-003`):** o utilitário
  offline `scripts/optuna_calibrate.py:load_payloads` lê payloads institucionais
  reais de `tmp/optuna_payloads/*.json` (default do argumento `--payload-dir`) e
  o script também persiste artefatos em `tmp/optuna_best_weights.json`. O
  diretório `/tmp` é ignorado pelo controle de versão (`.gitignore`); portanto,
  os payloads ficam **fora do controle de versão e sem política de retenção, sem
  expiração e sem expurgo**. A ratificação dessa natureza (inventário e decisão
  de manter, sintetizar ou excluir) é pendência externa **`PND-013`**, vinculada
  à ratificação do papel de operador em **`PND-004`**. O script é offline, não
  integra a imagem de produção e não passa por Redis, fila ou webhook.
- **Escopo de dados:** o fluxo de produção não trata dados pessoais; opera sobre
  identificadores institucionais e contagens agregadas de demanda. A guarda
  histórica por período letivo é do Laravel.

## 10. Operação e Diagnóstico por Logs (stdout)

Todo diagnóstico é feito por **logs em saída padrão** (`stdout`/`stderr`),
coletados pelo Docker. Não há arquivo de log próprio nem endpoint de telemetria.

| Situação | Origem | Mensagem típica |
|---|---|---|
| Webhook de resultado com HTTP 4xx/5xx | `app/worker/processor.py:_send_webhook` | `Webhook retornou HTTP <status> para <url>: <corpo>` |
| Falha de rede no webhook de resultado | `app/worker/processor.py:_send_webhook` | `Falha de rede ao enviar webhook para <url>.` |
| Webhook de erro falhou (`process_job`/`on_job_failure`) | `app/worker/tasks.py` | `Webhook ... falhou para job <id>, mas resultado está no Redis.` |
| Falha ao renovar o sinal de vida | `app/worker/tasks.py:_start_heartbeat` | `Heartbeat falhou para job <id>.` |
| Varredura sem órfãos / com órfãos | `app/worker/sweeper.py:main` | `Sweeper: <n> job(s) órfão(s) detectado(s).` |
| Erro no ciclo de varredura | `app/worker/sweeper.py:main` | `Sweeper: erro no ciclo de varredura.` (com traceback) |
| Webhook de progresso rejeitado | `app/solver/callbacks.py:_send_progress_webhook` | `Webhook de progresso retornou <status> para job <id>` |

Comandos de inspeção:

```bash
docker compose -f docker-compose.prod.yml logs -f worker
docker compose -f docker-compose.prod.yml logs -f sweeper
docker compose -f docker-compose.prod.yml logs -f api
docker logs alocacao-worker --tail 200
```

- **Conteúdo de terceiros:** os logs incluem a URL de destino e o corpo de
  resposta dos webhooks fornecidos pelo Laravel, além do `trace` das exceções.
  Por isso deve haver **restrição de acesso** aos logs dos containers, e a pilha
  técnica contida no contrato de erro **não deve ser exibida** diretamente ao
  usuário final. O Laravel é quem decide o que expor.
- **Baseline da suíte:** 99 testes aprovados (`poetry run pytest`) e
  `poetry run ruff check .` limpo no commit auditado. O script de calibração
  (`optuna`) não é exercitado pela imagem de produção.

## 11. Segurança e Fronteira de Confiança

- **Rede interna privada obrigatória:** o serviço não possui autenticação
  nativa, autorização por posse de job, allowlist de webhooks nem rate limit.
  Deve operar **exclusivamente em rede interna privada**, protegido por
  **firewall** e regras de bloqueio de borda, vedada a exposição pública direta
  das portas.
- **Egress:** a saída dos containers deve ser restrita ao servidor da aplicação
  principal; sem isso, o destino arbitrário de webhook vira vetor SSRF.
- **Sem senha no Redis:** a instância `redis:7-alpine` não define `requirepass`;
  a memória compartilhada roda **sem senha/sem autenticação**, aceitável apenas
  sob isolamento de rede de containers (`RRS-001`).
- **Sem usuário restrito:** os containers da API, do worker e do varredor são
  construídos a partir do mesmo `Dockerfile`, que **não declara `USER`** e
  portanto executam como **root** — a mitigação é o isolamento da rede, não o
  privilégio reduzido (ver `DTC-013`).
- **Publicação de porta sem TLS nativo:** o compose de produção publica
  `${API_HOST_PORT:-8015}:8000` no host (Seção 1.1) e o Uvicorn serve HTTP puro,
  **sem TLS nativo**. Essa exposição só é aceitável sob a diretriz de rede
  interna privada (`INV-004`, `DOS-018`), com firewall/bloqueio de borda.
- **Idioma:** todas as mensagens — HTTP, webhooks, logs e erros — são emitidas
  exclusivamente em língua portuguesa.
- **Risco residual:** ausência de autenticação/allowlist (`RRS-001`) e entrega
  única com escrita terminal sem trava atômica (`RRS-002`) são riscos
  formalmente aceitos sob a operação em rede privada e a rota de resgate de 24
  horas.

## 12. Dependências Fixadas e Baseline Executável

### 12.1 Pacotes diretos travados para Python 3.14

Versões exatas conforme `poetry.lock` (manifesto `pyproject.toml` exige
`>=3.14,<3.15`):

| Grupo | Pacote | Versão travada |
|---|---|---|
| main | `fastapi` | `0.136.1` |
| main | `uvicorn` | `0.46.0` |
| main | `redis` | `7.4.0` |
| main | `rq` | `2.8.0` |
| main | `ortools` | `9.15.6755` |
| main | `pydantic` | `2.13.3` |
| main | `httpx` | `0.28.1` |
| main | `optuna` | `4.9.0` |
| dev | `pytest` | `9.0.3` |
| dev | `ruff` | `0.15.12` |
| dev | `fakeredis` | `2.35.1` |
| dev | `respx` | `0.23.1` |

- **`optuna` no grupo principal (uso offline):** `optuna` está declarada em
  `[project].dependencies` (main), portanto entra na imagem por
  `poetry install --only main` (`Dockerfile:13`). Seu único consumidor é o
  script offline `scripts/optuna_calibrate.py`, que é **excluído da imagem de
  produção** por `.dockerignore`. A calibração de pesos não roda no container,
  não passa por Redis, fila ou webhook, e o `optuna` permanece em main apenas
  para viabilizar esse utilitário fora da imagem (ver `DTC-012`).

### 12.2 Alertas transitivos conhecidos

Varredura SCA de referência (`docs/auditoria/_sast/relatorio-pre-scan-sast.md`)
registrou advisories em pacotes **transitivos** (nenhum direto):

| Pacote transitivo | Versão travada | Advisory de referência |
|---|---|---|
| `starlette` (via `fastapi`) | `1.0.0` | `CVE-2026-48710`, `CVE-2026-48817`, `CVE-2026-48818`, `CVE-2026-54282`, `CVE-2026-54283` |
| `certifi` (via `httpx`/`httpcore`) | `2026.4.22` | `CVE-2026-144304` |
| `idna` (via `httpx`) | `3.13` | `CVE-2026-45409` |
| `anyio` (via `starlette`) | `4.13.0` | `CVE-2026-63374`, `CVE-2026-64847` |
| `mako` (via `optuna`→`alembic`) | `1.3.12` | `CVE-2026-102991` |

- **Aceite formal:** o ciclo documental não altera manifestos (`INV-002`),
  portanto o estado atual dessas transitivas é risco residual **formalmente
  aceito** em `RRS-004`, a ser tratado em ciclo de atualização de dependências.
  O pipeline atual **não executa gate de CVE/SCA** (Seção 12.3).

### 12.3 Baseline executável e lacunas de cobertura

- **Suíte verde:** `poetry run pytest` → **99 testes aprovados** (exit code 0),
  com simuladores em memória — `fakeredis` substitui o Redis e `respx` intercepta
  as chamadas HTTP externas; nenhum serviço real é exigido. O motor matemático
  real (OR-Tools CP-SAT) é exercitado pela suíte; o trabalhador é executado de
  forma síncrona nos testes.
- **Lint:** `poetry run ruff check .` limpo (exit code 0).
- **Formatação (estado real):** `poetry run ruff format --check .` **não passa**
  — `app/worker/sweeper.py` seria reformatado (1 arquivo). A formatação **não é
  gate de CI** (`ci.yml` roda apenas `ruff check` e `pytest`); o baseline verde
  é lint + testes.
- **Pipeline (`ci.yml`):** job `quality-and-tests` executa `pip install poetry`,
  `poetry install --no-root`, `poetry run ruff check .` e `poetry run pytest`;
  job `docker-build` apenas constrói a imagem (sem push).
- **Três lacunas de cobertura de testes automatizados (`DTC-002`):**
  1. **Processo varredor de órfãos** (`python -m app.worker.sweeper`) — sem teste
     automatizado do ciclo real de varredura.
  2. **Sinal de vida / heartbeat** (`job_alive`, `_start_heartbeat`) — sem teste
     automatizado da renovação e expiração.
  3. **Falha não capturada da fila** (`on_job_failure`) — sem teste automatizado
     do callback de falha do RQ.
  Essas lacunas são risco residual aceito em `RRS-004`, registrado aqui de forma
  transparente.

## 13. Implantação e Reversão Manual

O deploy é **manual**, por reconstrução local dos containers no servidor, sem
orquestrador externo, sem pipeline de publicação e sem migrações (serviço
stateless; `poetry.lock` é a única fonte de versões).

### 13.1 Implantação

1. No servidor, atualize o código versionado para o commit/tag desejado:
   ```bash
   git fetch --tags && git checkout <tag-ou-commit>
   ```
2. Garanta o arquivo de variáveis local (`.env`) com `REDIS_URL`, `API_HOST_PORT`
   e o envelope de memória (Seção 1.1). Na primeira implantação:
   ```bash
   cp .env.example .env
   ```
3. Reconstrua e suba os containers a partir do compose produtivo, que reconstrói
   `api`, `worker`, `sweeper` e `redis` a partir do `Dockerfile` de **estágio
   único**:
   ```bash
   docker compose -f docker-compose.prod.yml up -d --build
   ```
4. Valide: `docker compose -f docker-compose.prod.yml ps`, os logs dos quatro
   serviços (Seção 10) e a rota estática `GET /health`. A API fica exposta na
   porta do host definida por `API_HOST_PORT` (padrão `8015`).

### 13.2 Reversão (manual, por controle de versão)

Não há rollback automático nem azul/verde. A reversão é feita **manualmente**
retornando o código ao commit/tag anterior e reconstruindo os containers:

```bash
git checkout <commit-ou-tag-anterior>
docker compose -f docker-compose.prod.yml up -d --build
```

- **Volume persistente:** `redis_data` (Seção 8) é preservado entre reconstruções;
  a reversão não apaga a memória compartilhada. Como as chaves expiram sozinhas
  (Seção 2), não há script de limpeza a reverter.
- **Sem migração de dados:** por ser stateless, reverter o código não exige
  migração de schema nem operação de banco.
