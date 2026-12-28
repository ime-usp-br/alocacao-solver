# 🧮 Alocação Solver (IME-USP)

Microserviço de otimização matemática para o Sistema de Alocação de Salas do Instituto de Matemática e Estatística da USP.

Este projeto resolve o **University Course Timetabling Problem (UCTP)** utilizando o solver CP-SAT do Google OR-Tools. Ele atua como um *worker* assíncrono isolado, retirando a carga computacional pesada do monólito Laravel e garantindo alta performance na distribuição de turmas em salas.

---

## 🚀 Tecnologias

- **Linguagem:** Python 3.14
- **API Framework:** FastAPI + Uvicorn
- **Validação:** Pydantic v2
- **Fila/Mensageria:** Redis + RQ (Redis Queue)
- **Motor de Otimização:** Google OR-Tools (CP-SAT Solver)
- **Gerenciamento de Pacotes:** Poetry
- **Containerização:** Docker (`python:3.14-slim-trixie`)

---

## ✨ Principais Funcionalidades

1. **Otimização de Alta Performance:** Modelagem em linha do tempo contínua 1D utilizando `AddNoOverlap` nativo em C++, eliminando o gargalo de memória de matrizes de conflito $O(N^2)$.
2. **Motor Unificado de Passo Único:** O motor resolve a alocação inteira em **passo único** sobre a variável tridimensional `Y[grupo, horário, sala]`, o que permite que uma mesma turma use salas distintas em horários diferentes (*split class*) sem um segundo passe relaxado. Turmas integralmente atendidas em salas diferentes permanecem em `unassigned_groups` com `suggestions` por horário, para validação humana no Laravel.
3. **Morte Graciosa (Soft Stop):** A otimização pode ser abortada pelo usuário a qualquer momento. O solver é interrompido de forma limpa e devolve a melhor alocação encontrada até aquele segundo.
4. **Resiliência de Rede:** Resultados são enviados proativamente via Webhook, mas também ficam salvos no Redis local (com TTL de 24h) garantindo uma rota de resgate (`Fallback`) caso o servidor do Laravel sofra instabilidade.
5. **Sweeper de Jobs Órfãos:** Um processo independente (`sweeper`) detecta jobs cujo *work-horse* morreu abruptamente (SIGKILL/OOM kill) via *heartbeat* no Redis e notifica o Laravel com um webhook de erro, evitando jobs presos eternamente no estado "processando".

---

## 🏗️ Arquitetura e Fluxo de Dados

O fluxo de comunicação com o sistema principal (Laravel) é totalmente assíncrono:

```text
+--------------+                               +-------------------------+
|              | 1. POST /api/v1/solve (JSON)  |  FastAPI (API REST)     |
|   Laravel    | ----------------------------> |  - Valida Payload       |
| (Monólito)   | <---------------------------- |  - Enfileira no RQ      |
|              | 2. 202 Accepted (job_id)      +-------------------------+
+--------------+                                           |
       ^                                                   | 3. Enfileira Job
       |                                                   v
       | 5. POST Webhook (Resultados)          +-------------------------+
       +-------------------------------------- |  Worker (RQ)            |
                                               |  - Monta Modelo         |
       +-------------------------------------- |  - Executa OR-Tools     |
       | 6. Grava progress:job_{job_id}        |  - Gera Sugestões      |
       v                                       +-------------------------+
+--------------+                                           |
|    Redis     | <-----------------------------------------+
| (Shared/KV)  | 4. Grava resultado final de backup (TTL 24h)
+--------------+
```

---

## 📂 Estrutura do Projeto

A arquitetura do código segue os princípios de separação de responsabilidades (Clean Architecture) e é composta por **quatro pacotes reais**:

```text
alocacao-solver/
├── app/
│   ├── api/                 # Interface web: rotas FastAPI, dependências e schemas Pydantic
│   ├── solver/              # Núcleo matemático: engine CP-SAT, callbacks e utilitários
│   └── worker/              # Trabalhador de fila RQ: tasks, processor e sweeper de órfãos
├── scripts/                 # Utilitários offline: calibração de pesos com Optuna
├── docs/                    # Documentação detalhada de regras e contratos
├── tests/                   # Suíte de testes automatizados (pytest)
├── pyproject.toml           # Configuração de dependências (Poetry)
├── Dockerfile               # Build do container Python
├── docker-compose.yml       # Stack principal (Portainer: Redis + API + Worker + Sweeper)
└── docker-compose.dev.yml   # Desenvolvimento local com bind mount e hot reload
```

**Acoplamento entre rotas e tarefas:** `app/api/routes.py` importa `process_job` e `on_job_failure` de `app/worker/tasks.py` para enfileirar e registrar o callback de falha; a execução matemática ocorre em `app/solver/engine.py:run_solver`. No sentido inverso, `app/worker/tasks.py`, `app/worker/processor.py` e `app/worker/sweeper.py` importam os contratos de `app/api/schemas.py` (`SolveRequest`, `SolveResponse`, `SolveErrorResponse`). O módulo de esquemas é, portanto, o contrato compartilhado que acopla as duas camadas, sem inverter a direção da dependência matemática. O script `scripts/optuna_calibrate.py` também reutiliza esses esquemas e o motor real, mas apenas em execução offline e fora da imagem de produção.

---

## 📖 Documentação Técnica (Progressive Disclosure)

Para aprofundar no funcionamento interno, consulte a pasta `docs/`:

- 📜 [**API Contract:** `docs/API_CONTRACT.md`](docs/API_CONTRACT.md) - Formato exato dos JSONs de entrada, saída e webhooks.
- 🧠[**Mathematical Model:** `docs/MATHEMATICAL_MODEL.md`](docs/MATHEMATICAL_MODEL.md) - Regras de negócio, restrições *hard/soft* e equações booleanas do motor.
- ⚙️[**Infra & Worker:** `docs/INFRA_AND_WORKER.md`](docs/INFRA_AND_WORKER.md) - Regras de resiliência, filas, tratamento de exceções e timeout.

*(Se você utiliza Agentes de IA, leia o arquivo `AGENTS.md` na raiz do repositório).*

---

## 🔐 Fronteira de Confiança, Privacidade e Idioma

- **Autenticação bilateral por token compartilhado (`X-Webhook-Token`):** as rotas operacionais `POST /api/v1/solve`, `POST /api/v1/jobs/{job_id}/stop` e `GET /api/v1/jobs/{job_id}/result` exigem o cabeçalho `X-Webhook-Token` igual ao valor de `ALOCACAO_SOLVER_API_TOKEN` (`app/api/dependencies.py:require_api_token`). Token ausente ou inválido responde `401` sem enfileirar job, gravar sinal de parada ou retornar resultado; se a variável não estiver configurada, as rotas operacionais recusam a operação em modo fail-closed. Nos webhooks de saída (progresso, resultado e erro), o solver envia o mesmo `X-Webhook-Token` configurado por `ALOCACAO_SOLVER_API_TOKEN`. `GET /health` permanece público e retorna `{"status":"ok"}`. Não há autorização por posse de job nem allowlist interna de destinos de notificação.
- **Rede privada como defesa adicional:** o serviço deve operar **exclusivamente em rede interna privada**, protegido por firewall e regras de bloqueio de borda que vedem a exposição pública direta de suas portas. Esse isolamento é defesa adicional e **não substitui** o token `X-Webhook-Token`. O compose de produção publica `${API_HOST_PORT:-8015}:8000` no host, o que só é aceitável sob essa diretriz de isolamento.
- **Executor efêmero e sem dados pessoais:** o serviço atua como executor matemático efêmero sobre identificadores institucionais e contagens agregadas de demanda. Ele não trata dados pessoais de pessoas naturais e não realiza guarda de histórico por período letivo; a responsabilidade pela guarda histórica por semestre é do monólito Laravel. Resultados e metadados no Redis expiram automaticamente e não existe rotina de expurgo manual sob demanda.
- **Idioma fixo:** todas as mensagens emitidas pelo serviço — respostas HTTP, webhooks, logs e erros — são emitidas **exclusivamente em língua portuguesa**.

---

## 🛠️ Como Rodar o Projeto

### Pré-requisitos
- Docker e Docker Compose instalados.
- (Opcional) Python 3.14 e Poetry para desenvolvimento local sem Docker.

### Via Docker — Desenvolvimento

1. Clone o repositório e acesse a pasta:
   ```bash
   git clone https://github.com/ime-usp-br/alocacao-solver.git
   cd alocacao-solver
   ```

2. (Opcional) Crie um `.env` local apenas para sobrescrever os padrões (por exemplo, `ALOCACAO_SOLVER_API_TOKEN`). O compose não usa `env_file`: o `.env` é lido pelo Docker Compose somente para interpolar as variáveis `${VAR}`:
   ```bash
   cp .env.example .env
   ```

3. Suba a infraestrutura completa (FastAPI, Worker RQ e Redis) com o compose de desenvolvimento. O *bind mount* reflete o código nos containers; a API usa `--reload` do Uvicorn, mas o worker RQ (`rq worker`) não possui *hot reload* e precisa ser reiniciado após alterações no código:
   ```bash
   docker compose -f docker-compose.dev.yml up -d --build
   ```

4. Acesse a documentação interativa Swagger (OpenAPI) gerada automaticamente pelo FastAPI:
   - **http://localhost:8001/docs**

### Via Docker — Produção (`docker-compose.yml`)

O `docker-compose.yml` é a **stack única** de dev, homologação e produção (usada pelo Portainer): imagem sem *bind mount* (código copiado no build), `restart: unless-stopped`, volume persistente para o Redis, limite de memória no *worker* e serviço extra **`sweeper`**. As diferenças entre ambientes ficam somente nas variáveis.

#### Deploy no Portainer (recomendado)

O `docker-compose.yml` não usa `env_file` e **não exige um arquivo `.env`** no repositório ou no servidor. As variáveis são declaradas inline no compose com `${VAR:-padrão}` e vêm do campo de variáveis da stack no Portainer.

1. No Portainer, crie uma stack **Repository** apontando para este repositório e use o compose path `docker-compose.yml` (padrão).
2. No campo de variáveis da stack, cole o conteúdo de `.env.example` e substitua os valores do ambiente (principalmente `ALOCACAO_SOLVER_API_TOKEN`). Não envie arquivo `.env`.
3. Implante a stack e confira os quatro serviços (`redis`, `api`, `worker`, `sweeper`).
4. A API entra também na rede externa `web` com os aliases `solver-api` e `solver-api-1`; no Laravel (`alocacao`), configure `ALOCACAO_SOLVER_URL=http://solver-api:8000` (ou use `http://<host>:${API_HOST_PORT}`).

#### Deploy manual via CLI (alternativa)

1. Clone e suba apontando o compose principal (as variáveis podem vir do shell ou de um `.env` local opcional):
   ```bash
   git clone https://github.com/ime-usp-br/alocacao-solver.git
   cd alocacao-solver
   docker compose up -d --build
   ```

2. A API fica exposta na porta definida por `API_HOST_PORT` (padrão `8015`). Acesse o Swagger em:
   - **http://<host>:${API_HOST_PORT}/docs**

3. **Tuning de memória (importante):** O CP-SAT pode consumir muita RAM na busca e ser morto pelo *OOM killer* do kernel (`Work-horse terminated unexpectedly`). Ajuste nas variáveis da stack no Portainer (ou no `.env` local, no uso via CLI) os limites abaixo — `CP_SAT_MAX_MEMORY_MB` deve ser **menor** que `WORKER_MEM_LIMIT`:
   ```env
   CP_SAT_NUM_SEARCH_WORKERS=4   # workers paralelos (cada um clona o modelo)
   CP_SAT_MAX_MEMORY_MB=3500     # teto de RAM do CP-SAT (MB) → retorna FEASIBLE
   WORKER_MEM_LIMIT=4g           # limite de memória do container worker
   WORKER_MEMSWAP_LIMIT=4g
   ```

4. Os serviços iniciados são quatro: `redis`, `api`, `worker` e `sweeper`. Monitore com:
   ```bash
   docker compose logs -f
   ```

> **Dica para Testes:** Para verificar o status `425 Too Early` (job ainda processando), envie um payload com muitos grupos/salas e `time_limit_seconds` alto (ex: 300), e imediatamente consulte `GET /api/v1/jobs/{job_id}/result`.

### Variáveis de Ambiente

Todas as variáveis lidas pelo código e pelos arquivos de composição:

| Variável | Lida por | Padrão no código | Padrão em `.env.example` |
|---|---|---|---|
| `REDIS_URL` | `app/api/dependencies.py:get_redis_url` (usada por `get_redis_connection`, `app/worker/tasks.py` e `app/worker/sweeper.py`) | `redis://localhost:6379/0` | `redis://redis:6379` |
| `ALOCACAO_SOLVER_API_TOKEN` | `app/api/dependencies.py:get_solver_api_token` (via `require_api_token`), `app/worker/processor.py:_send_webhook`, `app/solver/callbacks.py:_send_progress_webhook` | ausente (`None`; rotas operacionais em fail-closed) | vazio (`ALOCACAO_SOLVER_API_TOKEN=`) |
| `SWEEP_INTERVAL_SECONDS` | `app/api/dependencies.py:get_sweep_interval_seconds` (usada por `app/worker/sweeper.py:main`) | `30` | `30` |
| `CP_SAT_NUM_SEARCH_WORKERS` | `app/solver/engine.py` | `4` | `4` |
| `CP_SAT_MAX_MEMORY_MB` | `app/solver/engine.py` | ausente (sem teto) | `3500` |
| `API_HOST_PORT` | `docker-compose.yml` | — | `8015` |
| `WORKER_MEM_LIMIT` | `docker-compose.yml` | — | `4g` |
| `WORKER_MEMSWAP_LIMIT` | `docker-compose.yml` | — | `4g` |

O código assume `redis://localhost:6379/0` quando `REDIS_URL` está ausente,
enquanto o compose e o `.env.example` fornecem `redis://redis:6379` (nome do
serviço no compose). Em containers o valor vem do compose/Portainer, sem
necessidade de arquivo `.env`; essa divergência é premissa de operação
documentada e não deve ser alterada sem revisão coordenada.
`ALOCACAO_SOLVER_API_TOKEN` não possui valor secreto versionado: o
`.env.example` traz a variável vazia e o segredo deve ser definido apenas nas
variáveis da stack no Portainer (ou no `.env` local, opcional). Detalhes e
valores de referência em `docs/INFRA_AND_WORKER.md`.

**Contrato vigente `1.1.0`:** o schema aceita payloads `1.0.0` e `1.1.0`, com
campos opcionais `meta.generated_at`, `meta.builder_class`, `groups[].nomdis`,
`groups[].codtur`, `groups[].historical_adjustment_applied` e
`groups[].historical_adjustment_metadata`, e política `extra="ignore"` nos
schemas de entrada. `priority_weight` não existe em `Config`; se enviado como
campo extra, é ignorado. Nos estados de `SolveResponse`, `optimal` e `feasible`
entregam alocação completa, `stopped` representa solução parcial (listas
parciais, não erro) e `infeasible` retorna listas vazias; atribuições parciais
por horário não são exportadas e `suggestions` exigem validação humana no
Laravel. Detalhes em `docs/API_CONTRACT.md`.

### Implantação e Reversão Manual

A implantação em produção é feita pela stack do Portainer a partir do
repositório (`docker-compose.yml`), com as variáveis no campo da stack
(contrato em `.env.example`), sem `.env` no servidor. No uso via CLI, atualize o
código versionado e reconstrua os containers a partir do compose principal.

```bash
git checkout <tag-ou-commit>
docker compose up -d --build
```

A reversão é manual, por controle de versão: retorne ao commit/tag anterior e
reconstrua os containers (ou reimplante a stack no Portainer na versão anterior).
O volume `redis_data` é preservado e não há migração de banco (serviço
stateless). Mudanças na autenticação `X-Webhook-Token` seguem a ordem de
implantação e as regras de rollback dependentes do estado do Laravel descritas
em `docs/INFRA_AND_WORKER.md`.

```bash
git checkout <commit-ou-tag-anterior>
docker compose up -d --build
```

### Ambiente de Desenvolvimento Local (Poetry)

Se preferir rodar fora do Docker para debugar:

```bash
# Instalar dependências
poetry install

# Em um terminal, inicie a API:
poetry run uvicorn app.api.routes:app --host 0.0.0.0 --port 8000 --reload

# Em outro terminal, inicie o Worker do RQ:
poetry run rq worker

# Rodar a suíte de testes:
poetry run pytest
```