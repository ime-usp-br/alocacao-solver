# PARECER DO GATE DE PLANEJAMENTO — CICLO 02

- **Ciclo:** 02
- **Data:** 2026-12-21 10:32:28
- **Plano auditado:** `docs/auditoria/consolidado/plano-implementacao-ciclo-02.md`
- **Exigências:** `docs/auditoria/consolidado/exigencias-plano-ciclo-02.md`
- **Volta:** 0

## 1. Lista Fechada de Julgamento

- PLN-001: CUMPRIDO
- PLN-002: CUMPRIDO
- PLN-003: CUMPRIDO
- PLN-004: CUMPRIDO
- PLN-005: CUMPRIDO
- PLN-006: CUMPRIDO

## 2. Justificativa por Item

### PLN-001

- **Critério de Baixa:** Existe exatamente um nome de arquivo de teste do varredor no plano e nos lotes; nenhum comando de aceite de qualquer ETP referencia arquivo que outra etapa veda criar; os comandos pytest da ETP-003 e da ETP-008 são mutuamente compatíveis.
- **Evidência no plano revisado:** `ETP-003` / `ETP-008`. A ETP-003 veda `tests/test_sweeper.py` como "arquivo vedado" e declara que "a cobertura do varredor (`_sweep_once`/`_handle_orphan`) fica exclusivamente em `tests/test_worker_sweeper.py`, criado pela ETP-008 (não criar `tests/test_sweeper.py`)"; seu comando de aceite é `poetry run pytest tests/test_worker_webhook.py tests/test_solver_callbacks.py`, sem referência a arquivo de varredor. A ETP-008 cria `tests/test_worker_sweeper.py` e roda `poetry run pytest tests/test_worker_webhook.py tests/test_solver_callbacks.py tests/test_worker_sweeper.py`; seu Fora de Escopo repete "não criar `tests/test_sweeper.py`". Verificação por `grep` no plano e nos quatro `_lote_etapas_*.md`: o nome `tests/test_sweeper.py` ocorre apenas em cláusulas de vedação; o único nome de criação/execução é `tests/test_worker_sweeper.py`. A ETP-011 veda criá-lo (exclusivo da ETP-008) e a ETP-009 veda alterá-lo, sem contradição de posse.
- **Resultado:** `CUMPRIDO`

### PLN-002

- **Critério de Baixa:** Alguma ETP lista textualmente entre seus Testes obrigatórios o caso de estado desconhecido por tempo esgotado sem solução com asserções sobre o `SolveErrorResponse` persistido e notificado, e a linha `DOS-006` da matriz de cobertura referencia a etapa responsável; o item deixa de existir apenas como descrição documental em `docs/INFRA_AND_WORKER.md`.
- **Evidência no plano revisado:** `ETP-005`. Os Testes obrigatórios incluem nominalmente `test_e2e_unknown_cpsat_status_persists_error_response` em `tests/test_e2e_lifecycle.py`, "com patch de `ortools.sat.python.cp_model.CpSolver.Solve` retornando `cp_model.UNKNOWN`", comprovando `SolverException` no ramo `app/solver/engine.py:403-406` e, no fluxo `process_job`, "comprovando `SolveErrorResponse` com `status=\"error\"`, `message` em português contendo o status inesperado e `trace`, persistido em `result:{job_id}`, notificado via webhook com `X-Webhook-Token` e com falha de rede/HTTP isolada", referenciando `RGN-004`/`DTC-017` (ETP-005 declara `RGN-004`, `DTC-017` entre as leis atendidas). Comando explícito: `poetry run pytest tests/test_e2e_lifecycle.py -k unknown`. A linha `DOS-006` da matriz de cobertura (Seção 2) referencia `ETP-005 (estado desconhecido)`, e a ETP-010 exige documentar a cobertura do caso em `docs/INFRA_AND_WORKER.md`.
- **Resultado:** `CUMPRIDO`

### PLN-003

- **Critério de Baixa:** Existe etapa anterior à ETP-006 cujo critério de aceite declara textualmente que os arquivos de produção por ela tocados passam em `ruff format --check`, tornando os comandos de aceite de ETP-006 e ETP-010 alcançáveis sem violar a vedação da ETP-010 de corrigir formatação alheia.
- **Evidência no plano revisado:** `ETP-003`. O comportamento verificável da ETP-003 declara: "o drift de formatação herdado de `app/worker/sweeper.py` é saneado nesta etapa e todos os arquivos de produção tocados pela etapa (`app/worker/sweeper.py`, `app/worker/processor.py`, `app/worker/tasks.py`, `app/solver/callbacks.py`) passam em `poetry run ruff format --check` antes de a ETP-006 tornar o gate global bloqueante", com comando explícito `poetry run ruff format --check app/worker/sweeper.py app/worker/processor.py app/worker/tasks.py app/solver/callbacks.py`. O DAG coloca ETP-003 antes de ETP-006 (ETP-006 depende de ETP-001–ETP-005). A vedação da ETP-010 permanece respeitada: "não corrigir nesta etapa formatação de arquivos de produção pertencentes a etapas anteriores (o drift baseline de `app/worker/sweeper.py` é saneado na ETP-003, etapa proprietária do arquivo, antes de o gate ficar bloqueante)".
- **Resultado:** `CUMPRIDO`

### PLN-004

- **Critério de Baixa:** O plano declara textualmente, antes da execução, como `poetry run mypy app tests` verde será alcançado sem violar as vedações da ETP-010 (lista de correções autorizadas ou config `[tool.mypy]` explícita na etapa), mantendo o critério de aceite objetivamente verificável pelo Validador do Gate.
- **Evidência no plano revisado:** `ETP-010`. Bloco dedicado "Baseline e correções de tipagem autorizadas (não é afrouxamento de gate)" declara: (a) o inventário pre-gate — "o repositório nunca executou `mypy`", com o erro previsível `arg-type` em `tests/test_solver_callbacks.py:18-25` sobre `app/solver/callbacks.py:26` e a obrigação de "executar `poetry run mypy app tests` para inventariar todos os erros reais do estado pré-gate antes de tornar o gate bloqueante"; (b) a única configuração `[tool.mypy]` autorizada (`ignore_missing_imports = true`, `warn_unused_ignores = true` e `[[tool.mypy.overrides]]` por módulo de terceiros sem stubs), com vedação explícita de `ignore_errors`, `disable_error_code` global, exclusões e `continue-on-error`, e a lista de correções autorizadas arquivo a arquivo; (c) autorização de escopo: "Fica autorizado editar esses arquivos mínimos de `app/**`/`tests/**` apenas para as correções de tipagem aqui descritas", coerente com o Fora de Escopo da própria etapa. O critério de aceite exige "`poetry run mypy app tests` passa sem erros, alcançado com a configuração `[tool.mypy]` explicitada e apenas as correções de tipagem autorizadas".
- **Resultado:** `CUMPRIDO`

### PLN-005

- **Critério de Baixa:** O plano contém, na ETP-003, exigência de log limitado/sanitizado do corpo da resposta sem o valor do token e, na ETP-008, teste obrigatório com token no corpo da resposta mockada e asserção de ausência em `caplog`; a ressalva à preservação das asserções fica explícita, removendo a contradição interna entre "token nunca em logs" e a asserção atual que grava o corpo integral.
- **Evidência no plano revisado:** `ETP-003` / `ETP-008` / ressalva na `ETP-001`. A ETP-003 exige no wiring que o tratamento de `httpx.HTTPStatusError` mantenha o log do erro HTTP "registrando o corpo da resposta de forma limitada e sanitizada: substituir toda ocorrência do valor configurado de `ALOCACAO_SOLVER_API_TOKEN` por `[REDIGIDO]` e truncar o corpo em no máximo 200 caracteres", com o mesmo limite no critério de aceite. A ETP-008 torna obrigatório o caso nominal `test_send_webhook_http_error_sanitizes_token`, "em que a resposta mockada de erro HTTP (ex.: 500) contém no corpo o valor de `ALOCACAO_SOLVER_API_TOKEN` configurado via `monkeypatch`, asserindo que `caplog` registra `Webhook retornou HTTP 500`, contém apenas corpo truncado em até 200 caracteres e não contém o valor do token (redigido como `[REDIGIDO]`)". A ressalva à preservação integral está explícita na ETP-001 ("ressalvada exclusivamente a asserção de corpo integral da resposta HTTP de erro em `tests/test_worker_webhook.py:124` (...) que a ETP-003/ETP-008 poderão ajustar ao corpo limitado e sanitizado sem remover a verificação do log de erro HTTP") e repetida nos Fora de Escopo da ETP-003 e da ETP-008.
- **Resultado:** `CUMPRIDO`

### PLN-006

- **Critério de Baixa:** A ETP-006 exige documentar o rollout faseado em 4 passos e a ordem de reversão, com verificação documental (ex.: termos "rollout"/"ordem de implantação" em `docs/INFRA_AND_WORKER.md`), e a Seção 5 declara a dependência do rollback em relação ao estado do Laravel.
- **Evidência no plano revisado:** `ETP-006` / Seção 5. O wiring e o critério de aceite da ETP-006 exigem a seção `Ordem de implantação (rollout) e rollback` em `docs/INFRA_AND_WORKER.md` "com os quatro passos na ordem exata do condicionante do `DOS-001` (Laravel envia `X-Webhook-Token` → solver responde `401` na entrada → solver envia `X-Webhook-Token` nos webhooks → Laravel ativa validação nos três controladores)", idêntica à Ata (deliberação, Seção 2, condicionante de `DOS-001`), mais a regra de reversão compatível (reverter o envio nos webhooks após o passo 4 corta os webhooks; antecipar a exigência na entrada antes do passo 1 trava `POST /api/v1/solve`; resgate como mitigação transitória), com verificação `rg -n "rollout|ordem de implantação|Ordem de implantação|rollback" docs/INFRA_AND_WORKER.md`. A Seção 5 substitui a reversão genérica do commit atômico por "**Estratégia de rollback (sensível ao estado do Laravel)**", declarando o acoplamento bilateral, a ordem inversa do passo corrente do runbook e o estado do Laravel em cada reversão, mantendo o commit atômico apenas para alterações sem acoplamento bilateral.
- **Resultado:** `CUMPRIDO`

## 3. Observações

- **Bloqueio por Contradição Normativa — não aplicado.** Conferência das Seções 2 e 5 da deliberação e da `NORMATIVA.md` contra a correção: nenhuma opção rejeitada reintroduzida (fail-closed é `401` uniforme, sem `503`; sem rotas abertas nem transição permissiva; sem validação estrita de `version` nem rejeição de extras; sem campos aditivos de motivos nem exportação de atribuições parciais), nenhuma regra criada/alterada no ciclo omitida (`RGN-011`–`RGN-014`, `DTC-016`–`DTC-018`, `CTN-009`–`CTN-012` aparecem nas etapas), nenhuma norma `Revogada` tratada como ativa (Seção 3.3 da deliberação: nenhuma revogação; nenhum registro "Revogada" em `docs/NORMATIVA.md`), e `.gitignore`, `docs/auditoria/_arquivo/` e `docs/planos/` permanecem vedados em todas as etapas, sem aparecer como alvo.
- O cabeçalho do plano (linha 10) referencia `docs/auditoria/consolidado/_mapa_codigo_ciclo-02.md`, inexistente no repositório — já registrado como nota não bloqueante (R1-006) no arquivo de exigências; sem impacto sobre os `PLN-xxx` da lista fechada.
- Resíduo fora da lista fechada (não bloqueante): os comandos de aceite da ETP-008 e da ETP-009 incluem apenas `ruff check`, sem `ruff format --check` sobre os arquivos de teste novos que criam; o gate global de formatação da ETP-010 (`ruff format --check .`) poderá encontrar drift nesses arquivos, e a vedação de "não corrigir formatação alheia" na ETP-010 restringe-se a arquivos de produção de etapas anteriores. O critério de baixa do PLN-003 (drift pré-existente de `app/worker/sweeper.py`) está satisfeito; registro apenas como observação.

## 4. Veredito

STATUS_GATE: APROVADO
