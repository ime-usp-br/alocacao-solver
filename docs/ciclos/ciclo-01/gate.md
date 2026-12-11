# PARECER DO GATE DE PLANEJAMENTO — CICLO 01

- **Ciclo:** 01
- **Data:** 2026-12-11 06:47:27
- **Plano auditado:** `docs/auditoria/consolidado/plano-implementacao-ciclo-01.md`
- **Exigências:** `docs/auditoria/consolidado/exigencias-plano-ciclo-01.md`
- **Volta:** 2

## 1. Lista Fechada de Julgamento

- PLN-001: CUMPRIDO
- PLN-002: CUMPRIDO
- PLN-003: CUMPRIDO
- PLN-004: CUMPRIDO
- PLN-005: CUMPRIDO
- PLN-006: CUMPRIDO
- PLN-007: CUMPRIDO

## 2. Justificativa por Item

### PLN-001

- **Critério de Baixa:** As seis etapas do plano contêm, cada uma, ao menos um comando de verificação de conteúdo com termo, arquivo e resultado esperado por item de exigência textual, e a definição operacional de "3 rodadas estáveis" consta do plano com comando, repetição e contagem esperada.
- **Evidência no plano revisado:** Seção 1.1 ("Definição operacional das verificações") fixa "3 rodadas estáveis" como três execuções consecutivas de `poetry run pytest` com exit code 0 e `99 passed`, mais `poetry run ruff check .` com exit code 0, e ancora o baseline em Seção 1 (`rg -c "def test_" tests/*.py` = 99, conferido nesta validação). Todas as seis etapas (`ETP-001` a `ETP-006`) trazem sub-bloco "Verificações determinísticas de conteúdo" com comando, termo, arquivo-alvo e resultado esperado (`≥ 1` para presença; zero linhas e exit code 1 para ausência), incluindo buscas de ausência de fato histórico defasado (`two-pass|dois passes`, `app/core`) restritas aos cinco arquivos versionados, e repetem a verificação de regressão das 3 rodadas.
- **Resultado:** `CUMPRIDO`

### PLN-002

- **Critério de Baixa:** Existe no plano uma tabela cobrindo `CTN-001` a `CTN-008` sem nenhum CTN desprovido de etapa, procedimento e comando/evidência de verificação associados.
- **Evidência no plano revisado:** Seção 2.1 ("Rastreabilidade dos Casos de Teste") apresenta a tabela `CTN → ETP(s) → comando/procedimento → evidência esperada` com as oito linhas preenchidas: `CTN-001` (`ETP-002`/`ETP-003`), `CTN-002` (`ETP-001`/`ETP-004`), `CTN-003` (`ETP-004`), `CTN-004` (`ETP-003`/`ETP-005`), `CTN-005` (`ETP-003`/`ETP-005`), `CTN-006` (`ETP-002`/`ETP-004`), `CTN-007` (`ETP-001`/`ETP-005`/`ETP-006`) e `CTN-008` (`ETP-001`/`ETP-005`/`ETP-006`). Nenhum CTN ficou sem comando determinístico e evidência esperada.
- **Resultado:** `CUMPRIDO`

### PLN-003

- **Critério de Baixa:** Algum `ETP-xxx` vinculado a `DOS-004` exige no critério de aceite a documentação do armazenamento local dos arquivos históricos de calibração e da ausência de política de retenção/expurgo sobre eles.
- **Evidência no plano revisado:** `ETP-005` declara `DOS-004` entre os itens atendidos (também na Matriz de Cobertura, Seção 2) e traz a cláusula "Armazenamento local de calibração (`DOS-004`, PLN-003)" exigindo o registro de `tmp/optuna_payloads/*.json` lidos/persistidos por `scripts/optuna_calibrate.py:load_payloads`, fora do controle de versão e sem política de expiração ou expurgo, com ratificação como `PND-013`/`PND-004`. Os comandos `rg -c "tmp/optuna_payloads"`, `rg -ci "sem política de retenção|..."` e `rg -c "PND-013"` tornam a exigência binária. A âncora factual foi conferida: `scripts/optuna_calibrate.py:380` usa `tmp/optuna_payloads` e `.gitignore:24` contém `/tmp`.
- **Resultado:** `CUMPRIDO`

### PLN-004

- **Critério de Baixa:** O campo "Critério de Aceite" de ao menos um `ETP-xxx` que declara `RGN-010`/`CTN-007` exige a declaração documental do idioma português fixo das mensagens.
- **Evidência no plano revisado:** `ETP-001` declara `RGN-010` e `CTN-007` como atendidos e seu critério de aceite exige "registrar que as mensagens do serviço são emitidas exclusivamente em língua portuguesa (`RGN-010`, `CTN-007`, `DOS-024`"), com o comando `rg -ci "exclusivamente em (língua )?portugu" README.md AGENTS.md` → `≥ 1`. A linha `CTN-007` da Seção 2.1 reforça a checagem.
- **Resultado:** `CUMPRIDO`

### PLN-005

- **Critério de Baixa:** O critério de aceite do `ETP-005` contém cláusula exigindo a declaração de disparo direto sem allowlist no código e a exigência de controle de egress pela rede.
- **Evidência no plano revisado:** `ETP-005` traz a cláusula "Egress sem allowlist (PLN-005)": disparo direto de webhooks pelo trabalhador e pelo varredor para os endereços do payload, sem lista interna de restrição de destinos no código (vetor SSRF), e restrição de saída como requisito de infraestrutura de rede, citando `DTC-005`, `CTN-007`, `RRS-001` e os módulos `app/worker/processor.py:_send_webhook`, `app/worker/sweeper.py`, `app/solver/callbacks.py`. Comandos de prova: `rg -ci "sem lista interna de restrição|sem allowlist|sem filtro interno"` e `rg -ci "firewall|controle de saída|restringir a saída"`. A cláusula é documental e não reintroduz a opção rejeitada de codificar allowlist no ciclo.
- **Resultado:** `CUMPRIDO`

### PLN-006

- **Critério de Baixa:** O critério de aceite do `ETP-005` contém cláusula exigindo a documentação da ausência de trava atômica de exclusividade na escrita do resultado terminal e da janela de corrida entre os três escritores.
- **Evidência no plano revisado:** `ETP-005` traz a cláusula "Escrita terminal sem trava atômica (PLN-006)": os três escritores de `result:{job_id}` (`app/worker/tasks.py` no sucesso e na exceção, `app/worker/sweeper.py` no órfão), a verificação de existência prévia não atômica e o risco residual formalmente aceito de sobrescrita de sucesso por erro (`DTC-008`, `RRS-002`). Comandos de prova: `rg -ci "sem trava atômica|trava atômica"` e `rg -ci "três escritores"`. Não reintroduz travas no código (vedação `DOS-012`).
- **Resultado:** `CUMPRIDO`

### PLN-007

- **Critério de Baixa:** Os critérios de `ETP-001` e `ETP-006` listam nominalmente todos os fatos acima, permitindo ao Validador do Gate confirmar cada um sem interpretação.
- **Evidência no plano revisado:** `ETP-006` nomeia nominalmente, no sub-bloco "Fatos obrigatórios de infraestrutura e cobertura (PLN-007)", (a) `DTC-002` com as três lacunas (varredor de órfãos, sinal de vida `job_alive`, falha não capturada da fila `on_job_failure`); (b) `DTC-007` com 4 GB no container, 3500 MB no solucionador e 4 fluxos paralelos; (c) `DTC-010` com volume persistente do Redis sem teto de memória (`maxmemory` ausente); (d) `DTC-013` com execução sem usuário restrito (root) e Redis sem senha; (e) `DOS-018` com publicação de porta `${API_HOST_PORT:-8015}:8000` sem TLS nativo condicionada a `INV-004` — cada um com comando `rg` próprio. (f) `ETP-001` lista os quatro pacotes reais `app/api`, `app/solver`, `app/worker` e `scripts` no critério de aceite (não só no título), com comando `for p in app/api app/solver app/worker scripts; do rg -q "$p" README.md; done`, e declara `DTC-011`.
- **Resultado:** `CUMPRIDO`

## 3. Observações

- Nenhuma violação flagrante da `docs/NORMATIVA.md` foi introduzida pela revisão: todas as etapas permanecem estritamente documentais sobre os cinco arquivos Markdown versionados, com "Fora de Escopo Explícito" vedando alterações de código, contratos, testes, manifestos e arquivos de containers (`INV-002`), e nenhuma opção rejeitada nas Vedações da Ata (allowlist no código, travas atômicas no código, expurgo sob demanda, validação síncrona na borda, proxy/autenticação, endurecimento de containers) foi reintroduzida como exigência de implementação.
- Cobertura normativa declarada foi conferida: todas as normas vigentes listadas na Seção 1 (`INV-001` a `INV-004`, `RGN-001` a `RGN-010`, `DTC-001` a `DTC-015`, `RRS-001` a `RRS-004`, `CTN-001` a `CTN-008`) aparecem em ao menos um campo "atendidos" de `ETP-xxx`, sem omissão de regra criada no ciclo; não há norma `Revogada` tratada como ativa.
- A menção a `.gitignore:24` ocorre apenas como evidência fática de leitura (âncora da natureza fora de versionamento dos payloads, exigida por `PLN-003`), sem incluir `.gitignore`, `docs/auditoria/_arquivo/` ou `docs/planos/` como alvo de edição; não configura inclusão de escopo não autorizado.
- Baseline factual `99` testes foi reproduzido nesta validação (`rg -c "def test_" tests/*.py` = 99), consistente com a Seção 1 e com a definição de "3 rodadas estáveis".
- Notas não bloqueantes da Seção 3 do arquivo de exigências permanecem parcialmente atendidas e não afetam os PLNs da lista fechada: `R3-003` (job_timeout no wiring do `ETP-005`) e `R2-006`/`R2-007` (logs de terceiros e `PND-004`) foram absorvidos; a partição explícita de seções entre `ETP-001` e `ETP-006` sobre `README.md`/`AGENTS.md` (`R3-004`), o campo "Justificativa de Atomicidade" por etapa (`R3-005`, hoje apenas na Seção 5) e a razão das arestas do DAG (`R3-007`) seguem sem declaração nominal. Registro como observação, sem criar `PLN-xxx` e sem bloqueio.

## 4. Veredito

STATUS_GATE: APROVADO
