# DELIBERAÇÃO DO CICLO 02 — alocacao-solver

## 1. Resumo da Rodada (Ciclo 02)

- **Data:** 2026-12-20 13:14:57
- **Commit HEAD auditado:** 8470b81b237b879494740e90808900eec9c17af2
- **Total de deliberações tomadas:** 7
- **Total de diretrizes homologadas:** 3
- **Total de correções técnicas unânimes:** 1

## 2. Ata das Deliberações do Ciclo 02

### DOS-001 — Autenticação `X-Webhook-Token` nas rotas operacionais e modo fail-closed

- **Natureza:** DELIBERACAO_POLITICA_NEGOCIO
- **Resolução:** APROVADA
- **Escolha vencedora:** [A] Fail-closed uniforme com 401 e liberação bilateral coordenada
- **Condicionantes do decisor:** Implantação faseada: o Laravel envia o cabeçalho `X-Webhook-Token`; em seguida, o solver passa a responder `401` na entrada; depois, o solver passa a enviar `X-Webhook-Token` nos webhooks; por fim, o Laravel ativa a validação nos três controladores.
- **Vedações (opções rejeitadas):** [B] 401 para credencial inválida e 503 para configuração ausente; [C] Manter rotas abertas ou aceitar token apenas durante transição permissiva
- **Impacto normativo:** Cria `RGN-011` e `CTN-009`; altera `RGN-010` e `RRS-001`.
- **Justificativa da decisão:** É a única opção compatível literalmente com o requisito de `401` sem efeitos colaterais e com a recusa segura quando o segredo está ausente, preservando a verificação de saúde. A coordenação bilateral reduz o risco de quebra durante a ativação.
- **Data e responsável:** 2026-12-20T12:09:04-03:00 — Decisor (Ciclo 02 via codar-cli)

### DOS-002 — Propagação de `X-Webhook-Token` nos webhooks de saída

- **Natureza:** DIRETRIZ_TECNICA_RECOMENDADA
- **Resolução:** APROVADA
- **Escolha vencedora:** [A] Ler `ALOCACAO_SOLVER_API_TOKEN` a cada chamada e enviar `X-Webhook-Token` nos dois clientes HTTP (resultado, erro, falha e varredor, e progresso), mantendo os tempos limite de dez segundos e de três segundos, o isolamento de falha e a persistência em Redis antes da notificação; a ausência do token não envia cabeçalho e registra aviso sem o segredo.
- **Condicionantes do decisor:** Aplicar a diretriz homologada; em caso de divergência, adotar a alternativa registrada na pauta: unificar o transporte em componente único ou injetar o sender no callback, aceitando o risco de regressão no fluxo de thread.
- **Vedações (opções rejeitadas):** Não foram registradas opções rejeitadas na pauta; aplicam-se as vedações da diretriz ativa, inclusive não versionar segredos, não registrar o valor do token em logs e preservar os nomes das chaves Redis, os TTLs, os tempos limite de webhook e a persistência de resultados.
- **Impacto normativo:** Cria `DTC-016` e `CTN-011`; altera `RRS-001`.
- **Justificativa da decisão:** Diretriz técnica homologada na Seção 4 da pauta para garantir que os webhooks de saída transportem o token compartilhado sem alterar o tempo limite, o isolamento de falha ou a persistência prévia em Redis.
- **Data e responsável:** 2026-12-20 — Decisor (Ciclo 02 via codar-cli)

### DOS-006 — Cobertura automatizada de autenticação, webhooks, varredor e contrato `1.1.0`

- **Natureza:** DIRETRIZ_TECNICA_RECOMENDADA
- **Resolução:** APROVADA
- **Escolha vencedora:** [A] Manter a suíte rápida com simuladores em memória e adicionar fluxo de integração real com Redis e RQ em subconjunto crítico; criar testes de `401` e fail-closed, de webhooks com token, de varredor, sinal de vida, `on_job_failure`, estado desconhecido por tempo esgotado sem solução e contrato `1.1.0`; tornar o progresso injetável e determinístico; endurecer os gates com `ruff format --check`, tipagem e `poetry check --lock`.
- **Condicionantes do decisor:** Aplicar a diretriz homologada; em caso de divergência, adotar a alternativa registrada na pauta: integração real apenas em pipeline noturno e gates informativos no pull request, mantendo os simuladores na suíte principal.
- **Vedações (opções rejeitadas):** Não foram registradas opções rejeitadas na pauta; aplicam-se as vedações da diretriz ativa, inclusive preservar as mensagens em português, a tipagem estrita, a separação entre `app/api`, `app/solver` e `app/worker` e a compatibilidade com os testes existentes.
- **Impacto normativo:** Cria `DTC-017`, `CTN-009`, `CTN-010`, `CTN-011` e `CTN-012`; altera `DTC-002`.
- **Justificativa da decisão:** Diretriz técnica homologada na Seção 4 da pauta para tornar verificáveis os critérios de aceite da diretriz ativa sem depender exclusivamente de ambiente de produção.
- **Data e responsável:** 2026-12-20 — Decisor (Ciclo 02 via codar-cli)

### DOS-007 — Contrato de entrada `1.1.0`: campos opcionais, versão e política de extras

- **Natureza:** DELIBERACAO_POLITICA_NEGOCIO
- **Resolução:** APROVADA
- **Escolha vencedora:** [A] Declarar opcionais com defaults, manter versão livre documentada como `1.1.0` e `extra="ignore"` explícito
- **Condicionantes do decisor:** Aceitar payloads das versões `1.0.0` e `1.1.0`; declarar os seis campos opcionais no schema Pydantic e em `docs/API_CONTRACT.md`; não rejeitar campos desconhecidos; manter `priority_weight` fora de `Config`.
- **Vedações (opções rejeitadas):** [B] Validar versão estritamente como `1.1.0` e rejeitar campos desconhecidos; [C] Declarar opcionais e registrar aviso não bloqueante para versão divergente, mantendo extras ignorados
- **Impacto normativo:** Cria `RGN-012` e `CTN-010`.
- **Justificativa da decisão:** Preserva a compatibilidade exigida com o payload atual e com `RGN-007`, elimina a dependência implícita de biblioteca e cumpre a declaração da versão corrente sem introduzir rejeição em massa.
- **Data e responsável:** 2026-12-20T12:09:04-03:00 — Decisor (Ciclo 02 via codar-cli)

### DOS-009 — Semântica de estados terminais, listas parciais e não alocados

- **Natureza:** DELIBERACAO_POLITICA_NEGOCIO
- **Resolução:** APROVADA
- **Escolha vencedora:** [A] Manter as três listas atuais, definir `stopped` como melhor solução exportável e diferenciar a mensagem por status
- **Condicionantes do decisor:** Nenhuma
- **Vedações (opções rejeitadas):** [B] Adicionar campos aditivos para decompor motivos e exportar atribuições parciais por horário; [C] Manter o comportamento atual, inclusive parada sem solução como erro, sem decomposição
- **Impacto normativo:** Cria `RGN-013` e `CTN-010`.
- **Justificativa da decisão:** Preserva o contrato de resposta exigido neste ciclo e elimina a ambiguidade operacional mínima sem alterar o motor ou quebrar o consumidor. A decomposição estruturada fica registrada como evolução futura.
- **Data e responsável:** 2026-12-20T10:11:33-03:00 — Decisor (Ciclo 02 via codar-cli)

### DOS-017 — Configuração centralizada, inventário de variáveis e validação no boot

- **Natureza:** DIRETRIZ_TECNICA_RECOMENDADA
- **Resolução:** APROVADA
- **Escolha vencedora:** [A] Centralizar a leitura de configuração em tempo de chamada, validar as variáveis obrigatórias e a conexão com o Redis no boot da API, do worker e do varredor com mensagens sem segredo, manter `/health` público e incluir `ALOCACAO_SOLVER_API_TOKEN` vazio e `SWEEP_INTERVAL_SECONDS` no `.env.example` e nos inventários.
- **Condicionantes do decisor:** Aplicar a diretriz homologada; em caso de divergência, adotar a alternativa registrada na pauta: manter as leituras locais e ajustar apenas o token para leitura dinâmica, mantendo a dispersão atual.
- **Vedações (opções rejeitadas):** Não foram registradas opções rejeitadas na pauta; aplicam-se as vedações da diretriz ativa, inclusive não versionar segredos, não registrar o valor do token em logs, respostas ou arquivos versionados e manter `GET /health` sem autenticação.
- **Impacto normativo:** Cria `DTC-018` e `CTN-012`; altera `RGN-010` e `RRS-001`.
- **Justificativa da decisão:** Diretriz técnica homologada na Seção 4 da pauta para eliminar a leitura dispersa de configuração e detectar erro de configuração no início da operação.
- **Data e responsável:** 2026-12-20 — Decisor (Ciclo 02 via codar-cli)

### DOS-030 — Higiene de `.env.example` e contradições documentais pontuais

- **Natureza:** CORRECAO_TECNICA_UNANIME
- **Resolução:** APROVADA
- **Escolha vencedora:** Incluir `SWEEP_INTERVAL_SECONDS=30` e `ALOCACAO_SOLVER_API_TOKEN=` (vazio) no `.env.example`; corrigir a tabela do `README.md` que atribui o valor padrão ao `.env.example`; corrigir as afirmações sobre a reconstrução do Redis pelo `Dockerfile`, o hot reload do worker e o rótulo de homologação; corrigir a lista de campos ignorados em `docs/API_CONTRACT.md` e as menções de `REDIS_URL` sem alterar a premissa documentada.
- **Condicionantes do decisor:** Nenhuma
- **Vedações (opções rejeitadas):** Não foram registradas opções rejeitadas na pauta.
- **Impacto normativo:** Cria `RGN-014` e `CTN-012`; altera `RGN-010`.
- **Justificativa da decisão:** Correção técnica unânime da pauta para eliminar contradições pontuais entre `.env.example`, `README.md`, `docs/INFRA_AND_WORKER.md` e `docs/API_CONTRACT.md`.
- **Data e responsável:** 2026-12-20 — Decisor (Ciclo 02 via codar-cli)

## 3. Delta Normativo do Ciclo 02

### 3.1 Novas regras criadas neste ciclo

| ID | Tipo | Título | DOS de origem |
|---|---|---|---|
| `RGN-011` | RGN | Autenticação por token compartilhado nas rotas operacionais e recusa fail-closed | `DOS-001` |
| `RGN-012` | RGN | Declaração do contrato de entrada `1.1.0`, campos opcionais e política explícita de extras | `DOS-007` |
| `RGN-013` | RGN | Semântica preservada dos estados terminais, listas parciais e progresso por status | `DOS-009` |
| `RGN-014` | RGN | Alinhamento da documentação operacional e de `.env.example` ao contrato real | `DOS-017`, `DOS-030` |
| `DTC-016` | DTC | Propagação de `X-Webhook-Token` nos webhooks de saída | `DOS-002` |
| `DTC-017` | DTC | Cobertura automatizada de autenticação, webhooks, varredor, contrato `1.1.0` e gates de verificação | `DOS-006` |
| `DTC-018` | DTC | Configuração centralizada, inventário de variáveis e validação no boot | `DOS-017` |
| `CTN-009` | CTN | Verificação automatizada de autenticação e fail-closed nas rotas operacionais | `DOS-001`, `DOS-006` |
| `CTN-010` | CTN | Verificação automatizada do contrato `1.1.0`, campos opcionais e semântica de estados terminais | `DOS-007`, `DOS-009`, `DOS-006` |
| `CTN-011` | CTN | Verificação automatizada de propagação do token nos webhooks de saída | `DOS-002`, `DOS-006` |
| `CTN-012` | CTN | Verificação de configuração, documentação, suíte de testes e gates de qualidade | `DOS-017`, `DOS-030`, `DOS-006` |

### 3.2 Regras de ciclos anteriores alteradas neste ciclo

| ID | Alteração | Ciclo de origem | DOS de origem |
|---|---|---|---|
| `RGN-010` | Substituição da referência a ausência de autenticação nativa pelo isolamento em rede privada como defesa adicional e não substituta da autenticação por token compartilhado | Ciclo 01 | `DOS-017`, `DOS-030` |
| `DTC-002` | Atualização do escopo documental da suíte para a nova cobertura de autenticação, webhooks, varredor, sinal de vida, `on_job_failure`, estado desconhecido e contrato `1.1.0`, com gates de formatação, tipagem e lockfile | Ciclo 01 | `DOS-006` |
| `RRS-001` | Reescopo da aceitação de risco residual para as lacunas remanescentes de verificação de posse de trabalho e de filtro de destinos de notificação, mantendo o isolamento em rede privada como defesa adicional | Ciclo 01 | `DOS-001`, `DOS-002`, `DOS-017` |

### 3.3 Regras de ciclos anteriores revogadas neste ciclo

_Nenhum item neste ciclo._

### 3.4 Riscos residuais aceitos neste ciclo

_Nenhum item neste ciclo._

## 4. Escopo Obrigatório para o Planejador Técnico (Fase 3 — Ciclo 02)

> Esta é a lista fechada de trabalho da Fase 3. O Planejador Técnico deve decompor cada item em etapas atômicas `ETP-xxx` e não pode ampliar o escopo por conta própria.

| DOS | Natureza | Título | RGN/DTC/CTN vinculados | Evidência / arquivo central |
|---|---|---|---|---|
| `DOS-001` | DELIBERACAO_POLITICA_NEGOCIO | Autenticação `X-Webhook-Token` nas rotas operacionais e modo fail-closed (`DIR-001`, `DIR-006`, `DIR-007`) | `RGN-011`, `CTN-009` | `app/api/routes.py:22-98`; `app/api/dependencies.py`; `.env.example`; `tests/test_routes.py` |
| `DOS-002` | DIRETRIZ_TECNICA_RECOMENDADA | Propagação de `X-Webhook-Token` nos webhooks de saída (`DIR-002`, `DIR-006`, `DIR-008`) | `DTC-016`, `CTN-011` | `app/worker/processor.py:114-133`; `app/solver/callbacks.py:99-113`; `app/worker/tasks.py`; `app/worker/sweeper.py` |
| `DOS-006` | DIRETRIZ_TECNICA_RECOMENDADA | Cobertura automatizada de autenticação, webhooks, varredor e contrato `1.1.0` (`DIR-007`, `DIR-008`, `DIR-009`, `DIR-010`) | `DTC-017`, `CTN-009`, `CTN-010`, `CTN-011`, `CTN-012` | `tests/`; `.github/workflows/ci.yml`; `docker-compose.test.yml` |
| `DOS-007` | DELIBERACAO_POLITICA_NEGOCIO | Contrato de entrada `1.1.0`: campos opcionais, versão e política de extras (`DIR-004`, `DIR-006`, `DIR-009`) | `RGN-012`, `CTN-010` | `app/api/schemas.py:11-16,49-59`; `docs/API_CONTRACT.md:12,87-98`; `tests/test_schemas.py` |
| `DOS-009` | DELIBERACAO_POLITICA_NEGOCIO | Semântica de estados terminais, listas parciais e não alocados (`DIR-005`, `DIR-006`, `DIR-009`) | `RGN-013`, `CTN-010` | `app/worker/tasks.py:194-205`; `app/solver/engine.py:397-453`; `app/api/schemas.py`; `docs/API_CONTRACT.md` |
| `DOS-017` | DIRETRIZ_TECNICA_RECOMENDADA | Configuração centralizada, inventário de variáveis e validação no boot (`DIR-001`, `DIR-002`, `DIR-003`, `DIR-006`) | `DTC-018`, `RGN-014`, `CTN-012` | `app/api/dependencies.py`; `app/worker/tasks.py`; `app/worker/sweeper.py`; `.env.example`; `docs/INFRA_AND_WORKER.md` |
| `DOS-030` | CORRECAO_TECNICA_UNANIME | Higiene de `.env.example` e contradições documentais pontuais (`DIR-003`, `DIR-004`, `DIR-006`, `DIR-010`) | `RGN-014`, `CTN-012` | `.env.example:1-21`; `README.md:157-173`; `docs/INFRA_AND_WORKER.md:39-57,368-372`; `docs/API_CONTRACT.md` |

## 5. Fora de Escopo e Vedações do Ciclo

- **Itens `ADIADA` ou `DESCARTADA`:** _Nenhum item neste ciclo._
- **Vedações da Ata:**
  - `DOS-001`: [B] `401` para credencial inválida e `503` para configuração ausente; [C] manter rotas abertas ou aceitar token apenas durante transição permissiva.
  - `DOS-002`: não há opções rejeitadas registradas; permanecem vedados o versionamento de segredos, o registro do valor do token em logs e a remoção da persistência em Redis antes da notificação.
  - `DOS-006`: não há opções rejeitadas registradas; permanecem vedadas alterações que quebrem as mensagens em português, a tipagem estrita, a separação entre `app/api`, `app/solver` e `app/worker` ou a compatibilidade com os testes existentes.
  - `DOS-007`: [B] validar versão estritamente como `1.1.0` e rejeitar campos desconhecidos; [C] declarar opcionais e registrar aviso não bloqueante para versão divergente, mantendo extras ignorados.
  - `DOS-009`: [B] adicionar campos aditivos para decompor motivos e exportar atribuições parciais por horário; [C] manter o comportamento atual, inclusive parada sem solução como erro, sem decomposição.
  - `DOS-017`: não há opções rejeitadas registradas; permanecem vedados o registro de segredos em logs, respostas ou arquivos versionados e a exigência de autenticação em `GET /health`.
  - `DOS-030`: não há opções rejeitadas registradas.
- **Normas revogadas neste ciclo:** _Nenhum item neste ciclo._
- **Vedações da diretriz ativa:** não alterar o motor matemático, as variáveis booleanas, as restrições, a função objetivo, os pesos calibrados ou o algoritmo CP-SAT; não implementar `priority_weight` no solver; não adotar mTLS, assinatura HMAC, OAuth ou outro esquema em substituição ao token compartilhado `X-Webhook-Token`; não alterar a semântica de `optimal`, `feasible`, `stopped`, `infeasible` ou `error` nem aplicar alocações parciais como resultado completo; não alterar códigos do Laravel ou da Skuld, normalizar `coddis`/`codtur` ou mudar a chave de casamento das predições; não versionar segredos; preservar o health check público `GET /health` com `{"status":"ok"}`; preservar os nomes das chaves Redis, os TTLs, o enfileiramento RQ, o tempo limite de webhook e a persistência de resultados existentes; preservar mensagens em português, a tipagem estrita e a separação entre pacotes; não registrar o valor do token em logs; preservar os IDs normativos vigentes e o fluxo de `docs/NORMATIVA.md` via `codar`.
- **Arquivos de governança protegidos:** `.gitignore`, `docs/auditoria/_arquivo/` e `docs/planos/` não podem ser alterados sem autorização expressa em `DOS-xxx` aprovado.

## Rastreabilidade da Diretriz

| DIR | Status | DOS vinculados | Evidência |
|---|---|---|---|
| `DIR-001` | Coberta | `DOS-001`, `DOS-006`, `DOS-017` | `RGN-011`, `DTC-017`, `DTC-018`, `CTN-009`, `CTN-012` |
| `DIR-002` | Coberta | `DOS-002`, `DOS-006`, `DOS-017` | `DTC-016`, `DTC-017`, `DTC-018`, `CTN-011`, `CTN-012` |
| `DIR-003` | Coberta | `DOS-017`, `DOS-030` | `DTC-018`, `RGN-014`, `CTN-012` |
| `DIR-004` | Coberta | `DOS-007`, `DOS-030` | `RGN-012`, `RGN-014`, `CTN-010`, `CTN-012` |
| `DIR-005` | Coberta | `DOS-009`, `DOS-006` | `RGN-013`, `DTC-017`, `CTN-010` |
| `DIR-006` | Coberta | `DOS-001`, `DOS-002`, `DOS-007`, `DOS-009`, `DOS-017`, `DOS-030` | `RGN-010`, `RGN-011`, `RGN-012`, `RGN-013`, `RGN-014`, `DTC-016`, `DTC-018`, `CTN-009`, `CTN-010`, `CTN-011`, `CTN-012` |
| `DIR-007` | Coberta | `DOS-001`, `DOS-006` | `RGN-011`, `DTC-017`, `CTN-009` |
| `DIR-008` | Coberta | `DOS-002`, `DOS-006` | `DTC-016`, `DTC-017`, `CTN-011` |
| `DIR-009` | Coberta | `DOS-006`, `DOS-007`, `DOS-009` | `RGN-012`, `RGN-013`, `DTC-017`, `CTN-010` |
| `DIR-010` | Coberta | `DOS-006`, `DOS-030` | `DTC-017`, `RGN-014`, `CTN-012` |
