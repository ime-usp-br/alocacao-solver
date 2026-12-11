# PLANO DE IMPLEMENTAÇÃO — CICLO 1

## 1. Cabeçalho, Escopo e Premissas

- **Escopo fechado:** `DOS-001`, `DOS-002`, `DOS-003`, `DOS-004`, `DOS-005`, `DOS-006`, `DOS-007`, `DOS-008`, `DOS-009`, `DOS-010`, `DOS-011`, `DOS-012`, `DOS-013`, `DOS-014`, `DOS-015`, `DOS-016`, `DOS-017`, `DOS-018`, `DOS-019`, `DOS-020`, `DOS-021`, `DOS-022`, `DOS-023`, `DOS-024`, `DOS-025`, `DOS-026`, `DOS-027`, `DOS-028`, `DOS-029`
- **Normas vigentes atendidas:** `INV-001`, `INV-002`, `INV-003`, `INV-004`, `RGN-001`, `RGN-002`, `RGN-003`, `RGN-004`, `RGN-005`, `RGN-006`, `RGN-007`, `RGN-008`, `RGN-009`, `RGN-010`, `DTC-001`, `DTC-002`, `DTC-003`, `DTC-004`, `DTC-005`, `DTC-006`, `DTC-007`, `DTC-008`, `DTC-009`, `DTC-010`, `DTC-011`, `DTC-012`, `DTC-013`, `DTC-014`, `DTC-015`, `RRS-001`, `RRS-002`, `RRS-003`, `RRS-004`, `CTN-001`, `CTN-002`, `CTN-003`, `CTN-004`, `CTN-005`, `CTN-006`, `CTN-007`, `CTN-008`
- **Premissas verificadas no código:**
  - O ciclo possui escopo estritamente documental (`INV-002`), sendo vedada qualquer modificação em código de produção, contratos, suíte de testes, manifestos de pacotes ou arquivos de containers.
  - O motor matemático opera em passo único sobre a variável tridimensional `Y` em `app/solver/engine.py:run_solver`, eliminando o antigo modelo de dois passes.
  - A pré-alocação manual (`preassigned_room_id`) é soberana sobre restrições automáticas e o chamador é responsável pelos pesos enviados quando `strict_capacity` está desativado (`INV-001`).
  - O serviço atua como executor matemático efêmero sem tratamento de dados pessoais (`INV-003`) e exige isolamento em rede interna privada (`INV-004`).
  - Baseline executável do commit auditado: `99` funções `def test_` em `tests/`, confirmadas por `rg -c "def test_" tests/*.py` (soma `99`).
  - Os payloads históricos de calibração residem em `tmp/optuna_payloads/*.json` (`scripts/optuna_calibrate.py:load_payloads`), diretório ignorado pelo controle de versão (`/tmp` em `.gitignore:24`).

### 1.1 Definição operacional das verificações

- **"3 rodadas estáveis nos testes":** executar `poetry run pytest` **três vezes consecutivas**; cada execução deve retornar **exit code 0** e reportar **exatamente `99 passed`** (contagem idêntica ao baseline da Seção 1). Contagem divergente, erro de coleta ou exit code diferente de 0 reprova a etapa. Complementarmente, `poetry run ruff check .` deve retornar exit code 0.
- **Verificação determinística de conteúdo:** cada exigência textual dos critérios é provada por comando `rg` executado na raiz do repositório, com termo, arquivo-alvo e resultado esperado declarados. Presença exige saída `≥ 1`; ausência de fato histórico exige **zero linhas e exit code 1**. As buscas de ausência restringem-se aos cinco arquivos versionados (`README.md`, `AGENTS.md`, `docs/API_CONTRACT.md`, `docs/MATHEMATICAL_MODEL.md`, `docs/INFRA_AND_WORKER.md`); `docs/auditoria/` e `docs/NORMATIVA.md` ficam fora por registrarem o histórico normativo e de auditoria.

## 2. Matriz de Cobertura Obrigatória

| DOS | ETPs que cobrem | Evidência de wiring real |
|---|---|---|
| `DOS-001` | `ETP-002` | `docs/API_CONTRACT.md` → `app/api/schemas.py:SolveRequest` → `app/solver/utils.py:build_global_minutes` |
| `DOS-002` | `ETP-003` | `docs/API_CONTRACT.md` → `app/solver/engine.py:run_solver` → `app/worker/processor.py:_build_solve_response` |
| `DOS-003` | `ETP-001` | `README.md` → `app/api/routes.py:solve` → `app/api/dependencies.py:get_redis_connection` |
| `DOS-004` | `ETP-005` | `docs/INFRA_AND_WORKER.md` → `app/worker/processor.py:_save_result_to_redis` → `app/worker/tasks.py:_register_job_meta` |
| `DOS-005` | `ETP-006` | `README.md` → `.github/workflows/ci.yml` → `tests/test_e2e_lifecycle.py:TestE2ELifecycle` |
| `DOS-006` | `ETP-006` | `README.md` → `Dockerfile` → `docker-compose.prod.yml` |
| `DOS-007` | `ETP-003` | `docs/API_CONTRACT.md` → `app/api/schemas.py:SolveErrorResponse` → `app/worker/tasks.py:process_job` |
| `DOS-008` | `ETP-005` | `docs/INFRA_AND_WORKER.md` → `app/worker/processor.py:_send_webhook` → `app/solver/callbacks.py:StopAwareCallback` |
| `DOS-009` | `ETP-005` | `docs/INFRA_AND_WORKER.md` → `app/solver/callbacks.py:StopAwareCallback` → `app/worker/tasks.py:process_job` |
| `DOS-010` | `ETP-002` | `docs/API_CONTRACT.md` → `app/api/routes.py:solve` |
| `DOS-011` | `ETP-005`, `ETP-006` | `docs/INFRA_AND_WORKER.md` → `app/api/routes.py:solve` → `docker-compose.prod.yml` |
| `DOS-012` | `ETP-005` | `docs/INFRA_AND_WORKER.md` → `app/worker/tasks.py:on_job_failure` → `app/worker/sweeper.py:_sweep_once` |
| `DOS-013` | `ETP-005`, `ETP-006` | `docs/INFRA_AND_WORKER.md` → `app/worker/processor.py:_send_webhook` → `app/worker/sweeper.py:main` |
| `DOS-014` | `ETP-005`, `ETP-006` | `docs/INFRA_AND_WORKER.md` → `app/api/routes.py:health_check` → `app/api/dependencies.py:get_redis_connection` |
| `DOS-015` | `ETP-001`, `ETP-005` | `README.md` → `app/api/routes.py:solve` → `app/worker/tasks.py:process_job` |
| `DOS-016` | `ETP-006` | `README.md` → `pyproject.toml` → `scripts/optuna_calibrate.py:main` |
| `DOS-017` | `ETP-006` | `README.md` → `Dockerfile` → `docker-compose.prod.yml` |
| `DOS-018` | `ETP-001`, `ETP-006` | `README.md` → `docker-compose.prod.yml` → `app/api/routes.py:app` |
| `DOS-019` | `ETP-004` | `docs/MATHEMATICAL_MODEL.md` → `app/solver/engine.py:run_solver` |
| `DOS-020` | `ETP-004` | `docs/MATHEMATICAL_MODEL.md` → `app/solver/engine.py:run_solver` |
| `DOS-021` | `ETP-003` | `docs/API_CONTRACT.md` → `app/api/routes.py:stop_job` → `app/solver/callbacks.py:StopAwareCallback` |
| `DOS-022` | `ETP-004` | `docs/MATHEMATICAL_MODEL.md` → `app/solver/engine.py:run_solver` |
| `DOS-023` | `ETP-003` | `docs/API_CONTRACT.md` → `app/solver/engine.py:run_solver` → `app/worker/tasks.py:process_job` |
| `DOS-024` | `ETP-001`, `ETP-006` | `README.md` → `docs/API_CONTRACT.md` → `app/api/schemas.py:SolveRequest` |
| `DOS-025` | `ETP-001` | `README.md` → `app/worker/processor.py:_to_internal_groups` → `app/api/schemas.py:Meta` |
| `DOS-026` | `ETP-002`, `ETP-004` | `docs/MATHEMATICAL_MODEL.md` → `app/solver/engine.py:_sanitize_tiptur` → `app/solver/utils.py:parse_day_to_index` |
| `DOS-027` | `ETP-002`, `ETP-003` | `docs/API_CONTRACT.md` → `app/worker/processor.py:_to_internal_groups` → `app/api/routes.py:get_result` |
| `DOS-028` | `ETP-001`, `ETP-004`, `ETP-006` | `README.md` → `AGENTS.md` → `app/solver/engine.py:run_solver` |
| `DOS-029` | `ETP-004`, `ETP-006` | `README.md` → `app/worker/sweeper.py:main` → `app/solver/core.py:solve` |

### 2.1 Rastreabilidade dos Casos de Teste (`CTN-001` a `CTN-008`)

Comandos executados na raiz do repositório; presença exige saída `≥ 1`, ausência exige zero linhas e exit code 1. Toda evidência deve constar do commit das etapas indicadas.

| CTN | ETP(s) | Comando / Procedimento de verificação | Evidência esperada |
|---|---|---|---|
| `CTN-001` | `ETP-002`, `ETP-003` | `rg -c -e "allocations" -e "unassigned_groups" -e "suggestions" docs/API_CONTRACT.md`; `for f in version school_term_id label type class_ids coddis; do rg -q "\b$f\b" docs/API_CONTRACT.md; done`; `rg -q "SolveErrorResponse" docs/API_CONTRACT.md` | Distinção sala única / sem sala / divisão com sugestões; tabela dos seis campos ignorados; retorno polimórfico documentado |
| `CTN-002` | `ETP-001`, `ETP-004` | `rg -c "preassigned_room_id" docs/MATHEMATICAL_MODEL.md`; `rg -ci -e "cláusula pétrea" -e "soberania" docs/MATHEMATICAL_MODEL.md`; `rg -ci "blocos? A e B" docs/MATHEMATICAL_MODEL.md`; `rg -c "seg.*dom" docs/MATHEMATICAL_MODEL.md` | Soberania da pré-alocação declarada como invariante; convenções de bloco e dias civis locais |
| `CTN-003` | `ETP-004` | `rg -c "passo único" docs/MATHEMATICAL_MODEL.md`; `rg -c "max_ts" docs/MATHEMATICAL_MODEL.md`; `rg -q "coorte" docs/MATHEMATICAL_MODEL.md`; `rg -i -e "two-pass" -e "dois passes" docs/MATHEMATICAL_MODEL.md README.md docs/API_CONTRACT.md docs/INFRA_AND_WORKER.md` | Modelo de passo único; equação `/max_ts`; multiplicador de coorte; ausência de fato histórico (zero linhas) |
| `CTN-004` | `ETP-003`, `ETP-005` | `rg -c "melhor esforço" docs/API_CONTRACT.md docs/INFRA_AND_WORKER.md`; `rg -ci "quinze a oitenta e cinco" docs/API_CONTRACT.md docs/INFRA_AND_WORKER.md`; `rg -c -e "24 horas" -e "86400" docs/API_CONTRACT.md docs/INFRA_AND_WORKER.md`; `rg -c "stop_job" docs/API_CONTRACT.md docs/INFRA_AND_WORKER.md` | Parada cooperativa não remove fila; faixa 15–85%; marco 100% só em Redis; resgate 24 h |
| `CTN-005` | `ETP-003`, `ETP-005` | `rg -c "UNKNOWN" docs/API_CONTRACT.md`; `rg -c "SolveErrorResponse" docs/API_CONTRACT.md`; `rg -c "sinal de vida" docs/INFRA_AND_WORKER.md`; `rg -ci "não exib" docs/API_CONTRACT.md` | `UNKNOWN` → erro; protocolo heartbeat/varredura; recomendação de não exibir `trace` |
| `CTN-006` | `ETP-002`, `ETP-004` | `rg -c "pré-condi" docs/API_CONTRACT.md`; `rg -c "deduplica" docs/API_CONTRACT.md`; `rg -c "180" docs/API_CONTRACT.md docs/INFRA_AND_WORKER.md`; `rg -c "3500" docs/INFRA_AND_WORKER.md`; `rg -ci -e "4 GB" -e "4g" -e "quatro gigabytes" docs/INFRA_AND_WORKER.md` | Pré-condições do chamador; submissão sem deduplicação; `job_timeout` (+180 s); envelope 4 GB / 3500 MB |
| `CTN-007` | `ETP-001`, `ETP-005`, `ETP-006` | `rg -ci "rede (interna )?privada" README.md docs/INFRA_AND_WORKER.md`; `rg -ci -e "firewall" -e "controle de saída" README.md docs/INFRA_AND_WORKER.md`; `rg -ci "portugu" README.md`; `rg -ci -e "sem dados pessoais" -e "não trata dados pessoais" README.md docs/INFRA_AND_WORKER.md`; `rg -c "job_alive" docs/INFRA_AND_WORKER.md`; `rg -ci "sem senha" docs/INFRA_AND_WORKER.md` | Isolamento privado e egress por firewall; idioma português fixo; operador sem dados pessoais; tabela de retenção; Redis sem senha |
| `CTN-008` | `ETP-001`, `ETP-005`, `ETP-006` | `for p in app/api app/solver app/worker scripts; do rg -q "$p" README.md; done`; `rg -c "SWEEP_INTERVAL_SECONDS" docs/INFRA_AND_WORKER.md`; `rg -c "99" docs/INFRA_AND_WORKER.md`; `rg -c "optuna" docs/INFRA_AND_WORKER.md`; `rg -c "estágio único" docs/INFRA_AND_WORKER.md` | Quatro pacotes reais; variável de varredura; baseline 99; uso offline da calibração; imagem em estágio único |

## 3. Etapas Atômicas

### ETP-001 — docs(arquitetura): alinhar visao, pacotes reais e fronteira de rede

- **Leis, Diretrizes e Achados atendidos:** `DOS-003`, `DOS-015`, `DOS-018`, `DOS-024`, `DOS-025`, `DOS-028`, `INV-002`, `INV-003`, `INV-004`, `RGN-010`, `DTC-011`, `DTC-015`, `RRS-001`, `CTN-007`, `CTN-008`
- **Dependências:** `Nenhuma`
- **Alvos e Wiring Real:** `README.md` (existente), `AGENTS.md` (existente); a documentação é conectada a `app/api/routes.py:app`, `app/api/schemas.py:SolveRequest`, `app/solver/engine.py:run_solver` e `app/worker/tasks.py:process_job`.
- **Fora de Escopo Explícito:** não alterar `app/api/routes.py`, `app/api/schemas.py`, `app/solver/engine.py`, `app/worker/tasks.py` nem qualquer outro arquivo de código ou configuração.
- **Critério de Aceite e Verificação Dinâmica:**
  - **Comportamento verificável exigido:** `README.md` e `AGENTS.md` devem descrever o motor unificado de passo único (removendo menções ao antigo modelo de dois passes e ao diretório `app/core` inexistente), representar os **quatro pacotes reais** `app/api`, `app/solver`, `app/worker` e `scripts`, explicitar o acoplamento entre os módulos de rotas e de tarefas através de `app/api/schemas.py`, declarar o papel de executor efêmero sem tratamento de dados pessoais e sem guarda de histórico por semestre, documentar a ausência de autenticação nativa com a exigência de isolamento em rede interna privada e registrar que as **mensagens do serviço são emitidas exclusivamente em língua portuguesa** (`RGN-010`, `CTN-007`, `DOS-024`).
  - **Verificações determinísticas de conteúdo:**
    - `for p in app/api app/solver app/worker scripts; do rg -q "$p" README.md; done` → exit code 0 (quatro pacotes reais).
    - `rg -c "passo único" README.md` → saída `≥ 1`.
    - `rg -ci "exclusivamente em (língua )?portugu" README.md AGENTS.md` → saída `≥ 1` em ao menos um arquivo.
    - `rg -ci "rede interna privada" README.md` → saída `≥ 1`.
    - `rg -ci "autentica" README.md` → saída `≥ 1`.
    - `rg -ci "sem dados pessoais|não trata dados pessoais|executor efêmero" README.md` → saída `≥ 1`.
    - `rg -i "two-pass|two pass|dois passes" README.md AGENTS.md docs/API_CONTRACT.md docs/MATHEMATICAL_MODEL.md docs/INFRA_AND_WORKER.md` → zero linhas (exit code 1).
    - `rg -in "app/core|configurações globais|CORS, Redis URL" README.md AGENTS.md` → zero linhas (exit code 1).
  - **Verificação de regressão (3 rodadas estáveis):** conforme Seção 1.1 — `poetry run pytest` três vezes consecutivas com exit code 0 e `99 passed` em cada; `poetry run ruff check .` com exit code 0.
- **Status de Execução (Fase 4):** `[ ] Pendente`

### ETP-002 — docs(entrada): especificar validacao, pre-condicoes e campos do contrato

- **Leis, Diretrizes e Achados atendidos:** `DOS-001`, `DOS-010`, `DOS-026`, `DOS-027`, `INV-002`, `RGN-005`, `RGN-007`, `RGN-008`, `DTC-001`, `RRS-003`, `CTN-001`, `CTN-002`, `CTN-006`
- **Dependências:** `ETP-001`
- **Alvos e Wiring Real:** `docs/API_CONTRACT.md` (existente); a documentação é conectada a `app/api/routes.py:solve`, `app/api/schemas.py:SolveRequest`, `app/solver/utils.py:build_global_minutes` e `app/worker/processor.py:_to_internal_groups`.
- **Fora de Escopo Explícito:** não alterar `app/api/routes.py`, `app/api/schemas.py`, `app/solver/utils.py`, `app/worker/processor.py` nem adicionar validadores novos ao código.
- **Critério de Aceite e Verificação Dinâmica:**
  - **Comportamento verificável exigido:** `docs/API_CONTRACT.md` deve documentar que o aceite síncrono valida apenas tipos e restrições numéricas básicas enquanto o formato de dias (`seg` a `dom`), horários civis locais sem fuso e referências falham assincronamente no trabalhador, explicitar as pré-condições sob responsabilidade do chamador (identificadores únicos, integridade referencial e não sobreposição temporal na mesma turma), declarar que cada submissão gera um identificador novo sem deduplicação e listar a tabela de campos aceitos na entrada mas ignorados pelo motor (`version`, `school_term_id`, `label`, `type`, `class_ids`, `coddis`).
  - **Verificações determinísticas de conteúdo:**
    - `rg -c "seg.*dom" docs/API_CONTRACT.md` → saída `≥ 1`.
    - `rg -ci "sem fuso" docs/API_CONTRACT.md` → saída `≥ 1`.
    - `rg -c "assíncron" docs/API_CONTRACT.md` → saída `≥ 1`.
    - `rg -ci "pré-condi" docs/API_CONTRACT.md` → saída `≥ 1`.
    - `rg -c "deduplica" docs/API_CONTRACT.md` → saída `≥ 1`.
    - `for f in version school_term_id label type class_ids coddis; do rg -q "\b$f\b" docs/API_CONTRACT.md; done` → exit code 0.
  - **Verificação de regressão (3 rodadas estáveis):** conforme Seção 1.1 — `poetry run pytest` três vezes consecutivas com exit code 0 e `99 passed` em cada; `poetry run ruff check .` com exit code 0.
- **Status de Execução (Fase 4):** `[ ] Pendente`

### ETP-003 — docs(saida): documentar estados, divisao, resgate e contrato de erros

- **Leis, Diretrizes e Achados atendidos:** `DOS-002`, `DOS-007`, `DOS-021`, `DOS-023`, `DOS-027`, `INV-002`, `RGN-001`, `RGN-003`, `RGN-004`, `DTC-004`, `DTC-014`, `CTN-001`, `CTN-004`, `CTN-005`
- **Dependências:** `ETP-002`
- **Alvos e Wiring Real:** `docs/API_CONTRACT.md` (existente); a documentação é conectada a `app/api/routes.py:stop_job`, `app/api/routes.py:get_result`, `app/api/schemas.py:SolveResponse`, `app/api/schemas.py:SolveErrorResponse`, `app/worker/tasks.py:on_job_failure` e `app/worker/sweeper.py:_handle_orphan`.
- **Fora de Escopo Explícito:** não alterar `app/api/routes.py`, `app/api/schemas.py`, `app/worker/tasks.py`, `app/worker/sweeper.py` nem modificar os esquemas de resposta.
- **Critério de Aceite e Verificação Dinâmica:**
  - **Comportamento verificável exigido:** `docs/API_CONTRACT.md` deve documentar a semântica mantida de `allocations`, `unassigned_groups` e `suggestions` (explicando que divisões completas exigem validação humana no cliente antes da reserva), o funcionamento cooperativo do pedido de parada em regime de melhor esforço (dependente de nova solução intermediária e sem remoção da fila), o mapeamento de tempo esgotado sem solução (`UNKNOWN`) para `SolveErrorResponse` com estado de erro, o retorno polimórfico com código de sucesso na rota de resgate tanto para `SolveResponse` quanto para `SolveErrorResponse`, a preservação do resultado por 24 horas e os três emissores de erro com recomendação de não exibir `trace` ao operador final.
  - **Verificações determinísticas de conteúdo:**
    - `rg -c "unassigned_groups" docs/API_CONTRACT.md` → saída `≥ 1`.
    - `rg -c "suggestions" docs/API_CONTRACT.md` → saída `≥ 1`.
    - `rg -c "melhor esforço" docs/API_CONTRACT.md` → saída `≥ 1`.
    - `rg -c "UNKNOWN" docs/API_CONTRACT.md` → saída `≥ 1`.
    - `rg -c "SolveErrorResponse" docs/API_CONTRACT.md` → saída `≥ 1`.
    - `rg -ci "não exib" docs/API_CONTRACT.md` → saída `≥ 1`.
    - `rg -c "24 horas|86400" docs/API_CONTRACT.md` → saída `≥ 1`.
  - **Verificação de regressão (3 rodadas estáveis):** conforme Seção 1.1 — `poetry run pytest` três vezes consecutivas com exit code 0 e `99 passed` em cada; `poetry run ruff check .` com exit code 0.
- **Status de Execução (Fase 4):** `[ ] Pendente`

### ETP-004 — docs(modelo): alinhar passo unico, trava manual e funcao objetivo

- **Leis, Diretrizes e Achados atendidos:** `DOS-019`, `DOS-020`, `DOS-022`, `DOS-026`, `DOS-028`, `DOS-029`, `INV-001`, `INV-002`, `RGN-002`, `RGN-006`, `RGN-008`, `DTC-014`, `DTC-015`, `RRS-003`, `CTN-002`, `CTN-003`, `CTN-006`
- **Dependências:** `ETP-001`
- **Alvos e Wiring Real:** `docs/MATHEMATICAL_MODEL.md` (existente); a documentação é conectada a `app/solver/engine.py:run_solver`, `app/solver/utils.py:parse_day_to_index`, `app/solver/core.py:solve` e `scripts/optuna_calibrate.py:run_calibration`.
- **Fora de Escopo Explícito:** não alterar `app/solver/engine.py`, `app/solver/utils.py`, `app/solver/core.py`, `scripts/optuna_calibrate.py` nem modificar pesos ou restrições do modelo.
- **Critério de Aceite e Verificação Dinâmica:**
  - **Comportamento verificável exigido:** `docs/MATHEMATICAL_MODEL.md` deve apresentar a numeração contínua e completa das restrições rígidas e flexíveis do código real, consagrar a cláusula pétrea (`INV-001`) sobre a responsabilidade do chamador na capacidade relaxada e a soberania absoluta de `preassigned_room_id`, descrever a fórmula exata da penalidade por horário sem sala dividida por `max_ts` (sem prometer piso por grupo quando a turma tem menos horários que `max_ts` nem prioridade absoluta de coorte sobre quebra), detalhar a inferência de blocos pelo prefixo textual `A`/`B` e normalização de `tiptur`, registrar o envelope nominal de referência (180 grupos, 37 salas, ~100 horários, 300 segundos e ~12,6 mil variáveis booleanas), documentar o funcionamento offline de `scripts/optuna_calibrate.py` e registrar que `app/solver/core.py` é um módulo residual inativo.
  - **Verificações determinísticas de conteúdo:**
    - `rg -c "passo único" docs/MATHEMATICAL_MODEL.md` → saída `≥ 1`.
    - `rg -c "preassigned_room_id" docs/MATHEMATICAL_MODEL.md` → saída `≥ 1`.
    - `rg -c "max_ts" docs/MATHEMATICAL_MODEL.md` → saída `≥ 1`.
    - `rg -c "tiptur" docs/MATHEMATICAL_MODEL.md` → saída `≥ 1`.
    - `rg -c "180 grupos" docs/MATHEMATICAL_MODEL.md` → saída `≥ 1`; `rg -c "37 salas" docs/MATHEMATICAL_MODEL.md` → saída `≥ 1`.
    - `rg -c "core.py" docs/MATHEMATICAL_MODEL.md` → saída `≥ 1`.
    - `rg -ci "offline" docs/MATHEMATICAL_MODEL.md` → saída `≥ 1`.
    - `rg -i "two-pass|dois passes" docs/MATHEMATICAL_MODEL.md README.md docs/API_CONTRACT.md docs/INFRA_AND_WORKER.md` → zero linhas (exit code 1).
  - **Verificação de regressão (3 rodadas estáveis):** conforme Seção 1.1 — `poetry run pytest` três vezes consecutivas com exit code 0 e `99 passed` em cada; `poetry run ruff check .` com exit code 0.
- **Status de Execução (Fase 4):** `[ ] Pendente`

### ETP-005 — docs(worker): detalhar chaves, notificacoes, varredor e retencao

- **Leis, Diretrizes e Achados atendidos:** `DOS-004`, `DOS-008`, `DOS-009`, `DOS-011`, `DOS-012`, `DOS-013`, `DOS-014`, `DOS-015`, `INV-002`, `INV-003`, `INV-004`, `RGN-009`, `DTC-005`, `DTC-006`, `DTC-007`, `DTC-008`, `DTC-009`, `DTC-010`, `DTC-011`, `RRS-001`, `RRS-002`, `CTN-004`, `CTN-005`, `CTN-007`, `CTN-008`
- **Dependências:** `ETP-003`, `ETP-004`
- **Alvos e Wiring Real:** `docs/INFRA_AND_WORKER.md` (existente); a documentação é conectada a `app/api/dependencies.py:get_redis_connection`, `app/api/routes.py:job_timeout`, `app/solver/callbacks.py:StopAwareCallback`, `app/worker/tasks.py:process_job`, `app/worker/processor.py:_send_webhook` e `app/worker/sweeper.py:_sweep_once`.
- **Fora de Escopo Explícito:** não alterar `app/api/dependencies.py`, `app/api/routes.py`, `app/solver/callbacks.py`, `app/worker/tasks.py`, `app/worker/processor.py` nem `app/worker/sweeper.py`.
- **Critério de Aceite e Verificação Dinâmica:**
  - **Comportamento verificável exigido:** `docs/INFRA_AND_WORKER.md` deve substituir referências ambíguas de arquivos pelos módulos reais `app/worker/tasks.py`, `app/worker/processor.py` e `app/worker/sweeper.py`, apresentar a matriz completa das cinco chaves do Redis (`result`, `progress`, `stop_job`, `job_meta`, `job_alive`) com produtores, consumidores e tempos de expiração (86400 s para resultado/metadados, 3600 s para progresso/parada e 30 s renovados a cada 15 s para sinal de vida), documentar a ausência de expurgo sob demanda, explicar o protocolo de tentativa única dos webhooks (10 s para resultado e 3 s em fluxo paralelo para progresso entre 15% e 85%, com 100% gravado apenas no Redis), registrar o cálculo `job_timeout = time_limit_seconds + 180`, explicar que a rota de saúde é estática e incluir o guia de diagnóstico por logs em saída padrão.
  - **Cláusulas obrigatórias de segurança e retenção:**
    - **Armazenamento local de calibração (`DOS-004`, PLN-003):** registrar que payloads institucionais reais são lidos/persistidos localmente em `tmp/optuna_payloads/*.json` por `scripts/optuna_calibrate.py:load_payloads`, **fora do controle de versão e sem política de expiração ou expurgo**, registrando a ratificação dessa natureza como pendência externa `PND-013`/`PND-004`.
    - **Egress sem allowlist (PLN-005):** registrar que o trabalhador e o varredor disparam webhooks diretamente para os endereços informados no payload, **sem lista interna de restrição de destinos no código** (vetor SSRF), e que a restrição de saída dos containers ao servidor da aplicação principal é requisito de infraestrutura de rede, conforme `DTC-005`, `CTN-007` e `RRS-001` (`app/worker/processor.py:_send_webhook`, `app/worker/sweeper.py`, `app/solver/callbacks.py`).
    - **Escrita terminal sem trava atômica (PLN-006):** documentar os **três escritores** de `result:{job_id}` (`app/worker/tasks.py` no sucesso e na exceção; `app/worker/sweeper.py` no órfão), a verificação de existência prévia não atômica e o risco residual formalmente aceito de sobrescrita de sucesso por erro (`DTC-008`, `RRS-002`).
    - **Logs com conteúdo de terceiros:** orientar que os logs em stdout incluem URL e corpo de resposta de webhooks e que o acesso aos logs dos containers deve ser restrito.
  - **Verificações determinísticas de conteúdo:**
    - `for k in result progress stop_job job_meta job_alive; do rg -q "$k" docs/INFRA_AND_WORKER.md; done` → exit code 0.
    - `rg -c "86400" docs/INFRA_AND_WORKER.md` → `≥ 1`; `rg -c "3600" docs/INFRA_AND_WORKER.md` → `≥ 1`; `rg -c "job_alive" docs/INFRA_AND_WORKER.md` → `≥ 1`.
    - `rg -ci "sem lista interna de restrição|sem allowlist|sem filtro interno" docs/INFRA_AND_WORKER.md` → `≥ 1`.
    - `rg -ci "firewall|controle de saída|restringir a saída" docs/INFRA_AND_WORKER.md` → `≥ 1`.
    - `rg -ci "sem trava atômica|trava atômica" docs/INFRA_AND_WORKER.md` → `≥ 1`.
    - `rg -ci "três escritores" docs/INFRA_AND_WORKER.md` → `≥ 1`.
    - `rg -c "tmp/optuna_payloads" docs/INFRA_AND_WORKER.md` → `≥ 1`.
    - `rg -ci "sem política de retenção|sem política de expurgo|sem expiração|sem expurgo" docs/INFRA_AND_WORKER.md` → `≥ 1`.
    - `rg -c "PND-013" docs/INFRA_AND_WORKER.md` → `≥ 1`.
    - `rg -c "job_timeout" docs/INFRA_AND_WORKER.md` → `≥ 1`; `rg -c "180" docs/INFRA_AND_WORKER.md` → `≥ 1`.
    - `rg -ci "não exib|restrição de acesso" docs/INFRA_AND_WORKER.md` → `≥ 1` (logs).
  - **Verificação de regressão (3 rodadas estáveis):** conforme Seção 1.1 — `poetry run pytest` três vezes consecutivas com exit code 0 e `99 passed` em cada; `poetry run ruff check .` com exit code 0.
- **Status de Execução (Fase 4):** `[ ] Pendente`

### ETP-006 — docs(operacao): documentar variaveis, containers, pacotes e baseline

- **Leis, Diretrizes e Achados atendidos:** `DOS-005`, `DOS-006`, `DOS-011`, `DOS-013`, `DOS-014`, `DOS-016`, `DOS-017`, `DOS-018`, `DOS-024`, `DOS-028`, `DOS-029`, `INV-002`, `RGN-010`, `DTC-002`, `DTC-003`, `DTC-007`, `DTC-010`, `DTC-012`, `DTC-013`, `DTC-015`, `RRS-001`, `RRS-004`, `CTN-007`, `CTN-008`
- **Dependências:** `ETP-005`
- **Alvos e Wiring Real:** `README.md` (existente), `AGENTS.md` (existente), `docs/INFRA_AND_WORKER.md` (existente); a documentação é conectada a `.env.example`, `Dockerfile`, `docker-compose.prod.yml`, `pyproject.toml` e `.github/workflows/ci.yml`.
- **Fora de Escopo Explícito:** não alterar `.env.example`, `Dockerfile`, `docker-compose.prod.yml`, `docker-compose.yml`, `pyproject.toml`, `poetry.lock`, `.github/workflows/ci.yml` nem arquivos de teste em `tests/test_e2e_lifecycle.py`.
- **Critério de Aceite e Verificação Dinâmica:**
  - **Comportamento verificável exigido:** a documentação consolidada em `README.md`, `AGENTS.md` e `docs/INFRA_AND_WORKER.md` deve listar todas as variáveis de ambiente lidas pelo código e pelos arquivos de composição (incluindo `SWEEP_INTERVAL_SECONDS` e a diferença entre o valor padrão de `REDIS_URL` no código e no exemplo), descrever o empacotamento real (`Dockerfile` em estágio único sobre Debian Trixie com dois trabalhadores Uvicorn e `docker-compose.prod.yml` com trabalhador serial único, `container_name` fixo), documentar o fluxo real de implantação e reversão manual, inventariar as dependências fixadas para Python 3.14 (explicando a presença de `optuna` no grupo principal para uso offline e registrando os alertas transitivos conhecidos) e descrever o estado exato do baseline executável (99 testes aprovados com simuladores em memória).
  - **Fatos obrigatórios de infraestrutura e cobertura (PLN-007):**
    - `DTC-002`: nomear as **três lacunas de cobertura de testes** — processo varredor de órfãos, sinal de vida (`job_alive`) e falha não capturada da fila (`on_job_failure`).
    - `DTC-007`: registrar o limite de **4 GB** no container do trabalhador, o teto de **3500 MB** no solucionador e os **4 fluxos paralelos de busca**.
    - `DTC-010`: registrar que a instância produtiva do Redis usa **volume persistente sem teto de memória** (`maxmemory` ausente).
    - `DTC-013`: registrar a execução do container **sem usuário restrito** (root) e o Redis **sem senha** em rede interna de containers.
    - `DOS-018`: registrar a **publicação de porta no host** (`${API_HOST_PORT:-8015}:8000`) **sem TLS nativo**, condicionada à diretriz de rede privada (`INV-004`).
  - **Verificações determinísticas de conteúdo:**
    - `rg -c "SWEEP_INTERVAL_SECONDS" docs/INFRA_AND_WORKER.md` → `≥ 1`; `rg -c "REDIS_URL" docs/INFRA_AND_WORKER.md` → `≥ 1`.
    - `rg -c "estágio único" docs/INFRA_AND_WORKER.md` → `≥ 1`; `rg -c "3.14" docs/INFRA_AND_WORKER.md` → `≥ 1`; `rg -c "optuna" docs/INFRA_AND_WORKER.md` → `≥ 1`.
    - `rg -c "3500" docs/INFRA_AND_WORKER.md` → `≥ 1`; `rg -ci "4 fluxos|quatro fluxos" docs/INFRA_AND_WORKER.md` → `≥ 1`; `rg -ci "4 GB|4g|quatro gigabytes" docs/INFRA_AND_WORKER.md` → `≥ 1`.
    - `rg -ci "sem usuário restrito|root" docs/INFRA_AND_WORKER.md` → `≥ 1`; `rg -ci "sem senha|sem autenticação" docs/INFRA_AND_WORKER.md` → `≥ 1`.
    - `rg -ci "sem teto de memória|maxmemory" docs/INFRA_AND_WORKER.md` → `≥ 1`.
    - `rg -ci "sem TLS|TLS nativo" docs/INFRA_AND_WORKER.md` → `≥ 1`; `rg -c "8015" docs/INFRA_AND_WORKER.md` → `≥ 1`.
    - `rg -c "99" docs/INFRA_AND_WORKER.md` → `≥ 1`.
    - `rg -ci "varredor" docs/INFRA_AND_WORKER.md` → `≥ 1`; `rg -ci "sinal de vida" docs/INFRA_AND_WORKER.md` → `≥ 1`; `rg -ci "falha não capturada da fila|on_job_failure" docs/INFRA_AND_WORKER.md` → `≥ 1`.
    - `rg -ci "PND-004" README.md docs/INFRA_AND_WORKER.md` → `≥ 1`.
  - **Verificação de regressão (3 rodadas estáveis):** conforme Seção 1.1 — `poetry run pytest` três vezes consecutivas com exit code 0 e `99 passed` em cada; `poetry run ruff check .` com exit code 0.
- **Status de Execução (Fase 4):** `[ ] Pendente`

## 4. Grafo de Dependências (DAG)

```mermaid
graph TD
  ETP001[ETP-001] --> ETP002[ETP-002]
  ETP002[ETP-002] --> ETP003[ETP-003]
  ETP001[ETP-001] --> ETP004[ETP-004]
  ETP003[ETP-003] --> ETP005[ETP-005]
  ETP004[ETP-004] --> ETP005[ETP-005]
  ETP005[ETP-005] --> ETP006[ETP-006]
```

## 5. Riscos, Migrações, Rollback e Pontos de Atenção

- **Riscos de regressão e mitigações:**
  - Como `INV-002` veda qualquer alteração em código de produção, testes, contratos, manifestos ou arquivos de containers, o risco de regressão funcional no runtime é nulo, devendo cada etapa executar as verificações determinísticas de conteúdo e `poetry run pytest` (3 rodadas, `99 passed`) e `poetry run ruff check .` para comprovar conteúdo e árvore de código intactos.
  - Justificativa de atomicidade e exceção documental: as etapas citam os módulos de produção apenas como pontos de conexão e verificação somente leitura para a documentação, mantendo o raio de explosão restrito aos cinco arquivos Markdown versionados.
  - Os comandos `rg` de presença reprovam o commit quando o termo obrigatório não é redigido; os comandos de ausência reprovam quando o fato histórico defasado (dois passes ou diretório de configuração inexistente) permanece nos cinco arquivos versionados.
- **Estratégia de rollback:** cada etapa gera um commit atômico independente.
- **Dúvidas residuais:** a ratificação externa do papel de operador e dos prazos de retenção dos payloads históricos permanece como pendência `PND-013`/`PND-004`, fora do escopo de código deste ciclo.

## 6. Verificação Global do Plano

- [ ] 100% dos itens deliberados estão cobertos na Matriz de Cobertura.
- [ ] Todos os `ETP-xxx` possuem os 6 campos obrigatórios preenchidos.
- [ ] Cada `ETP-xxx` contém verificações determinísticas de conteúdo (presença e ausência) com termo, arquivo-alvo e resultado esperado.
- [ ] A definição operacional de "3 rodadas estáveis" (3x `poetry run pytest`, exit 0, `99 passed`) consta da Seção 1.1.
- [ ] A tabela de rastreabilidade `CTN-001` a `CTN-008` (Seção 2.1) associa etapa, comando/procedimento e evidência a cada caso.
- [ ] Cada etapa respeita `max_arquivos_por_etapa` ou traz `Justificativa de Atomicidade`.
- [ ] Todos os arquivos citados existem no repositório ou estão marcados como `(novo arquivo)` na própria ocorrência.
- [ ] Nenhuma etapa cria código órfão sem wiring real.
- [ ] O DAG não contém ciclos nem referências inexistentes.
