# Modelo Matemático (UCTP com OR-Tools CP-SAT)

Este documento descreve, fielmente ao código real, o modelo de otimização
executado por `app/solver/engine.py:run_solver`. O motor resolve o Problema de
Alocação de Salas (UCTP) em **passo único** sobre a variável tridimensional
`Y[grupo, horário, sala]`. Não existe segundo passe, modelo relaxado posterior
nem matriz de conflitos $O(N^2)$: uma mesma turma pode ocupar salas distintas em
horários diferentes (*split class*) dentro de uma única otimização.

- **Motor unificado:** `app/solver/engine.py:run_solver` (variável `Y[g, t, r]`).
- **Pré-processamento temporal:** `app/solver/utils.py:build_global_minutes` e
  `app/solver/utils.py:parse_day_to_index`.
- **Calibração offline:** `scripts/optuna_calibrate.py:run_calibration` (fora da
  imagem de produção; ver adiante).
- **Módulo residual inativo:** `app/solver/core.py` contém apenas
  `def solve() -> None: pass`, não é importado por nenhum outro módulo do
  projeto e não participa do fluxo de produção.

O CP-SAT não aceita coeficientes fracionários na função objetivo. Por isso o
motor multiplica os pesos monetários por `SCALE = 1000` (`engine.py:23`),
trabalha internamente em inteiros e desescala o valor final por `SCALE` antes de
devolvê-lo em `SolverResult.objective_value` (`engine.py:455-457`). As equações
abaixo já indicam, termo a termo, onde a escala é aplicada.

## Conjuntos (Sets)

*   `G`: Grupos (turmas unitárias ou fusões/dobradinhas).
*   `R`: Salas (`rooms` do payload).
*   `T(g)`: Horários (`timeslot_ids`) associados ao grupo `g`.
*   `members(c)`: grupos cujo `same_room_cohort` é igual a `c`.

## Variáveis de Decisão

*   `Y[g, t, r] ∈ {0, 1}`: 1 se o grupo `g` utiliza a sala `r` no horário `t`.
*   `V[g, t] ∈ {0, 1}`: 1 se o horário `t` do grupo `g` ficou sem sala.
*   `Z[c, r] ∈ {0, 1}`: 1 se **algum** grupo da coorte `c` usa a sala `r`.
*   `Z_class[g, r] ∈ {0, 1}`: 1 se o grupo `g` usa a sala `r` em algum horário.
*   `extra_rooms[c]`, `extra_class[g] ∈ [0, |R|]`: salas adicionais usadas pela
    coorte/classe além da primeira.

## Convenção Temporal e de Blocos

A conversão de horários (`app/solver/utils.py`) é puramente civil local, sem
fuso horário:

*   Os dias são indexados por `parse_day_to_index` na ordem `seg` a `dom`:
    `seg`=0, `ter`=1, `qua`=2, `qui`=3, `sex`=4, `sab`=5, `dom`=6. Apenas essas
    abreviações, após `strip().lower()`, são aceitas; qualquer outro valor
    levanta `ValueError`.
*   Cada horário `HH:MM` é convertido em minutos desde a meia-noite e a linha do
    tempo é contínua: `start_global = (day_index × 1440) + (hora × 60 + minuto)`
    e analogamente para `end_global`. Um intervalo com `end_global ≤
    start_global` é rejeitado.

A inferência dos blocos A e B é **textual**, baseada no prefixo do nome da sala
(`engine.py:233` e `engine.py:246`, sempre após `r.name.strip().upper()`):

*   **Bloco B:** sala cujo nome normalizado começa com a letra `B` (ex.: `B09`).
*   **Bloco A:** sala cujo nome normalizado começa com a letra `A` (ex.: `A09`).

O tipo de turma (`tiptur`) é normalizado por `_sanitize_tiptur`
(`engine.py:26-33`): normalização Unicode NFKD, remoção de acentos via
codificação ASCII com descarte e conversão para minúsculas. A comparação é
**exata** contra os literais `"graduacao"` e `"pos graduacao"`; a normalização
remove acentos, mas **não** remove espaços ou hífens, portanto o texto precisa
ser compatível com esses literais após a normalização.

## Restrições Rígidas (Hard Constraints)

A numeração abaixo é contínua e cobre integralmente todas as restrições rígidas
implementadas em `run_solver`.

1.  **Atribuição única por (grupo, horário):** para cada `g ∈ G` e cada
    `t ∈ T(g)`:
    `Σ_{r ∈ R} Y[g, t, r] + V[g, t] == 1`.
    Todo horário é alocado em exatamente uma sala **ou** marcado explicitamente
    como sem sala (`V[g, t] = 1`).

2.  **Pré-alocação manual (trava soberana):** se `g.preassigned_room_id` não for
    `None`, então `Y[g, t, preassigned_room_id] == 1` para todo `t ∈ T(g)`.
    A pré-alocação é forçada no modelo e sobrepõe as restrições automáticas
    condicionais (`engine.py:173-176`).

3.  **Salas bloqueadas para distribuição automática:** somente para grupos sem
    pré-alocação (`g.preassigned_room_id is None`), se
    `r.available_for_auto == False`, então `Y[g, t, r] == 0` para todo `t`
    (`engine.py:181-186`). Grupos com trava manual não sofrem esse bloqueio.

4.  **Conflito de horário por sala (timeline 1D + `AddNoOverlap`):** para cada
    `(g, t, r)` é criado um `NewOptionalIntervalVar` com início/fim globais em
    minutos e presença vinculada a `Y[g, t, r]`; para cada sala aplica-se
    `model.AddNoOverlap(...)` sobre seus intervalos (`engine.py:191-210`). Isso
    substitui as matrizes de conflito $O(N^2)$.

5.  **Capacidade da sala:** quando `config.strict_capacity == True`, para toda
    sala `r` que **não** é a pré-alocada de `g`, se `r.capacity < g.demand`
    então `Y[g, t, r] == 0` para todo `t` (`engine.py:215-222`). A sala
    pré-alocada é isenta dessa restrição. Quando `strict_capacity == False`, não
    há restrição rígida de capacidade: a alocação pode ocorrer e as
    consequências passam a ser penalidades flexíveis (ver `INV-001`).

6.  **Regra do Bloco B (pós-graduação):** quando
    `config.block_b_restriction_for_pos == True`, para `g` cujo `tiptur`
    normalizado é exatamente `"pos graduacao"`, se a sala `r` começa com `B` e
    não é a pré-alocada de `g`, então `Y[g, t, r] == 0` para todo `t`
    (`engine.py:227-235`).

7.  **Proteção de calouros no Bloco A:** quando
    `config.block_a_restriction_for_freshmen == True`, para `g.is_freshmen ==
    True`, se a sala `r` começa com `A` e não é a pré-alocada de `g`, então
    `Y[g, t, r] == 0` para todo `t` (`engine.py:240-248`).

### Cláusula pétrea — soberania da pré-alocação e responsabilidade do chamador (`INV-001`)

A pré-alocação manual é **soberana**: a restrição rígida 2 força a turma na sala
indicada e as restrições condicionais 5, 6 e 7 isentam explicitamente a sala
pré-alocada. Restrições de bloco, de disponibilidade automática e de capacidade
estrita não deslocam uma turma manualmente travada.

Quando a capacidade estrita está desativada, o relaxamento **não** é decidido
pelo motor: cabe exclusivamente ao sistema chamador configurar os pesos de
penalidade enviados na requisição (campos de `Config` em `app/api/schemas.py`,
repassados a `SolverConfig`). As penalidades flexíveis (restrições 11 e 12)
continuam incidindo inclusive sobre a sala pré-alocada, mas seu impacto é
definido pelos pesos do chamador.

## Restrições Flexíveis e Função Objetivo

A numeração continua a das restrições rígidas. Todos os coeficientes monetários
são convertidos para inteiros por `int(valor × SCALE)` (ou, quando indicado,
por `ceil`), conforme o código real.

8.  **Horários sem sala (unassigned).** Seja
    `max_ts = max_{g ∈ G} |T(g)|` (com `default=1` quando não há grupos) e
    `U = int(config.unassigned_penalty × SCALE)`. A penalidade inteira por
    horário sem sala é:

    `slot_unassigned_penalty_int = ceil(U / max_ts) = (U + max_ts − 1) // max_ts`

    e o custo é:

    `C_u = Σ_{g,t} V[g, t] × slot_unassigned_penalty_int × (1000 se g.same_room_cohort ≠ None, senão 1)`

    O multiplicador `1000` é literal no código (`engine.py:330`) e incide apenas
    sobre `V`; ele **não** é o `SCALE` geral do modelo. Duas ressalvas são
    obrigatórias:

    *   **Não há piso por grupo garantido.** O piso de uma penalidade inteira de
        grupo só é atingido quando `|T(g)| == max_ts`. Se um grupo tiver menos
        horários que `max_ts`, deixar todos os seus horários sem sala custa
        `|T(g)| × slot_unassigned_penalty_int`, que pode ser **menor** que
        `config.unassigned_penalty`. Não se promete, portanto, que todo grupo
        sem sala pague ao menos `unassigned_penalty`.
    *   **Não há prioridade absoluta de coorte sobre quebra.** O fator `1000`
        amplia o custo de horários sem sala de turmas em coorte, mas a quebra de
        coorte (restrição 10) tem custo linear pelo peso
        `split_cohort_penalty`. A hierarquia efetiva depende dos pesos enviados
        pelo chamador, e não de uma precedência lexicográfica embutida no motor.

9.  **Divisão de turma (split class).** Para cada `g` e cada `r`,
    `Z_class[g, r]` satisfaz
    `Z_class[g, r] ≥ Y[g, t, r]` para todo `t ∈ T(g)` e
    `Z_class[g, r] ≤ Σ_{t ∈ T(g)} Y[g, t, r]`. Com
    `num_rooms_class[g] = Σ_r Z_class[g, r]`, define-se
    `extra_class[g] ≥ num_rooms_class[g] − 1` e `extra_class[g] ≥ 0`, com
    domínio `[0, |R|]`. O custo é

    `C_split_class = Σ_g extra_class[g] × int(config.split_class_penalty × SCALE)`.

10. **Divisão de coorte (split cohort).** Consideram-se apenas coortes com pelo
    menos dois membros (`len(members) ≥ 2`). Para cada sala `r`,
    `Z[c, r] ≥ Y[g, t, r]` para todo `g ∈ members(c)` e `t ∈ T(g)`, e
    `Z[c, r] ≤ Σ_{g ∈ members(c), t ∈ T(g)} Y[g, t, r]`. Com
    `num_rooms_used[c] = Σ_r Z[c, r]`, define-se
    `extra_rooms[c] ≥ num_rooms_used[c] − 1` e `extra_rooms[c] ≥ 0`, com domínio
    `[0, |R|]`. O custo é

    `C_split_cohort = Σ_c extra_rooms[c] × int(config.split_cohort_penalty × SCALE)`.

11. **Ocupação piecewise das salas (conforto/desperdício).** Para cada par
    `(g, r)` com `r.capacity > 0` e cada `t ∈ T(g)`, com
    `slots_for_room = Σ_t Y[g, t, r]`, `free_seats = r.capacity − g.demand`,
    `free_seats_min = int(r.capacity × comfort_zone_min_percent / 100)` e
    `free_seats_max = int(r.capacity × comfort_zone_max_percent / 100)`:

    *   Se `free_seats < free_seats_min` (claustrofobia):
        `excess = max(0, g.demand − (r.capacity − free_seats_min))` e
        `custo = slots_for_room × excess × int(claustrophobia_penalty × SCALE)`.
    *   Senão, se `free_seats > free_seats_max` (desperdício):
        `excess = max(0, (r.capacity − free_seats_max) − g.demand)` e
        `custo = slots_for_room × excess × int(waste_penalty × SCALE)`.
    *   Caso contrário (zona de conforto): `custo = 0`.

    `C_piecewise = Σ_{g,r,t} Y[g, t, r] × piecewise(g, r)`.

12. **Penalidades direcionais.** Para cada `(g, t, r)`:

    *   `tiptur` normalizado igual a `"graduacao"` e sala começando com `A`:
        `Y[g, t, r] × int(config.undergrad_in_block_a_penalty × SCALE)`.
    *   `tiptur` normalizado igual a `"pos graduacao"` e sala começando com `B`:
        `Y[g, t, r] × int(config.pos_in_block_b_penalty × SCALE)`.

    `C_directional = Σ_{g,t,r} Y[g, t, r] × directional_penalty(g, r)`.

### Função Objetivo

O motor minimiza a soma inteira dos cinco termos flexíveis:

`C_total = C_u + C_split_class + C_split_cohort + C_piecewise + C_directional`

O valor reportado em `SolverResult.objective_value` é `C_total / SCALE`. Não há
ordem lexicográfica rígida entre os termos: a hierarquia prática resulta dos
pesos configurados pelo chamador (`Config`), em coerência com `INV-001`.

## Mapeamento do Resultado para o JSON de Resposta

Após a otimização, as variáveis `Y[g, t, r]` são lidas e convertidas para o
contrato da API (`app/worker/processor.py:_build_solve_response`):

*   **Turma 100% alocada em uma única sala** (todos os horários alocados e mesma
    sala para todos): entra em `allocations` como `{group_id, room_id}`.
*   **Turma dividida entre salas, mas com todos os horários alocados** (split
    class completo): o `group_id` entra em `unassigned_groups` e cada par
    `(timeslot_id, room_id)` alocado vira uma entrada em `suggestions`. O solver
    só emite essas sugestões quando consegue resolver todos os horários do
    grupo, pois uma sugestão parcial não ajuda o Laravel a decidir se vale a
    pena aceitar a quebra.
*   **Turma parcialmente sem sala** ou **totalmente sem sala**: o `group_id`
    entra em `unassigned_groups` e não gera `suggestions`.

O motor não exporta atribuições parciais por horário: horários sem sala não
viram `suggestions` nem `allocations`, e `suggestions` só existem para turmas
com todos os horários atendidos em salas distintas (validação humana no
Laravel).

O status do resultado mapeia `OPTIMAL` → `optimal`, `FEASIBLE` → `feasible` e
`INFEASIBLE` → `infeasible`; qualquer outro estado levanta `SolverException`.

## Envelope Nominal de Referência

O envelope observado nos semestres históricos e usado como referência de
capacidade é:

*   **180 grupos** e **37 salas** na requisição nominal;
*   cerca de **100 horários** no total (os grupos referenciam subconjuntos de
    `T(g)`);
*   **300 segundos** de limite de tempo (`time_limit_seconds`);
*   cerca de **12,6 mil variáveis booleanas `Y`**, aproximadamente
    `Σ_g |T(g)| × |R|` (a título de ordem de grandeza: `180 × ~1,9 × 37 ≈ 12,6
    mil`), além das variáveis auxiliares `V`, `Z` e `Z_class`.

Em produção, o container do trabalhador opera com teto de **4 GB** de memória,
enquanto o CP-SAT recebe teto de **3500 MB** (`CP_SAT_MAX_MEMORY_MB`) e **4
fluxos paralelos de busca** (`CP_SAT_NUM_SEARCH_WORKERS`, padrão `4`). Ao atingir
o tempo máximo ou o teto de memória, o solver encerra a busca e devolve a melhor
solução viável encontrada (`FEASIBLE`), sem crescer até o `OOM kill`.

## Calibração Offline (`scripts/optuna_calibrate.py`)

`scripts/optuna_calibrate.py:run_calibration` é um utilitário **offline** de
calibração de pesos. Ele carrega payloads JSON reais de semestres anteriores de
`tmp/optuna_payloads/*.json` (`load_payloads`), converte-os com os mesmos helpers
do trabalhador (`_to_internal_config`, `_to_internal_timeslots`,
`_to_internal_rooms`, `_to_internal_groups`) e chama `run_solver` diretamente,
sem Redis, sem fila RQ e sem webhook. O diretório `/tmp` é ignorado pelo
controle de versão (`.gitignore`), de modo que os payloads não são versionados.

O Optuna busca pesos no espaço hierárquico
`unassigned > split_class > split_cohort > claustrofobia > waste` e avalia cada
trial por um `meta-score` com pesos fixos astronômicos
(`META_UNASSIGNED_WEIGHT`, `META_SPLIT_CLASS_WEIGHT`, `META_SPLIT_COHORT_WEIGHT`,
`META_CLAUSTROPHOBIA_WEIGHT`, `META_WASTE_WEIGHT`), somando um desempate por
tempo médio de resolução. O resultado é gravado em
`tmp/optuna_best_weights.json`. A dependência `optuna` integra o grupo principal
do `pyproject.toml` para viabilizar esse uso offline, mas o script não integra a
imagem de produção.

Uso típico:

```bash
poetry run python scripts/optuna_calibrate.py \
    --payload-dir tmp/optuna_payloads \
    --n-trials 30 \
    --time-limit 30
```

## Módulo Residual Inativo (`app/solver/core.py`)

`app/solver/core.py` é um módulo residual inativo: contém apenas
`def solve() -> None: pass` e não é importado por rotas, trabalhador, motor,
testes ou scripts. Ele não participa do fluxo de produção e não deve ser
confundido com `app/solver/engine.py:run_solver`, que é o motor efetivamente
executado.
