# Contrato de API (Laravel <-> Python Solver)

Este documento define os contratos HTTP e os schemas de dados para comunicação entre o monólito Laravel e o microserviço Python (FastAPI + RQ).

## 1. Submissão do Problema (Dispatch)

*   **Rota:** `POST /api/v1/solve`
*   **Ação:** Recebe o JSON do problema, valida os tipos via Pydantic, joga na fila de processamento do RQ e retorna um `job_id`.
*   **Request Payload (Exemplo):**
{
  "meta": {
    "version": "1.1.0",
    "school_term_id": 42,
    "webhook_url": "http://laravel-app/api/webhooks/allocation-result",
    "progress_webhook_url": "http://laravel-app/api/webhooks/allocation-progress",
    "generated_at": "2026-06-18T13:57:44-03:00",
    "builder_class": "App\\Services\\RoomAllocationPayloadBuilder"
  },
  "config": {
    "strict_capacity": false,
    "block_b_restriction_for_pos": true,
    "block_a_restriction_for_freshmen": true,
    "undergrad_in_block_a_penalty": 500.0,
    "pos_in_block_b_penalty": 500.0,
    "waste_penalty": 1.5,
    "claustrophobia_penalty": 0.0,
    "comfort_zone_min_percent": 10.0,
    "comfort_zone_max_percent": 25.0,
    "split_class_penalty": 0.0,
    "split_cohort_penalty": 0.0,
    "unassigned_penalty": 1000.0,
    "time_limit_seconds": 300
  },
  "timeslots":[
    { "id": 0, "label": "seg_0800_0940", "day": "seg", "start": "08:00", "end": "09:40" },
    { "id": 1, "label": "qua_1000_1140", "day": "qua", "start": "10:00", "end": "11:40" }
  ],
  "rooms":[
    { "id": 1, "name": "B09", "capacity": 40, "available_for_auto": true },
    { "id": 2, "name": "A242", "capacity": 36, "available_for_auto": true }
  ],
  "groups":[
    {
      "id": 101,
      "type": "single",
      "class_ids": [101],
      "coddis": "MAC0110",
      "tiptur": "Graduacao",
      "demand": 55,
      "is_freshmen": false,
      "timeslot_ids": [0, 1],
      "preassigned_room_id": null,
      "same_room_cohort": "cohort_45_sem_1",
      "nomdis": "Introdução à Computação",
      "codtur": "2022247",
      "historical_adjustment_applied": true,
      "historical_adjustment_metadata": null
    },
    {
      "id": 205,
      "type": "fusion",
      "class_ids": [205, 206],
      "coddis": "MAT2453",
      "tiptur": "Graduacao",
      "demand": 120,
      "is_freshmen": false,
      "timeslot_ids": [0],
      "preassigned_room_id": 2,
      "same_room_cohort": null,
      "nomdis": "Cálculo I",
      "codtur": "2022248",
      "historical_adjustment_applied": false,
      "historical_adjustment_metadata": null
    }
  ]
}

*   **Response (202 Accepted):**
{
  "job_id": "uuid-1234-5678",
  "status": "queued",
  "message": "Job aceito e enfileirado com sucesso."
}
*   **Campo `available_for_auto`:** opcional, com default `True` (`app/api/schemas.py:46`). Quando `False`, a sala não recebe alocação automática, mas ainda pode ser usada por pré-alocação manual (`preassigned_room_id`), conforme `docs/MATHEMATICAL_MODEL.md`.
*   **Versão corrente e compatibilidade:** o contrato de entrada vigente é a versão `1.1.0`. Os schemas aceitam payloads das versões `1.0.0` (legado, sem os campos opcionais abaixo) e `1.1.0`; `meta.version` é um texto livre e não sofre validação estrita de valor literal.
*   **Campos opcionais declarados no schema (todos com default compatível com payload `1.0.0`):**
    *   `meta.generated_at`: texto ISO-8601 opcional, default `None`.
    *   `meta.builder_class`: texto opcional, default `None`.
    *   `groups[].nomdis`: nome da disciplina, texto opcional, default `None`.
    *   `groups[].codtur`: código da turma, texto opcional, default `None`.
    *   `groups[].historical_adjustment_applied`: booleano opcional, default `False`.
    *   `groups[].historical_adjustment_metadata`: objeto JSON opcional, default `None`.
*   **Política explícita de campos extras:** `Meta`, `Config`, `Group` e `SolveRequest` declaram `model_config = ConfigDict(extra="ignore")`. Campos desconhecidos em qualquer nível são ignorados sem erro na validação.
*   **`priority_weight`:** não faz parte de `Config`, não é declarado no schema nem exigido do chamador; caso seja enviado como campo extra em `config`, é ignorado pela política `extra="ignore"`.

### 1.1 Validação síncrona, validação assíncrona e pré-condições do chamador

*   **Aceite síncrono (borda FastAPI/Pydantic):** a rota `POST /api/v1/solve` valida apenas a estrutura do JSON, os tipos básicos dos campos e as restrições numéricas elementares dos schemas (`app/api/schemas.py:SolveRequest`), como `ge=0` em capacidades, demandas e penalidades e `ge=1` em `time_limit_seconds`. O aceite não valida a semântica temporal nem a integridade referencial.
*   **Falhas assíncronas (trabalhador RQ):** o formato do campo `day` — abreviações `seg`, `ter`, `qua`, `qui`, `sex`, `sab` e `dom` (de segunda a domingo) — e o formato de `start`/`end` são interpretados somente no trabalhador, em `app/solver/utils.py:build_global_minutes` via `parse_day_to_index` e `parse_time_to_minutes`. Valores fora desse vocabulário, horários fora de `00:00`–`23:59`, `end <= start` e referências inválidas a horários ou salas falham de forma assíncrona durante o processamento, sendo reportados pelo payload de erro do Webhook (Seção 4), e não como `422` na submissão.
*   **Horário civil local sem fuso:** `start` e `end` são horários civis locais no formato `HH:MM`, interpretados em minutos contínuos como `(índice_do_dia * 1440) + (hora * 60 + minuto)`, sem qualquer conversão de fuso horário, UTC ou horário de verão. O deslocamento entre dias é dado exclusivamente pelo índice do dia da semana.
*   **Pré-condições sob responsabilidade do chamador:** o serviço não valida nem corrige na borda as garantias abaixo; o monólito Laravel deve assegurá-las antes do envio:
    *   **Identificadores únicos:** `timeslots[].id`, `rooms[].id` e `groups[].id` devem ser únicos dentro do payload.
    *   **Integridade referencial:** todo `timeslot_ids` de um grupo e todo `preassigned_room_id` não nulo devem apontar para identificadores existentes nas listas `timeslots` e `rooms` da mesma requisição.
    *   **Não sobreposição temporal na mesma turma:** os horários associados a um mesmo grupo não podem se sobrepor no tempo, pois o modelo pressupõe um único bloco por horário da turma.
*   **Submissão independente sem deduplicação:** cada chamada a `POST /api/v1/solve` gera um novo `job_id` (UUID v4) em `app/api/routes.py:solve` e enfileira um trabalho independente no RQ. Não há deduplicação por período letivo, conteúdo ou identificadores: reenvios idênticos produzem jobs distintos, cabendo ao chamador evitar duplicidades e conciliar resultados concorrentes.

### 1.2 Campos aceitos na entrada mas ignorados pelo motor

Os campos abaixo são aceitos pelos schemas de entrada e não são consumidos pelo motor matemático. Eles podem ser enviados para compatibilidade com o produtor, mas não alteram a alocação, a função objetivo ou as restrições. A conversão em `app/worker/processor.py:_to_internal_groups` e `_to_internal_timeslots` descarta explicitamente esses metadados.

| Campo | Local no payload | Tratamento pelo motor |
|---|---|---|
| `version` | `meta.version` | Ignorado; nenhuma seleção de versão de contrato é aplicada. |
| `school_term_id` | `meta.school_term_id` | Ignorado; não há particionamento ou guarda por período letivo. |
| `label` | `timeslots[].label` | Ignorado; identifica o horário apenas para leitura humana. |
| `type` | `groups[].type` | Ignorado; o agrupamento é determinado pelos demais campos do grupo. |
| `class_ids` | `groups[].class_ids` | Ignorado; lista informativa das turmas originais. |
| `coddis` | `groups[].coddis` | Ignorado; código de disciplina puramente informativo. |
| `generated_at` | `meta.generated_at` | Opcional; ignorado pelo motor. |
| `builder_class` | `meta.builder_class` | Opcional; ignorado pelo motor. |
| `nomdis` | `groups[].nomdis` | Opcional; ignorado pelo motor. |
| `codtur` | `groups[].codtur` | Opcional; ignorado pelo motor. |
| `historical_adjustment_applied` | `groups[].historical_adjustment_applied` | Opcional; ignorado pelo motor. |
| `historical_adjustment_metadata` | `groups[].historical_adjustment_metadata` | Opcional; ignorado pelo motor. |
| `priority_weight` | `config.priority_weight` (extra) | Desconhecido; ignorado por `extra="ignore"`, não declarado em `Config`. |

Campos desconhecidos adicionais não listados acima também são aceitos e ignorados pela política `extra="ignore"` dos schemas de entrada.

## 2. Abortar Execução (parada cooperativa em melhor esforço)

*   **Rota:** `POST /api/v1/jobs/{job_id}/stop`
*   **Ação:** `app/api/routes.py:stop_job` verifica a existência do trabalho com `Job.fetch` e grava a chave `stop_job:{job_id} = true` no Redis com TTL de 1 hora. O sinal é lido pelo callback do OR-Tools (`app/solver/callbacks.py:StopAwareCallback._check_stop`), que aciona `solver.StopSearch()` e faz o worker persistir a melhor solução parcial encontrada até aquele momento.
*   **Regime de melhor esforço:** o sinal de parada é verificado apenas quando o solucionador encontra uma nova solução intermediária. Se nenhuma nova solução for encontrada após o pedido (por exemplo, busca sem incumbentes novas), a execução pode prosseguir até o tempo-limite ou até a próxima solução; a parada não é imediata nem garantida no instante do `POST`.
*   **Sem remoção da fila:** a rota não remove o trabalho da fila RQ, não cancela trabalhos ainda aguardando atendimento e não verifica se o trabalho já foi concluído. O sinal apenas influencia o callback do motor. Se o trabalho já terminou ou expirou no RQ, a rota responde `404`.
*   **Response (200 OK):**
```json
{
  "job_id": "uuid-1234-5678",
  "message": "Sinal de parada enviado. O worker enviará a solução parcial via webhook em instantes."
}
```
*   **Response (404 Not Found):**
    *   Retornado quando `Job.fetch` levanta `NoSuchJobError`, ou seja, o `job_id` não existe no RQ ou já expirou.
*   **Resultado da interrupção:** quando o callback efetivamente interrompe a busca após o pedido, o worker envia e persiste `status: "stopped"` no objeto `SolveResponse` (Seção 4). O consumidor deve tratar esse estado como solução parcial, não como falha.

## 3. Rota de Resgate (Fallback polimórfico)

*   **Rota:** `GET /api/v1/jobs/{job_id}/result`
*   **Ação:** criada como redundância caso o Webhook falhe por problema de rede. O Laravel consulta essa rota e `app/api/routes.py:get_result` busca a chave `result:{job_id}` no Redis.
*   **Retorno polimórfico:** quando a chave existe, a rota responde `200 OK` com o JSON persistido, que pode ser um `SolveResponse` (estados `optimal`, `feasible`, `stopped` ou `infeasible`) ou um `SolveErrorResponse` (estado `error`). O código de sucesso é `200` nos dois casos; o consumidor deve discriminar o tipo pelo campo `status`, e não pelo código HTTP.
*   **Preservação por 24 horas:** todo resultado, de sucesso ou de erro, é gravado por `app/worker/processor.py:_save_result_to_redis` com `SETEX` e TTL de `86400` segundos (24 horas). Após esse prazo, a chave `result:{job_id}` expira e a rota deixa de recuperar o objeto.
*   **Status Codes:**
    *   `200 OK` — retorna o payload final de resultado (`SolveResponse`) ou o payload de erro (`SolveErrorResponse`), conforme o campo `status`.
    *   `425 Too Early` — o trabalho ainda está processando; o cabeçalho `Retry-After: 10` indica o intervalo sugerido de nova consulta.
    *   `404 Not Found` — o trabalho não existe no RQ ou o resultado expirou após 24 horas.

## 4. O Webhook de Resultado (Python -> Laravel)

*   **Ação:** disparado pelo Worker RQ para a `webhook_url` ao terminar o job (seja por atingir o ótimo, por tempo-limite, falha ou parada cooperativa).
*   **Payload de Sucesso (`SolveResponse`):**
```json
{
  "job_id": "uuid-1234-5678",
  "status": "optimal", 
  "solve_time_seconds": 124.5,
  "solutions_found": 14,
  "objective_value": 450.5,
  "allocations":[
    { "group_id": 101, "room_id": 1 },
    { "group_id": 205, "room_id": 2 }
  ],
  "unassigned_groups": [],
  "suggestions":[
    {
      "group_id": 310,
      "timeslot_id": 4,
      "suggested_room_id": 2
    }
  ]
}
```

*   **Estados de `SolveResponse`:** o schema `app/api/schemas.py:SolveResponse` admite quatro valores em `status`:

| `status` | Significado | Observação para o consumidor |
|---|---|---|
| `optimal` | Solução ótima encontrada dentro do tempo-limite. | Resultado completo para as listas `allocations`, `unassigned_groups` e `suggestions`. |
| `feasible` | Solução viável encontrada, mas o tempo-limite foi atingido antes de provar a otimalidade. | Mesma semântica de listas do estado `optimal`. |
| `stopped` | Busca interrompida por pedido de parada cooperativa. | Solução parcial; pode conter grupos não alocados. |
| `infeasible` | O modelo é matematicamente impossível. | `allocations`, `unassigned_groups` e `suggestions` vêm vazias. |

*   **Semântica de `allocations`, `unassigned_groups` e `suggestions`:** a extração em `app/solver/engine.py:run_solver` e a conversão em `app/worker/processor.py:_build_solve_response` produzem três listas com significados distintos:
    *   **`allocations` (turma em sala única):** contém apenas as turmas que tiveram **todos** os seus horários atendidos e em **uma única sala**. Cada item é um par `(group_id, room_id)` e representa uma alocação definitiva.
    *   **`unassigned_groups` (sem sala ou divisão completa):** contém os identificadores das turmas que ficaram **totalmente sem sala**, das turmas com **atendimento parcial** (algum horário sem sala) e das turmas **integralmente atendidas em salas distintas** (divisão completa). Uma turma presente nessa lista não deve ser reservada automaticamente pelo cliente.
    *   **`suggestions` (divisão completa para validação humana):** emitidas exclusivamente para as turmas com divisão completa, uma entrada por `(group_id, timeslot_id, suggested_room_id)`. Essas sugestões indicam como a turma poderia ser distribuída entre salas, mas **exigem validação humana no cliente antes da reserva**. A presença de uma sugestão não constitui alocação definitiva, e turmas com atendimento apenas parcial não recebem sugestões.
*   **Independência da entrega:** o resultado é persistido no Redis antes do envio do Webhook. Falhas de rede ou HTTP na notificação não invalidam o resultado; o Laravel pode recuperá-lo pela rota de resgate (Seção 3) durante 24 horas.

### 4.1 Webhook de Progresso (Python -> Laravel)

*   **Ação:** o callback `app/solver/callbacks.py:StopAwareCallback` grava o progresso em `progress:job_{job_id}` (TTL de 1 hora) e, quando `progress_webhook_url` está definido, dispara uma notificação HTTP para essa URL.
*   **Payload:**
```json
{
  "job_id": "uuid-1234-5678",
  "progress": 42.5,
  "message": "Otimizando distribuição (... Soluções encontradas: 3)..."
}
```
*   **Faixa de progresso:** cada notificação é calculada como `15 + (tempo_decorrido / time_limit_seconds) * 70`, limitada ao intervalo de **15% a 85%**. O valor é arredondado para duas casas decimais.
*   **Tentativa única:** cada notificação é enviada em uma única tentativa (`httpx.post` com timeout de 3 segundos), sem retentativas. O envio ocorre em thread daemon e falhas de rede são ignoradas, sem afetar a otimização.
*   **Frequência:** a primeira solução sempre reporta; depois disso, o callback aplica limiar mínimo de 1 segundo e também reporta a cada 10 soluções encontradas.
*   **Marco de 100%:** ao final da otimização, `app/worker/tasks.py:process_job` grava `progress:job_{job_id}` com `progress: 100.0` diretamente na memória compartilhada (Redis, TTL de 1 hora). Esse marco **não** é enviado como um novo Webhook de progresso.

### 4.2 Webhook de Erro e contrato `SolveErrorResponse`

*   **Payload de Erro (`SolveErrorResponse`):**
```json
{
  "job_id": "uuid-1234-5678",
  "status": "error",
  "message": "Mensagem da exceção capturada no Python",
  "trace": "Stack trace..."
}
```
*   **Contrato:** `app/api/schemas.py:SolveErrorResponse` é composto por `job_id` (identificador do trabalho), `status` fixo em `"error"`, `message` (mensagem textual) e `trace` (pilha de execução). O mesmo objeto é persistido em `result:{job_id}` e devolvido pela rota de resgate com HTTP `200`, sendo distinguido do `SolveResponse` pelo campo `status`.
*   **Três emissores reais de erro assíncrono:**
    1.  **Captura geral no trabalhador:** `app/worker/tasks.py:process_job` envolve todo o processamento em `try/except`; qualquer exceção Python é convertida em `SolveErrorResponse` com `traceback.format_exc()`, persistida no Redis e enviada ao `webhook_url`.
    2.  **Rotina de falha da fila:** `app/worker/tasks.py:on_job_failure`, registrada como `on_failure` no enfileiramento de `app/api/routes.py:solve`, cobre exceções não capturadas que escapam do entrypoint. É idempotente: se já existe `result:{job_id}`, não sobrescreve o resultado. Usa a representação textual da exceção (`exc_string`) em `message` e `trace`.
    3.  **Varredor de trabalhos órfãos:** `app/worker/sweeper.py:_handle_orphan` cobre mortes abruptas do work-horse (SIGKILL/OOM), nas quais nenhum código Python do trabalho chega a executar. O sweeper detecta a ausência do sinal de vida, persiste o `SolveErrorResponse` e notifica o `webhook_url` quando disponível.
*   **Sinal de vida e varredura de órfãos:** durante o processamento, `process_job` mantém `job_alive:{job_id}` renovada a cada 15 segundos com TTL de 30 segundos e registra `job_meta:{job_id}` com TTL de 86400 segundos (24 horas) contendo as URLs de Webhook. Se o processo morrer abruptamente, a thread de heartbeat morre junto, `job_alive` expira e o sweeper (`_sweep_once`, ciclo a cada 30 segundos por padrão) identifica o job sem resultado, emite o erro e remove a chave `job_meta`.
*   **Tempo esgotado sem solução (`UNKNOWN`):** o CP-SAT retorna `UNKNOWN` quando o tempo-limite expira antes de existir qualquer solução viável. `app/solver/engine.py:run_solver` mapeia apenas `OPTIMAL`, `FEASIBLE` e `INFEASIBLE`; qualquer outro estado, incluindo `UNKNOWN`, é convertido em `SolverException`. A captura geral de `process_job` transforma essa exceção em `SolveErrorResponse` com `status: "error"`. Quando já existe solução viável ao esgotar o tempo, o resultado é `feasible`, não erro.
*   **Recomendação ao consumidor:** o campo `trace` contém detalhes técnicos internos. Recomenda-se **não exibir** a pilha técnica diretamente ao operador final; o Laravel deve registrá-la para diagnóstico e apresentar uma mensagem amigável na interface.

## 5. Saúde do Serviço (Health Check)

*   **Rota:** `GET /health` (`app/api/routes.py:health_check`)
*   **Response (200 OK):**
```json
{
  "status": "ok"
}
```
*   **Contrato:** a rota é estática e retorna sempre `{"status": "ok"}`. Ela **não testa** a conexão com o Redis nem o estado da fila; um Redis indisponível não altera a resposta. Detalhes operacionais em `docs/INFRA_AND_WORKER.md`, Seção 8.