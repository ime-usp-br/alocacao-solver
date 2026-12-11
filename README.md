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
       | 6. Grava progress:job_id (Polled)     |  - Gera Sugestões       |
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
└── docker-compose.yml       # Orquestração local (API + Worker + Redis)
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

- **Sem autenticação nativa:** as rotas não implementam autenticação, autorização por posse de job nem lista interna de destinos de notificação. Por isso o serviço deve operar **exclusivamente em rede interna privada**, protegido por firewall e regras de bloqueio de borda que vedem a exposição pública direta de suas portas. O compose de produção publica `${API_HOST_PORT:-8015}:8000` no host, o que só é aceitável sob essa diretriz de isolamento.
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

2. Crie o arquivo de configuração:
   ```bash
   cp .env.example .env
   ```

3. Suba a infraestrutura completa (FastAPI, Worker RQ e Redis) com *bind mount* e *hot reload*:
   ```bash
   docker compose up -d --build
   ```

4. Acesse a documentação interativa Swagger (OpenAPI) gerada automaticamente pelo FastAPI:
   - **http://localhost:8001/docs**

### Via Docker — Produção (`docker-compose.prod.yml`)

O compose de produção difere do de desenvolvimento: imagem sem *bind mount* (código copiado no build), `restart: unless-stopped`, volume persistente para o Redis, limite de memória no *worker* e um serviço extra **`sweeper`**.

1. Clone, configure e suba apontando o arquivo de produção:
   ```bash
   git clone https://github.com/ime-usp-br/alocacao-solver.git
   cd alocacao-solver
   cp .env.example .env
   docker compose -f docker-compose.prod.yml up -d --build
   ```

2. A API fica exposta na porta definida por `API_HOST_PORT` (padrão `8015` em homologação). Acesse o Swagger em:
   - **http://<host>:${API_HOST_PORT}/docs**

3. **Tuning de memória (importante):** O CP-SAT pode consumir muita RAM na busca e ser morto pelo *OOM killer* do kernel (`Work-horse terminated unexpectedly`). Ajuste no `.env` os limites abaixo — `CP_SAT_MAX_MEMORY_MB` deve ser **menor** que `WORKER_MEM_LIMIT`:
   ```env
   CP_SAT_NUM_SEARCH_WORKERS=4   # workers paralelos (cada um clona o modelo)
   CP_SAT_MAX_MEMORY_MB=3500     # teto de RAM do CP-SAT (MB) → retorna FEASIBLE
   WORKER_MEM_LIMIT=4g           # limite de memória do container worker
   WORKER_MEMSWAP_LIMIT=4g
   ```

4. Os serviços iniciados são quatro: `redis`, `api`, `worker` e `sweeper`. Monitore com:
   ```bash
   docker compose -f docker-compose.prod.yml logs -f
   ```

> **Dica para Testes:** Para verificar o status `425 Too Early` (job ainda processando), envie um payload com muitos grupos/salas e `time_limit_seconds` alto (ex: 300), e imediatamente consulte `GET /api/v1/jobs/{job_id}/result`.

### Variáveis de Ambiente

Todas as variáveis lidas pelo código e pelos arquivos de composição:

| Variável | Lida por | Padrão no código | Padrão em `.env.example` |
|---|---|---|---|
| `REDIS_URL` | `app/api/dependencies.py`, `app/worker/tasks.py`, `app/worker/sweeper.py` | `redis://localhost:6379/0` | `redis://redis:6379` |
| `SWEEP_INTERVAL_SECONDS` | `app/worker/sweeper.py` | `30` | `30` (via compose) |
| `CP_SAT_NUM_SEARCH_WORKERS` | `app/solver/engine.py` | `4` | `4` |
| `CP_SAT_MAX_MEMORY_MB` | `app/solver/engine.py` | ausente (sem teto) | `3500` |
| `API_HOST_PORT` | `docker-compose.prod.yml` | — | `8015` |
| `WORKER_MEM_LIMIT` | `docker-compose.prod.yml` | — | `4g` |
| `WORKER_MEMSWAP_LIMIT` | `docker-compose.prod.yml` | — | `4g` |

O código assume `redis://localhost:6379/0` quando `REDIS_URL` está ausente,
enquanto o `.env.example` fornece `redis://redis:6379` (nome do serviço no
compose). Detalhes e valores de referência em `docs/INFRA_AND_WORKER.md`.

### Implantação e Reversão Manual

A implantação em produção é manual: no servidor, atualize o código versionado e
reconstrua os containers a partir do compose produtivo.

```bash
git checkout <tag-ou-commit>
cp .env.example .env            # na primeira implantação
docker compose -f docker-compose.prod.yml up -d --build
```

A reversão é manual, por controle de versão: retorne ao commit/tag anterior e
reconstrua os containers. O volume `redis_data` é preservado e não há migração
de banco (serviço stateless).

```bash
git checkout <commit-ou-tag-anterior>
docker compose -f docker-compose.prod.yml up -d --build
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