# Projeto: Alocacao Solver (Microserviço Python)

## 🎯 Contexto do Projeto
Este é um microserviço construído em Python, responsável por resolver o Problema de Alocação de Salas (University Course Timetabling Problem - UCTP) do Instituto de Matemática e Estatística da USP. 
Ele atua como um worker assíncrono: recebe requisições JSON de um monólito Laravel, processa as otimizações matemáticas com o Google OR-Tools CP-SAT em **passo único** (variável tridimensional `Y[grupo, horário, sala]`) e devolve os resultados via Webhook.

O serviço é um **executor efêmero e sem dados pessoais**: opera sobre identificadores institucionais e contagens agregadas de demanda, não mantém guarda de histórico por período letivo (responsabilidade do monólito) e não implementa autenticação nativa, exigindo operação **exclusivamente em rede interna privada**.

## 🛠️ Stack Tecnológica e Ferramental
- **Linguagem Base:** Python 3.14 (imagem Docker: `python:3.14-slim-trixie`)
- **API Web:** FastAPI + Uvicorn
- **Validação e Tipagem:** Pydantic v2
- **Fila/Background Jobs:** RQ (Redis Queue)
- **Motor Matemático:** Google OR-Tools (CP-SAT Solver)
- **Gerenciador de Dependências:** Poetry

## 📦 Arquitetura Real dos Pacotes

- `app/api/` — interface web FastAPI: `routes.py`, `dependencies.py` e `schemas.py`.
- `app/solver/` — núcleo matemático: `engine.py` (motor unificado de passo único), `callbacks.py`, `utils.py` e o módulo residual inativo `core.py`.
- `app/worker/` — trabalhador de fila RQ: `tasks.py`, `processor.py` e `sweeper.py`.
- `scripts/` — utilitários offline, como `optuna_calibrate.py` para calibração de pesos (não integra a imagem de produção).

**Acoplamento real:** `app/api/routes.py` importa `process_job` e `on_job_failure` de `app/worker/tasks.py`; no sentido inverso, `app/worker/tasks.py`, `processor.py` e `sweeper.py` importam `SolveRequest`, `SolveResponse` e `SolveErrorResponse` de `app/api/schemas.py`. O módulo de esquemas é o contrato compartilhado entre rotas e tarefas.

## ⚙️ Configuração, Empacotamento e Baseline

- **Variáveis de ambiente lidas pelo código:** `REDIS_URL` (default `redis://localhost:6379/0` no código; `.env.example` usa `redis://redis:6379`), `SWEEP_INTERVAL_SECONDS` (default `30`), `CP_SAT_NUM_SEARCH_WORKERS` (default `4`) e `CP_SAT_MAX_MEMORY_MB` (sem default no código; compose usa `3500`). Lidas apenas pelos arquivos de composição: `API_HOST_PORT` (default `8015`), `WORKER_MEM_LIMIT` e `WORKER_MEMSWAP_LIMIT` (ambas `4g`). Inventário completo em `docs/INFRA_AND_WORKER.md`.
- **Empacotamento:** `Dockerfile` em **estágio único** sobre `python:3.14-slim-trixie` (Debian Trixie), rodando como **root** (sem `USER`) e subindo a API com `uvicorn --workers 2`. O `docker-compose.prod.yml` usa trabalhador RQ **serial em instância única** e `container_name` fixos (`alocacao-redis`, `alocacao-api`, `alocacao-worker`, `alocacao-sweeper`).
- **Implantação/reversão:** manual, por `docker compose -f docker-compose.prod.yml up -d --build` e reversão por `git checkout` do commit/tag anterior seguido de rebuild.
- **Baseline:** `poetry run pytest` → 99 testes aprovados com simuladores em memória (`fakeredis`/`respx`); `poetry run ruff check .` limpo. Não há testes automatizados para o varredor de órfãos, o sinal de vida (`job_alive`) nem `on_job_failure`; `ruff format --check` ainda reformataria `app/worker/sweeper.py` (não é gate de CI).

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
- **Rede privada obrigatória:** o serviço não possui autenticação nativa, autorização por posse de job nem allowlist de webhooks; deve operar exclusivamente em rede interna privada, isolado por firewall, sem exposição pública direta das portas.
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
O `docker-compose.yml` usa bind mount `.:/app` nos serviços `api` e `worker`, refletindo mudanças no código-fonte automaticamente nos containers sem rebuild:
- **Build e subir ambiente:** `docker compose build api worker && docker compose up -d`
- **Rodar testes dentro do container:** `docker exec <nome-do-container-api> poetry run pytest`