# Projeto: Alocacao Solver (Microserviço Python)

## 🎯 Contexto do Projeto
Este é um microserviço construído em Python, responsável por resolver o Problema de Alocação de Salas (University Course Timetabling Problem - UCTP) do Instituto de Matemática e Estatística da USP. 
Ele atua como um worker assíncrono: recebe requisições JSON de um monólito Laravel, processa as otimizações matemáticas com o Google OR-Tools CP-SAT em **passo único** (variável tridimensional `Y[grupo, horário, sala]`) e devolve os resultados via Webhook.

O serviço é um **executor efêmero e sem dados pessoais**: opera sobre identificadores institucionais e contagens agregadas de demanda e não mantém guarda de histórico por período letivo (responsabilidade do monólito). As rotas operacionais exigem o cabeçalho `X-Webhook-Token` igual a `ALOCACAO_SOLVER_API_TOKEN` (fail-closed quando ausente/inválido) e os webhooks de saída enviam o mesmo cabeçalho; `GET /health` é público (`{"status":"ok"}`). A operação **exclusivamente em rede interna privada** permanece obrigatória como defesa adicional e não substitui o token.

## 🛠️ Stack Tecnológica e Ferramental
- **Linguagem Base:** Python 3.14 (imagem Docker: `python:3.14-slim-trixie`)
- **API Web:** FastAPI + Uvicorn
- **Validação e Tipagem:** Pydantic v2
- **Fila/Background Jobs:** RQ (Redis Queue)
- **Motor Matemático:** Google OR-Tools (CP-SAT Solver)
- **Gerenciador de Dependências:** Poetry

## 📦 Arquitetura Real dos Pacotes

- `app/api/` — interface web FastAPI: `routes.py`, `dependencies.py` (configuração centralizada `get_redis_url`, `get_solver_api_token`, `get_sweep_interval_seconds`, validação de boot `validate_runtime_config`, `get_redis_connection` e autenticação `require_api_token`) e `schemas.py`.
- `app/solver/` — núcleo matemático: `engine.py` (motor unificado de passo único), `callbacks.py`, `utils.py` e o módulo residual inativo `core.py`.
- `app/worker/` — trabalhador de fila RQ: `tasks.py`, `processor.py` e `sweeper.py`.
- `scripts/` — utilitários offline, como `optuna_calibrate.py` para calibração de pesos (não integra a imagem de produção).

**Acoplamento real:** `app/api/routes.py` importa `process_job` e `on_job_failure` de `app/worker/tasks.py`; no sentido inverso, `app/worker/tasks.py`, `processor.py` e `sweeper.py` importam `SolveRequest`, `SolveResponse` e `SolveErrorResponse` de `app/api/schemas.py`. O módulo de esquemas é o contrato compartilhado entre rotas e tarefas.

## ⚙️ Configuração, Empacotamento e Baseline

- **Variáveis de ambiente lidas pelo código:** `REDIS_URL` (`get_redis_url`, default `redis://localhost:6379/0` no código; compose e `.env.example` usam `redis://redis:6379`), `ALOCACAO_SOLVER_API_TOKEN` (`get_solver_api_token`; sem default, `.env.example` vazio, ausência mantém rotas operacionais em fail-closed e webhooks sem cabeçalho com aviso), `SWEEP_INTERVAL_SECONDS` (`get_sweep_interval_seconds`, default `30`, presente no `.env.example` como `30`), `CP_SAT_NUM_SEARCH_WORKERS` (default `4`) e `CP_SAT_MAX_MEMORY_MB` (sem default no código; compose e `.env.example` usam `3500`). Lidas apenas pelos arquivos de composição: `API_HOST_PORT` (default `8015`), `WORKER_MEM_LIMIT` e `WORKER_MEMSWAP_LIMIT` (ambas `4g`). Os composes não usam `env_file`: todas as variáveis são declaradas inline com `${VAR:-default}` e vêm do ambiente (no deploy, do campo de variáveis da stack no Portainer); `.env` local é opcional e serve apenas para interpolação. A divergência de `REDIS_URL` entre código e compose/`.env.example` é premissa de operação documentada. `validate_runtime_config` valida `REDIS_URL` e a conexão com o Redis no boot da API (`lifespan`), de `process_job` e de `sweeper.main`, sem registrar segredo; `GET /health` permanece público. Inventário completo em `docs/INFRA_AND_WORKER.md`.
- **Empacotamento:** `Dockerfile` em **estágio único** sobre `python:3.14-slim-trixie` (Debian Trixie), rodando como **root** (sem `USER`) e subindo a API com `uvicorn --workers 2`. O `docker-compose.yml` é a stack única (dev/homolog/prod) e usa trabalhador RQ **serial em instância única**, `container_name` fixos (`alocacao-redis`, `alocacao-api`, `alocacao-worker`, `alocacao-sweeper`) e a API na rede externa `web` com aliases `solver-api`/`solver-api-1`; o Redis usa a imagem própria `redis:7-alpine` (não é construído pelo `Dockerfile`). `docker-compose.dev.yml` é apenas para desenvolvimento local com bind mount e reload.
- **Contrato e estados:** versão corrente `1.1.0` (aceita payloads `1.0.0` e `1.1.0`), com os seis campos opcionais (`meta.generated_at`, `meta.builder_class`, `groups[].nomdis`, `groups[].codtur`, `groups[].historical_adjustment_applied`, `groups[].historical_adjustment_metadata`) e `extra="ignore"`; `priority_weight` não pertence a `Config` (extra ignorado). `stopped` representa solução parcial com listas parciais e `infeasible` retorna listas vazias; atribuições parciais por horário não são exportadas. Detalhes em `docs/API_CONTRACT.md` (§4) e `docs/INFRA_AND_WORKER.md`.
- **Implantação/reversão:** deploy via stack do Portainer a partir do repositório (`docker-compose.yml`), com as variáveis no campo da stack (contrato em `.env.example`) e sem `.env` no servidor; alternativa manual por `docker compose up -d --build`, com reversão por `git checkout` do commit/tag anterior seguido de rebuild. Mudanças de autenticação seguem a seção `Ordem de implantação (rollout) e rollback` de `docs/INFRA_AND_WORKER.md`.
- **Baseline:** `poetry run pytest` → 154 testes aprovados com simuladores em memória (`fakeredis`/`respx`); `poetry run ruff check .` e `poetry run ruff format --check .` limpos; `poetry check --lock` consistente. A cobertura atual inclui configuração/boot, autenticação e fail-closed, propagação do token nos webhooks (incluindo `on_job_failure`), contrato `1.1.0`, semântica de estados e estado desconhecido do CP-SAT. Ainda não há teste automatizado dedicado do ciclo completo do varredor de órfãos (`_sweep_once`/`_handle_orphan`) nem da expiração do heartbeat (`job_alive`). O CI mantém `ruff check` e `pytest` como gates.

## 📂 Progressive Disclosure (Leia antes de codar)
Não adivinhe regras de negócio. Dependendo da tarefa que você (Agente IA) for realizar, leia obrigatoriamente o documento correspondente:
- 📜 Se for mexer nos **Endpoints, Schemas Pydantic ou Request/Response**: LEIA `docs/API_CONTRACT.md`
- 🧠 Se for mexer na **Lógica do Solver, Variáveis Booleanas ou Restrições**: LEIA `docs/MATHEMATICAL_MODEL.md`
- ⚙️ Se for mexer na **Conexão Redis, RQ Worker, Webhook ou Callbacks**: LEIA `docs/INFRA_AND_WORKER.md`

## ⚠️ Regras Críticas de Desenvolvimento (Diretrizes)
1. **Performance Matemática:** O OR-Tools CP-SAT não deve usar matrizes de conflitos $O(N^2)$. Utilize sempre `NewOptionalIntervalVar` e `AddNoOverlap` convertendo a semana para minutos contínuos (consulte o `MATHEMATICAL_MODEL.md`). O modelo é resolvido em passo único sobre `Y[grupo, horário, sala]`, sem segundo passe.
2. **Separação de Contextos (Clean Architecture):** A lógica matemática (`app/solver/`) não pode ter dependências da API Web (`app/api/`). O worker (`app/worker/`) atua como a cola entre a fila e a matemática, e `app/api/schemas.py` é o contrato Pydantic compartilhado entre rotas e tarefas.
3. **Morte Graciosa (Stop Search):** O solver precisa herdar de `CpSolverSolutionCallback` para checar no Redis sinais de interrupção (Soft Stops) enviados pelo Laravel.
4. **Tratamento de Exceções:** Nunca deixe o worker do RQ "morrer calado". Todo crash no Python deve ser interceptado (try/except), logado e empurrado para o Webhook de resposta no formato de erro.
5. **Tipagem Estrita:** Use *Type Hints* nativos do Python em todas as funções. Valide todas as entradas com Pydantic.

## 🔐 Fronteira de Confiança, Privacidade e Idioma
- **Autenticação bilateral (`X-Webhook-Token`):** `POST /api/v1/solve`, `POST /api/v1/jobs/{job_id}/stop` e `GET /api/v1/jobs/{job_id}/result` exigem o cabeçalho `X-Webhook-Token` igual a `ALOCACAO_SOLVER_API_TOKEN`; ausente/inválido responde `401` sem efeitos colaterais, e token não configurado recusa a operação em fail-closed. Os webhooks de progresso, resultado e erro enviam o mesmo cabeçalho quando o token está configurado. `GET /health` é público e retorna `{"status":"ok"}`. Não há autorização por posse de job nem allowlist de webhooks.
- **Rede privada obrigatória como defesa adicional:** o serviço deve operar exclusivamente em rede interna privada, isolado por firewall, sem exposição pública direta das portas; esse isolamento não substitui o token `X-Webhook-Token`.
- **Executor efêmero:** não trata dados pessoais nem guarda histórico por período letivo; essa responsabilidade é do monólito Laravel. Os dados no Redis expiram automaticamente, sem expurgo manual.
- **Idioma:** todas as mensagens do serviço (HTTP, webhooks, logs e erros) são emitidas exclusivamente em língua portuguesa.

## 💻 Comandos de Ambiente (Workflow)
Sempre que precisar executar, testar ou instalar pacotes, use estes comandos via Poetry:
- **Instalar/Atualizar dependências:** `poetry install`
- **Adicionar um pacote novo:** `poetry add <pacote>`
- **Rodar a API local (Dev):** `poetry run uvicorn app.api.routes:app --host 0.0.0.0 --port 8000 --reload`
- **Iniciar o Worker do RQ:** `poetry run rq worker`
- **Rodar os Testes:** `poetry run pytest` (Mantenha a suíte de testes verde antes de finalizar uma tarefa)
- **Linter e Formatação:** `poetry run ruff check .` e `poetry run ruff format .`

### 🐳 Docker Compose (Desenvolvimento)
O `docker-compose.dev.yml` usa bind mount `.:/app` nos serviços `api` e `worker`, refletindo mudanças no código-fonte nos containers sem rebuild. A API usa `uvicorn --reload`; o worker (`rq worker`) não possui hot reload e precisa ser reiniciado após alterações. Não há `env_file`: as variáveis têm defaults inline e podem ser sobrescritas por variáveis de shell ou por um `.env` local opcional (interpolação do Compose):
- **Build e subir ambiente:** `docker compose -f docker-compose.dev.yml up -d --build`
- **Rodar testes dentro do container:** `docker exec <nome-do-container-api> poetry run pytest`