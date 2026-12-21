# ESPECIFICAÇÃO NORMATIVA VIGENTE — alocacao-solver

## Cabeçalho de Vigência

- **Último ciclo consolidado:** Ciclo 02
- **Data de consolidação:** 2026-12-20 13:14:57
- **Deliberação de origem deste ciclo:** `docs/auditoria/consolidado/deliberacao-ciclo-02.md`
- **Escopo da reforma deste ciclo:** 7 itens `DOS-xxx` — autenticação `X-Webhook-Token` nas duas direções, contrato de entrada `1.1.0` com campos opcionais declarados, preservação da semântica de estados terminais e resgate, configuração centralizada e inventário de variáveis, cobertura automatizada e higiene documental e de `.env.example`.
- **Regras ativas:** 48 (`INV`: 4; `RGN`: 14; `DTC`: 18; `CTN`: 12); riscos residuais ativos: 5 (`RRS-001` a `RRS-005`).

## 1. Invariantes Canônicas Globais (`INV-001` a `INV-004`)

### INV-001 — Soberania da pré-alocação manual e responsabilidade do chamador na capacidade relaxada

- **Cláusula Pétrea:** Sim
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Enunciado:** QUANDO o modo de capacidade estrita estiver desativado ou uma turma possuir sala pré-alocada manualmente, O SISTEMA DEVE preservar a soberania da pré-alocação manual sobre restrições automáticas de capacidade, blocos e disponibilidade para distribuição automática, cabendo exclusivamente ao sistema chamador a responsabilidade pela configuração dos pesos de penalidade na requisição.
- **DOS de origem:** `DOS-019`

### INV-002 — Preservação integral do código, contratos e infraestrutura no ciclo documental

- **Cláusula Pétrea:** Sim
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Enunciado:** ENQUANTO vigorar o ciclo voltado ao levantamento da documentação técnica do estado atual do serviço, O SISTEMA NÃO DEVE sofrer alterações em código de produção, contratos de entrada e saída, suíte de testes automatizados, manifestos de pacotes ou arquivos de orquestração de containers.
- **DOS de origem:** `DOS-002`, `DOS-019`, `DOS-024`, `DOS-028`, `DOS-029`

### INV-003 — Natureza efêmera do executor e ausência de tratamento de dados pessoais

- **Cláusula Pétrea:** Sim
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Enunciado:** QUANDO processar trabalhos de otimização de alocação de salas, O SISTEMA DEVE operar exclusivamente como executor matemático efêmero sobre identificadores institucionais e contagens agregadas de demanda, sem coletar, identificar ou persistir dados pessoais de pessoas naturais e delegando a guarda histórica por período letivo ao sistema controlador.
- **DOS de origem:** `DOS-004`, `DOS-024`, `DOS-025`

### INV-004 — Isolamento em rede privada como fronteira de confiança obrigatória

- **Cláusula Pétrea:** Sim
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Enunciado:** ENQUANTO a aplicação operar sem mecanismo nativo de autenticação, autorização por posse de trabalho ou lista restritiva de destinos de notificação, O SISTEMA DEVE ser mantido exclusivamente em rede interna privada protegida por regras de bloqueio de borda, vedando-se a exposição pública direta de suas portas de comunicação.
- **DOS de origem:** `DOS-003`, `DOS-008`, `DOS-018`, `DOS-024`

## 2. Regras Normativas Vigentes (`RGN-001` a `RGN-014`)

### RGN-001 — Semântica de alocação em sala única, falta de sala e sugestão de divisão

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Enunciado:** QUANDO a otimização matemática for concluída, O SISTEMA DEVE registrar na lista de alocações definitivas apenas as turmas com todos os horários atendidos em uma única sala e incluir na lista de turmas não alocadas tanto as turmas sem atendimento integral quanto as turmas integralmente atendidas em salas distintas, emitindo sugestões por horário exclusivamente para as turmas totalmente atendidas de forma dividida, a fim de exigir validação humana no sistema consumidor antes da reserva.
- **DOS de origem:** `DOS-002`

### RGN-002 — Cálculo proporcional da penalidade por horário sem sala e prioridade de coortes

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Enunciado:** QUANDO compor a função objetivo do modelo matemático, O SISTEMA DEVE calcular a penalidade unitária por horário sem sala dividindo o peso de turma não alocada pelo maior número de horários entre as turmas da requisição com arredondamento para cima, aplicando o fator multiplicador de mil vezes aos horários sem sala de turmas vinculadas a uma coorte e penalizando linearmente cada sala adicional utilizada pelo conjunto da coorte.
- **DOS de origem:** `DOS-020`

### RGN-003 — Interrupção cooperativa em regime de melhor esforço

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Enunciado:** QUANDO receber uma solicitação de interrupção para um trabalho existente no registro da fila, O SISTEMA DEVE gravar o sinalizador temporário de parada com validade de uma hora para que o motor interrompa a busca na próxima solução intermediária encontrada e devolva o estado interrompido, operando em regime de melhor esforço sem remover trabalhos ainda aguardando na fila e sem verificar conclusão prévia.
- **DOS de origem:** `DOS-021`

### RGN-004 — Mapeamento de esgotamento de tempo sem solução como estado de erro

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Enunciado:** QUANDO o tempo limite de execução do motor matemático expirar sem que nenhuma solução viável tenha sido encontrada, O SISTEMA DEVE tratar o estado desconhecido retornado pelo solucionador como exceção interna e reportar o desfecho ao consumidor utilizando o contrato de erro com estado de erro.
- **DOS de origem:** `DOS-023`

### RGN-005 — Geração independente de trabalhos a cada submissão sem deduplicação

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Enunciado:** QUANDO receber uma requisição de submissão de problema de alocação, O SISTEMA DEVE gerar um novo identificador único universal e enfileirar um trabalho independente sem deduplicação por período letivo ou conteúdo, cabendo ao sistema chamador evitar reenvios duplicados e conciliar eventuais resultados concorrentes.
- **DOS de origem:** `DOS-010`

### RGN-006 — Envelope nominal de capacidade e retorno de solução parcial por limite de tempo

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Enunciado:** QUANDO operar dentro do envelope nominal de referência observado nos semestres históricos — cerca de cento e oitenta turmas, trinta e sete salas, cem horários e limite de trezentos segundos sob teto de quatro gigabytes de memória no trabalhador —, O SISTEMA DEVE encerrar a busca ao atingir o tempo máximo ou o teto configurado de memória do solucionador e retornar a melhor solução viável encontrada até aquele instante.
- **DOS de origem:** `DOS-022`

### RGN-007 — Opacidade de versão de pesos e descarte de metadados informativos na conversão

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Enunciado:** QUANDO converter o payload recebido para as estruturas internas de cálculo e montar a resposta final, O SISTEMA DEVE aplicar diretamente os pesos numéricos enviados na configuração do pedido e ignorar os campos informativos de versão do contrato, identificador do período letivo, rótulo textual de horário, tipo de agrupamento, lista de turmas originais e código de disciplina.
- **DOS de origem:** `DOS-025`, `DOS-027`

### RGN-008 — Convenção textual de blocos e turnos e representação temporal civil local

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Enunciado:** QUANDO avaliar restrições rígidas e penalidades direcionais de prédio e converter a grade de horários, O SISTEMA DEVE inferir o pertencimento aos blocos A e B pelo prefixo textual do nome da sala, identificar os cursos de graduação e pós-graduação pela comparação exata do texto normalizado sem acentos e converter as abreviações em português dos sete dias da semana e os horários civis locais em minutos contínuos sem fuso horário.
- **DOS de origem:** `DOS-026`

### RGN-009 — Ciclo de retenção por expiração automática na memória compartilhada

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Enunciado:** QUANDO armazenar estados operacionais na memória compartilhada, O SISTEMA DEVE aplicar expiração automática de oitenta e seis mil e quatrocentos segundos para resultados finais e metadados de trabalho, três mil e seiscentos segundos para registros de progresso e sinais de parada e trinta segundos renovados a cada quinze segundos para sinais de vida do trabalhador, sem oferecer rotina ou rota de expurgo manual sob demanda.
- **DOS de origem:** `DOS-004`

### RGN-010 — Transparência documental sobre fronteira de confiança, retenção, idioma e privacidade

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Alterada no Ciclo 02 — substitui a redação do Ciclo 01)
- **Enunciado:** QUANDO a documentação técnica completa do serviço for redigida, O SISTEMA DEVE ter declarados de forma explícita o contrato público observável, a exigência de isolamento em rede privada como defesa adicional e não substituta da autenticação por token compartilhado, a tabela integral de prazos de expiração na memória compartilhada, a emissão de mensagens exclusivamente em língua portuguesa e o papel de operador técnico que não trata dados pessoais.
- **DOS de origem:** `DOS-017`, `DOS-024`, `DOS-028`, `DOS-030`

### RGN-011 — Autenticação por token compartilhado nas rotas operacionais e recusa fail-closed

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 02)
- **Enunciado normativo:** QUANDO receber requisição em `POST /api/v1/solve`, `POST /api/v1/jobs/{job_id}/stop` ou `GET /api/v1/jobs/{job_id}/result`, O SISTEMA DEVE exigir o cabeçalho `X-Webhook-Token` com valor igual ao configurado em `ALOCACAO_SOLVER_API_TOKEN`, respondendo `401` sem enfileirar trabalho, gravar sinal de parada ou retornar resultado quando o cabeçalho estiver ausente ou inválido; quando `ALOCACAO_SOLVER_API_TOKEN` não estiver configurada, O SISTEMA DEVE recusar a operação em modo fail-closed; `GET /health` DEVE permanecer acessível sem autenticação e retornar `{"status":"ok"}`.
- **Gatilhos e pré-condições:** Requisição às rotas operacionais; presença de `ALOCACAO_SOLVER_API_TOKEN` no ambiente.
- **Comportamento obrigatório:** Validar o token com comparação que evite vazamento por tempo; não registrar o valor recebido nem o segredo; recusar sem efeitos colaterais.
- **Vedações:** Não expor rotas operacionais sem validação; não registrar token ou segredo em logs, respostas ou arquivos versionados; não exigir token em `GET /health`.
- **DOS de origem:** `DOS-001`
- **Arquivos/componentes afetados:** `app/api/routes.py`, `app/api/dependencies.py`, `.env.example`, `docs/API_CONTRACT.md`, `README.md`, `AGENTS.md`, `docs/INFRA_AND_WORKER.md`, `tests/test_routes.py`, `tests/test_e2e_lifecycle.py`

### RGN-012 — Declaração do contrato de entrada `1.1.0`, campos opcionais e política explícita de extras

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 02)
- **Enunciado normativo:** QUANDO validar o payload de submissão, O SISTEMA DEVE declarar no schema o contrato de entrada com versão corrente `1.1.0` e os campos opcionais `meta.generated_at`, `meta.builder_class`, `Group.nomdis`, `Group.codtur`, `Group.historical_adjustment_applied` e `Group.historical_adjustment_metadata`, com valores padrão e política explícita `extra="ignore"`, aceitando payloads das versões `1.0.0` e `1.1.0` e campos desconhecidos sem rejeição; `priority_weight` NÃO DEVE ser exigido nem declarado como parte de `Config`.
- **Gatilhos e pré-condições:** Validação de payload de submissão; documentação do contrato de entrada.
- **Comportamento obrigatório:** Declarar os campos opcionais no schema Pydantic e em `docs/API_CONTRACT.md`; preservar os campos obrigatórios e a versão `1.1.0`; não rejeitar campos desconhecidos.
- **Vedações:** Não validar a versão estritamente como `1.1.0` com rejeição de `1.0.0` ou de outras versões; não rejeitar campos desconhecidos; não declarar nem exigir `priority_weight` em `Config`; não alterar os campos obrigatórios.
- **DOS de origem:** `DOS-007`
- **Arquivos/componentes afetados:** `app/api/schemas.py`, `docs/API_CONTRACT.md`, `tests/test_schemas.py`, `tests/test_routes.py`, `tests/test_e2e_lifecycle.py`, `tests/test_worker_webhook.py`

### RGN-013 — Semântica preservada dos estados terminais, listas parciais e progresso por status

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 02)
- **Enunciado normativo:** QUANDO registrar e retornar o resultado de um trabalho, O SISTEMA DEVE preservar as três listas atuais do contrato de resposta, com `optimal` e `feasible` retornando alocações completas; `stopped` retornando a melhor solução parcial com `status="stopped"` e as listas parciais; `infeasible` retornando listas vazias; falhas retornando `SolveErrorResponse` com `status="error"`, `message` e `trace`; a mensagem de progresso terminal DEVE ser diferenciada por status; e a rota de resgate DEVE manter `200`, `404` e `425` com `Retry-After`, permanecendo documentado que atribuições parciais por horário não são exportadas.
- **Gatilhos e pré-condições:** Conclusão, interrupção, inviabilidade ou falha do processamento; atualização de progresso terminal; consulta de resultado.
- **Comportamento obrigatório:** Preservar o contrato de resposta e de resgate; distinguir os estados terminais; manter a documentação da semântica de listas parciais e de grupos não alocados.
- **Vedações:** Não aplicar alocação parcial como resultado completo; não emitir mensagem única de sucesso para todos os estados normais; não criar novos campos para decompor motivos nem exportar atribuições parciais por horário.
- **DOS de origem:** `DOS-009`
- **Arquivos/componentes afetados:** `app/worker/tasks.py`, `app/solver/engine.py`, `app/worker/processor.py`, `app/api/schemas.py`, `app/api/routes.py`, `docs/API_CONTRACT.md`

### RGN-014 — Alinhamento da documentação operacional e de `.env.example` ao contrato real

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 02)
- **Enunciado normativo:** QUANDO atualizar a documentação operacional e o exemplo de configuração, O SISTEMA DEVE manter `README.md`, `AGENTS.md`, `docs/API_CONTRACT.md` e `docs/INFRA_AND_WORKER.md` alinhados ao contrato real, com autenticação `X-Webhook-Token` nas duas direções configurada por `ALOCACAO_SOLVER_API_TOKEN`, isolamento em rede privada descrito como defesa adicional e não como substituto do token, versão `1.1.0`, campos opcionais declarados, semântica de `stopped` e `infeasible`, catálogo de variáveis atualizado com `ALOCACAO_SOLVER_API_TOKEN` vazio e `SWEEP_INTERVAL_SECONDS` em `.env.example`, e correção das afirmações sobre reconstrução do Redis pelo `Dockerfile`, hot reload do worker, rótulo de homologação, lista de campos ignorados e menções de `REDIS_URL` sem alterar a premissa documentada, sem versionar segredos.
- **Gatilhos e pré-condições:** Atualização documental e de exemplo de configuração.
- **Comportamento obrigatório:** Corrigir as contradições pontuais; documentar a divergência de `REDIS_URL` como premissa de operação; manter segredo fora de arquivos versionados.
- **Vedações:** Não versionar valor secreto; não descrever o isolamento de rede como substituto do token; não alterar a premissa documentada de `REDIS_URL`.
- **DOS de origem:** `DOS-017`, `DOS-030`
- **Arquivos/componentes afetados:** `.env.example`, `README.md`, `AGENTS.md`, `docs/API_CONTRACT.md`, `docs/INFRA_AND_WORKER.md`

## 3. Diretrizes Técnicas e Arquiteturais Invariantes (`DTC-001` a `DTC-018`)

### DTC-001 — Validação estrutural na borda e pré-condições semânticas do payload

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Enunciado:** QUANDO documentar a validação de entrada da rota de submissão, O SISTEMA DEVE ter especificado que o aceite síncrono valida apenas a estrutura e os tipos básicos de dados, enquanto a validação do formato de dias e horários ocorre de forma assíncrona no trabalhador, constituindo pré-condições obrigatórias de responsabilidade do produtor a unicidade de identificadores, a integridade referencial de salas e horários e a ausência de sobreposição temporal dentro da mesma turma.
- **DOS de origem:** `DOS-001`

### DTC-002 — Escopo da suíte de testes automatizados e verificações do pipeline de integração

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Alterada no Ciclo 02 — substitui a redação do Ciclo 01)
- **Enunciado:** QUANDO documentar a verificação executável e a estratégia de qualidade do repositório, O SISTEMA DEVE ter descritos os testes automatizados que exercitam o motor matemático real e simulam a memória compartilhada, o trabalhador síncrono e as chamadas externas em memória, bem como a cobertura de autenticação e modo fail-closed, propagação do token nos webhooks, varredor de órfãos, sinal de vida, falha não capturada da fila, estado desconhecido por tempo esgotado sem solução e contrato `1.1.0`, além das etapas de verificação estática, formatação, tipagem, lockfile e construção de imagem do pipeline contínuo.
- **DOS de origem:** `DOS-005`, `DOS-006`

### DTC-003 — Procedimento operacional de construção, implantação e reversão manual

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Enunciado:** QUANDO documentar o fluxo de entrega e operação em produção, O SISTEMA DEVE ter descrito o procedimento real de implantação manual no servidor por meio de reconstrução local dos containers a partir do arquivo de composição produtiva e do arquivo de variáveis de ambiente local, bem como o processo manual de reversão por controle de versão.
- **DOS de origem:** `DOS-006`

### DTC-004 — Estrutura do contrato de erro assíncrono e três canais de emissão

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Enunciado:** QUANDO documentar o tratamento de falhas assíncronas, O SISTEMA DEVE ter detalhados o contrato de resposta de erro — composto por identificador do trabalho, estado de erro, mensagem textual e pilha de execução — e os três emissores reais que o produzem (captura geral no trabalhador, rotina de falha da fila e processo varredor de trabalhos órfãos), orientando o sistema consumidor a não exibir a pilha técnica diretamente ao operador final.
- **DOS de origem:** `DOS-007`

### DTC-005 — Disparo direto de notificações de retorno e requisito de controle de saída

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Enunciado:** QUANDO documentar o envio de notificações de resultado e de progresso, O SISTEMA DEVE ter explicitado que o trabalhador e o processo varredor realizam requisições diretamente para os endereços informados nos metadados do pedido sem lista interna de restrição de destinos no código, cabendo à infraestrutura de rede restringir a saída de tráfego dos containers exclusivamente ao servidor da aplicação principal.
- **DOS de origem:** `DOS-008`

### DTC-006 — Entrega de notificações em tentativa única, faixa de progresso e rota de resgate

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Enunciado:** QUANDO documentar o protocolo de notificações e acompanhamento de progresso, O SISTEMA DEVE ter especificado que as notificações de retorno operam em tentativa única sem assinatura criptográfica, com tempo limite de dez segundos para o resultado final e três segundos em fluxo paralelo para o progresso limitado à faixa de quinze a oitenta e cinco por cento, sendo o marco de cem por cento gravado apenas na memória compartilhada e servindo a rota de consulta de resultado como mecanismo oficial de resgate durante vinte e quatro horas.
- **DOS de origem:** `DOS-009`

### DTC-007 — Topologia de trabalhador serial único, tempo limite de fila e proteção de memória

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Enunciado:** QUANDO documentar a capacidade e o dimensionamento operacional, O SISTEMA DEVE ter registrados o processamento serial em instância única de trabalhador com nomes fixos de containers, o cálculo do tempo máximo de execução na fila como a soma do tempo limite do solucionador com cento e oitenta segundos de margem e os parâmetros de proteção contra esgotamento de memória (limite de quatro gigabytes no container, teto de três mil e quinhentos megabytes no solucionador e quatro fluxos paralelos de busca).
- **DOS de origem:** `DOS-011`

### DTC-008 — Protocolo de escrita do resultado terminal e detecção de trabalhos órfãos

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Enunciado:** QUANDO documentar a resiliência contra interrupções abruptas e estouro de memória, O SISTEMA DEVE ter descrito o protocolo coordenado entre o registro de metadados do trabalho, a renovação periódica do sinal de vida e a varredura em processo separado a cada trinta segundos, esclarecendo que a rotina de falha da fila e o varredor verificam a existência prévia de resultado antes de gravar erro, embora a escrita final ocorra sem trava atômica de exclusividade.
- **DOS de origem:** `DOS-012`

### DTC-009 — Emissão de registros operacionais em saída padrão e diagnóstico de falhas

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Enunciado:** QUANDO documentar o guia de operação e diagnóstico de problemas, O SISTEMA DEVE ter catalogados os registros emitidos em saída padrão pelo trabalhador e pelo varredor — incluindo os avisos de falha de rede ou código de erro em notificações de retorno e a detecção de trabalhos órfãos — e os comandos de inspeção de registros dos containers.
- **DOS de origem:** `DOS-013`

### DTC-010 — Verificação estática de saúde da aplicação, valores padrão de conexão e persistência

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Enunciado:** QUANDO documentar a monitoração de saúde e a configuração da memória compartilhada, O SISTEMA DEVE ter esclarecido que a rota de saúde da interface web retorna resposta estática de disponibilidade sem testar a conexão com a memória compartilhada, que a variável de endereço da memória compartilhada possui valor padrão local no código distinto do exemplo de configuração para containers e que a instância produtiva utiliza volume persistente em disco sem política explícita de teto de memória.
- **DOS de origem:** `DOS-014`

### DTC-011 — Organização real dos pacotes da aplicação e mapa canônico de chaves compartilhadas

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Enunciado:** QUANDO documentar a arquitetura interna do serviço, O SISTEMA DEVE ter representados os quatro pacotes reais do repositório (interface web, núcleo solucionador, trabalhador de fila e utilitários de calibração), a dependência mútua entre a camada de rotas e a camada de tarefas em torno do módulo de esquemas de dados e a tabela canônica das cinco chaves utilizadas na memória compartilhada com seus respectivos produtores, consumidores e tempos de expiração.
- **DOS de origem:** `DOS-015`

### DTC-012 — Inventário de dependências fixadas, uso offline da calibração e alertas transitivos

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Enunciado:** QUANDO documentar as dependências de software e a ferramenta de calibração, O SISTEMA DEVE ter listados os pacotes diretos e versões travadas para o interpretador Python 3.14, explicando que a biblioteca de calibração bayesiana integra o grupo principal de pacotes embora o script consumidor seja excluído da imagem de produção e registrando os avisos de segurança conhecidos em pacotes transitivos.
- **DOS de origem:** `DOS-016`

### DTC-013 — Configuração de empacotamento dos containers e execução da memória compartilhada

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Enunciado:** QUANDO documentar o empacotamento e a segurança de infraestrutura, O SISTEMA DEVE ter descritos a construção da imagem em estágio único sobre Debian Trixie com execução padrão sem usuário restrito, a inicialização do servidor web com dois processos trabalhadores e a execução da memória compartilhada sem senha em rede interna de containers.
- **DOS de origem:** `DOS-017`

### DTC-014 — Retorno polimórfico da rota de resgate e catalogação de componentes internos

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Enunciado:** QUANDO documentar o contrato da rota de resgate de resultado e a estrutura interna de módulos, O SISTEMA DEVE ter explicitado que a consulta de resultado concluído retorna código de sucesso tanto para o objeto de alocação quanto para o objeto de erro persistido, além de identificar as funções auxiliares de conversão do trabalhador e a presença de módulo residual inativo no pacote do solucionador.
- **DOS de origem:** `DOS-027`, `DOS-029`

### DTC-015 — Fidelidade documental estrita ao motor unificado de passo único e às variáveis reais

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Enunciado:** QUANDO redigir a documentação técnica completa do projeto, O SISTEMA DEVE ser descrito exclusivamente segundo a implementação real em passo único com variável tridimensional de grupo, horário e sala, corrigindo menções históricas a dois passes ou a diretórios de configuração inexistentes e inventariando todas as variáveis de ambiente efetivamente lidas pelo código, incluindo o intervalo de varredura do processo varredor e o estado de formatação do baseline.
- **DOS de origem:** `DOS-028`, `DOS-029`

### DTC-016 — Propagação de `X-Webhook-Token` nos webhooks de saída

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 02)
- **Diretriz:** QUANDO enviar webhooks de progresso, resultado, erro, falha e varredura de órfãos, O SISTEMA DEVE ler `ALOCACAO_SOLVER_API_TOKEN` a cada chamada e enviar o cabeçalho `X-Webhook-Token` com o mesmo valor configurado, mantendo os tempos limite de dez segundos para resultado e erro e de três segundos para progresso, o isolamento de falha e a persistência em Redis antes da notificação; quando o token estiver ausente, O SISTEMA NÃO DEVE enviar o cabeçalho e DEVE registrar aviso sem o segredo.
- **Justificativa:** Garantir a aceitação dos webhooks pelo Laravel e preservar tempo limite, isolamento de falha e persistência prévia em Redis.
- **Vedações:** Não registrar o valor do token em logs; não remover a persistência em Redis antes da notificação; não suprimir o isolamento de falha; não alterar os tempos limite.
- **DOS de origem:** `DOS-002`
- **Arquivos/componentes afetados:** `app/worker/processor.py`, `app/solver/callbacks.py`, `app/worker/tasks.py`, `app/worker/sweeper.py`, `tests/test_worker_webhook.py`, `tests/test_solver_callbacks.py`

### DTC-017 — Cobertura automatizada de autenticação, webhooks, varredor, contrato `1.1.0` e gates de verificação

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 02)
- **Diretriz:** QUANDO verificar a conformidade do serviço, O SISTEMA DEVE manter a suíte rápida com simuladores em memória e adicionar fluxo de integração real com Redis e RQ em subconjunto crítico, criar testes de `401` e fail-closed, de propagação do cabeçalho nos webhooks, de varredor, sinal de vida, `on_job_failure`, estado desconhecido por tempo esgotado sem solução e contrato `1.1.0`, tornar o progresso injetável e determinístico e aplicar verificações estáticas com `ruff format --check`, tipagem e `poetry check --lock`.
- **Justificativa:** Tornar verificáveis os critérios de aceite da diretriz sem depender exclusivamente de ambiente de produção.
- **Vedações:** Não manter lacunas de cobertura para autenticação, webhooks, varredor, sinal de vida, falha de fila, tempo esgotado sem solução e contrato `1.1.0`; não depender exclusivamente de ambiente de produção.
- **DOS de origem:** `DOS-006`
- **Arquivos/componentes afetados:** `tests/`, `.github/workflows/ci.yml`, `docker-compose.test.yml`

### DTC-018 — Configuração centralizada, inventário de variáveis e validação no boot

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 02)
- **Diretriz:** QUANDO iniciar a API, o worker ou o varredor e ao ler configuração em tempo de chamada, O SISTEMA DEVE centralizar a leitura de configuração, validar as variáveis obrigatórias e a conexão com o Redis no boot com mensagens sem segredo, manter `GET /health` público e incluir `ALOCACAO_SOLVER_API_TOKEN` vazio e `SWEEP_INTERVAL_SECONDS` no `.env.example` e nos inventários.
- **Justificativa:** Eliminar a leitura dispersa de configuração e detectar erro de configuração no início da operação.
- **Vedações:** Não registrar segredo em mensagens; não tornar `GET /health` dependente de autenticação; não omitir variáveis do inventário; não versionar valor de token.
- **DOS de origem:** `DOS-017`
- **Arquivos/componentes afetados:** `app/api/dependencies.py`, `app/worker/tasks.py`, `app/worker/sweeper.py`, `.env.example`, `README.md`, `docs/INFRA_AND_WORKER.md`, `docs/API_CONTRACT.md`

## 4. Casos de Teste Normativos Obrigatórios (`CTN-001` a `CTN-012`)

### CTN-001 — Verificação documental dos estados de alocação, divisão de turmas e campos ignorados

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Vinculação:** `RGN-001`, `RGN-007`, `DTC-014`
- **Enunciado:** Caso de verificação normativa sobre a fidelidade da documentação do contrato de entrada e saída para alocações únicas, divisões de turmas e metadados ignorados.
- **Dado:** O código real de extração de resultados do solucionador e de conversão de estruturas no trabalhador.
- **Quando:** A especificação do contrato de entrada e saída for verificada na documentação técnica.
- **Então:** A documentação deve distinguir claramente turmas em sala única, turmas sem sala e turmas com divisão completa acompanhada de sugestões para validação humana, listar todos os campos de entrada ignorados pelo motor e explicitar que a rota de resgate retorna código de sucesso tanto para resultado de otimização quanto para objeto de erro.
- **DOS de origem:** `DOS-002`, `DOS-025`, `DOS-027`

### CTN-002 — Verificação documental da soberania da pré-alocação manual e das regras de bloco e capacidade

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Vinculação:** `INV-001`, `RGN-008`
- **Enunciado:** Caso de verificação normativa sobre a cláusula pétrea de responsabilidade do chamador na capacidade relaxada, a soberania da trava manual e as convenções de bloco, turno e horário.
- **Dado:** O modelo matemático implementado com restrições condicionais de capacidade e prefixos de sala.
- **Quando:** As seções de regras de negócio e modelo matemático da documentação forem inspecionadas.
- **Então:** A documentação deve declarar como invariante que a pré-alocação manual sobrepõe capacidade, restrições de bloco e bloqueio automático, que o relaxamento de capacidade depende exclusivamente do peso de aperto enviado pelo chamador e que blocos, níveis de curso, dias da semana e horários seguem a convenção textual e temporal civil local.
- **DOS de origem:** `DOS-019`, `DOS-026`

### CTN-003 — Verificação documental da função objetivo, piso proporcional e coortes em passo único

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Vinculação:** `RGN-002`, `DTC-015`
- **Enunciado:** Caso de verificação normativa sobre a descrição matemática do motor unificado de passo único e da hierarquia real de penalidades.
- **Dado:** A implementação real da função objetivo escalada por fator mil no solucionador e a inexistência de segundo passe.
- **Quando:** A documentação da arquitetura e da formulação matemática for revisada.
- **Então:** A documentação deve descrever exclusivamente o modelo unificado de passo único, apresentar a equação exata da penalidade por horário sem sala dividida pelo maior número de horários da requisição e explicar que a prioridade de coorte incide como multiplicador sobre horários sem sala enquanto a quebra de coorte possui custo linear.
- **DOS de origem:** `DOS-020`, `DOS-028`

### CTN-004 — Verificação documental do ciclo de parada cooperativa, progresso e resgate de resultado

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Vinculação:** `RGN-003`, `DTC-006`
- **Enunciado:** Caso de verificação normativa sobre o funcionamento em melhor esforço do pedido de parada, a faixa de progresso via notificação e a rota de resgate.
- **Dado:** O comportamento real da classe de acompanhamento de soluções e das rotas de controle.
- **Quando:** O fluxo de acompanhamento de progresso, interrupção e recuperação de resultado for verificado na documentação.
- **Então:** A documentação deve explicitar que o sinal de parada é verificado apenas quando o solucionador encontra nova solução intermediária e não cancela trabalhos na fila, que a notificação de progresso opera em tentativa única entre quinze e oitenta e cinco por cento enquanto o marco de cem por cento é gravado apenas na memória compartilhada e que a rota de resgate preserva o resultado por vinte e quatro horas.
- **DOS de origem:** `DOS-009`, `DOS-021`

### CTN-005 — Verificação documental do tratamento de tempo esgotado e dos três emissores de erro

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Vinculação:** `RGN-004`, `DTC-004`, `DTC-008`
- **Enunciado:** Caso de verificação normativa sobre o mapeamento de esgotamento de tempo sem solução e os três fluxos de emissão de erro assíncrono.
- **Dado:** O mapeamento de estados do solucionador e as rotinas de falha do trabalhador, da fila e do varredor de órfãos.
- **Quando:** A documentação de erros, resiliência e recuperação de falhas for auditada.
- **Então:** A documentação deve demonstrar que o término do tempo limite sem solução viável resulta em exceção convertida para o estado de erro, detalhar o protocolo de sinal de vida e varredura de órfãos e recomendar que a pilha técnica contida no contrato de erro não seja exibida diretamente ao usuário final.
- **DOS de origem:** `DOS-007`, `DOS-012`, `DOS-023`

### CTN-006 — Verificação documental das pré-condições de entrada, ausência de deduplicação e capacidade

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Vinculação:** `RGN-005`, `RGN-006`, `DTC-001`, `DTC-007`
- **Enunciado:** Caso de verificação normativa sobre as pré-condições de validação do payload, a geração de trabalhos independentes e os limites operacionais do trabalhador.
- **Dado:** Os esquemas de entrada, a rota de submissão e os parâmetros de memória e tempo configurados para o trabalhador.
- **Quando:** A documentação de limites contratuais, submissão e capacidade operacional for inspecionada.
- **Então:** A documentação deve registrar as pré-condições de unicidade, integridade referencial e não sobreposição exigidas do chamador, a criação de trabalho independente a cada submissão, o cálculo do tempo limite da fila e o envelope nominal de execução sob quatro gigabytes de memória no container e três mil e quinhentos megabytes no solucionador.
- **DOS de origem:** `DOS-001`, `DOS-010`, `DOS-011`, `DOS-022`

### CTN-007 — Verificação documental da fronteira de rede privada, retenção, privacidade e containers

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Vinculação:** `INV-003`, `INV-004`, `RGN-009`, `RGN-010`, `DTC-005`, `DTC-013`
- **Enunciado:** Caso de verificação normativa sobre os requisitos de segurança de rede, a matriz de retenção na memória compartilhada e a postura de privacidade.
- **Dado:** A ausência de autenticação nativa nas rotas, o disparo direto de notificações e a configuração dos containers e da memória compartilhada.
- **Quando:** A seção de segurança, privacidade e infraestrutura da documentação técnica for avaliada.
- **Então:** A documentação deve declarar a obrigatoriedade de isolamento em rede privada e controle de saída por firewall, apresentar a tabela completa de tempos de expiração das cinco chaves compartilhadas, confirmar o idioma português fixo e atestar que o serviço atua como operador sem dados pessoais.
- **DOS de origem:** `DOS-003`, `DOS-004`, `DOS-008`, `DOS-017`, `DOS-018`, `DOS-024`

### CTN-008 — Verificação documental da arquitetura de pacotes, variáveis de ambiente, operação e baseline

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Vinculação:** `INV-002`, `DTC-002`, `DTC-003`, `DTC-009`, `DTC-010`, `DTC-011`, `DTC-012`, `DTC-015`
- **Enunciado:** Caso de verificação normativa sobre a arquitetura real de módulos, o inventário de variáveis de ambiente, o fluxo de operação e o baseline de testes e dependências.
- **Dado:** A árvore real do repositório, os arquivos de composição, os manifestos de pacotes e a suíte de testes no commit auditado.
- **Quando:** As seções de arquitetura, configuração, implantação, testes e manutenção da documentação forem verificadas.
- **Então:** A documentação deve retratar fielmente os pacotes e o mapa de estado compartilhado, listar todas as variáveis de ambiente lidas pelo código com seus valores padrão reais, descrever o procedimento real de implantação e reversão, detalhar o papel offline do script de calibração e registrar o estado exato da suíte de testes e dos pacotes transitivos sem que nenhum arquivo de código tenha sido alterado.
- **DOS de origem:** `DOS-005`, `DOS-006`, `DOS-013`, `DOS-014`, `DOS-015`, `DOS-016`, `DOS-028`, `DOS-029`

### CTN-009 — Verificação automatizada de autenticação e fail-closed nas rotas operacionais

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 02)
- **Vinculação:** `RGN-011`, `DTC-017`
- **Dado:** Instância da API com `ALOCACAO_SOLVER_API_TOKEN` configurada e, em cenário separado, variável ausente.
- **Quando:** Submeter requisições a `/api/v1/solve`, `/api/v1/jobs/{job_id}/stop` e `/api/v1/jobs/{job_id}/result` com cabeçalho `X-Webhook-Token` ausente, inválido e válido, e acessar `/health` sem token.
- **Então:** Cabeçalho ausente ou inválido responde `401` sem enfileirar trabalho, gravar sinal de parada ou retornar resultado; cabeçalho válido é aceito; `/health` responde `200` com `{"status":"ok"}` sem token; configuração ausente recusa a operação em modo fail-closed.
- **DOS de origem:** `DOS-001`, `DOS-006`

### CTN-010 — Verificação automatizada do contrato `1.1.0`, campos opcionais e semântica de estados terminais

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 02)
- **Vinculação:** `RGN-012`, `RGN-013`, `DTC-017`
- **Dado:** Payload Laravel no contrato `1.1.0` com os campos opcionais declarados e payload legado `1.0.0`, ambos sem `priority_weight`; resultados de ciclo de vida nos estados `optimal`, `feasible`, `stopped`, `infeasible` e `error`.
- **Quando:** Validar schemas, executar fluxos de ciclo de vida e consultar a rota de resgate.
- **Então:** Payloads `1.0.0` e `1.1.0` são aceitos com os campos opcionais declarados e sem exigência de `priority_weight`; `stopped` preserva `status="stopped"` com solução parcial e listas parciais; `infeasible` retorna listas vazias; falhas retornam `SolveErrorResponse` com `status="error"`, `message` e `trace`; a rota de resgate mantém `200`, `404` e `425` com `Retry-After`.
- **DOS de origem:** `DOS-007`, `DOS-009`, `DOS-006`

### CTN-011 — Verificação automatizada de propagação do token nos webhooks de saída

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 02)
- **Vinculação:** `DTC-016`, `DTC-017`
- **Dado:** Chamadas de webhook de progresso, resultado, erro, falha e varredura de órfãos com `ALOCACAO_SOLVER_API_TOKEN` configurada e, em cenário separado, variável ausente.
- **Quando:** Executar os fluxos de webhook e verificar o cabeçalho enviado, a persistência em Redis e o tratamento de falha de rede ou HTTP.
- **Então:** O cabeçalho `X-Webhook-Token` é enviado com valor igual ao configurado; a ausência do token não envia cabeçalho e registra aviso sem o segredo; a persistência em Redis ocorre antes da notificação; falhas de rede ou HTTP permanecem isoladas e o valor do token não é registrado em logs.
- **DOS de origem:** `DOS-002`, `DOS-006`

### CTN-012 — Verificação de configuração, documentação, suíte de testes e gates de qualidade

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 02)
- **Vinculação:** `RGN-014`, `DTC-017`, `DTC-018`
- **Dado:** Repositório com configuração, documentação e suíte de testes no `HEAD` auditado, e ambiente com variáveis obrigatórias presentes e ausentes.
- **Quando:** Executar a suíte via `docker compose -f docker-compose.test.yml run --rm -T --build test`, `poetry run ruff check .`, `ruff format --check`, verificação de tipagem e `poetry check --lock`, validar o boot e revisar a documentação.
- **Então:** A suíte passa sem regressões; as verificações estáticas permanecem limpas; a API, o worker e o varredor validam a configuração e a conexão com o Redis no boot sem expor segredo; a documentação e o `.env.example` refletem o contrato real com `ALOCACAO_SOLVER_API_TOKEN` vazio e `SWEEP_INTERVAL_SECONDS`, sem contradizer a diretriz.
- **DOS de origem:** `DOS-017`, `DOS-030`, `DOS-006`

## 5. Riscos Residuais Ativos (`RRS-001` a `RRS-005`)

### RRS-001 — Aceitação da ausência de autenticação nativa mitigada por isolamento de rede

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Alterada no Ciclo 02 — substitui a redação do Ciclo 01)
- **Enunciado:** QUANDO o serviço operar com autenticação por token compartilhado `X-Webhook-Token` sem verificação de posse de trabalho por chamador e sem filtro interno de destinos de notificação e com containers e memória compartilhada em configuração padrão, O SISTEMA DEVE ter esse risco residual formalmente aceito sob a condição obrigatória de operação exclusiva em rede privada isolada por firewall, mantida como defesa adicional e não como substituto do token.
- **DOS de origem:** `DOS-001`, `DOS-002`, `DOS-003`, `DOS-008`, `DOS-017`, `DOS-018`

### RRS-002 — Aceitação de entrega em tentativa única e expiração volátil mitigadas pela rota de resgate

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Enunciado:** QUANDO o serviço operar com notificações de retorno em tentativa única, memória compartilhada sem registro contínuo de escrita em disco e escrita de resultado terminal sem trava atômica, O SISTEMA DEVE ter esse risco residual formalmente aceito e mitigado pela persistência prévia do resultado por vinte e quatro horas para consulta ativa pelo sistema consumidor na rota de resgate.
- **DOS de origem:** `DOS-004`, `DOS-009`, `DOS-012`, `DOS-014`

### RRS-003 — Aceitação de validação semântica assíncrona e ausência de deduplicação sob controle do chamador

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Enunciado:** QUANDO o serviço aceitar requisições sem validar na borda a unicidade de identificadores, as referências cruzadas, a sobreposição de horários e o teto de cardinalidade e sem deduplicar submissões repetidas, O SISTEMA DEVE ter esse risco residual formalmente aceito sob a premissa contratual de que o monólito produtor garante a integridade dos dados enviados e controla o reenvio de trabalhos.
- **DOS de origem:** `DOS-001`, `DOS-010`, `DOS-011`, `DOS-022`

### RRS-004 — Aceitação do estado atual de dependências transitivas e cobertura simulada no ciclo documental

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01)
- **Enunciado:** ENQUANTO vigorar a vedação de alterações em código e manifestos no ciclo documental, O SISTEMA DEVE ter formalmente aceito o risco residual referente aos alertas de segurança em pacotes transitivos e à ausência de testes automatizados sobre o processo varredor com memória compartilhada real, registrando ambos os pontos de forma transparente na documentação técnica.
- **DOS de origem:** `DOS-005`, `DOS-016`

### RRS-005 — Aceitação do desvio de escopo revertido na etapa ETP-001 (ressalva do escalonamento DLB-001)

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 01, sincronizada na Fase 5)
- **Enunciado:** QUANDO uma etapa do ciclo documental tocar arquivos fora de seus alvos declarados e for corrigida por restauração ao snapshot canônico antes do commit, O SISTEMA DEVE ter formalmente aceito o risco residual de contaminação acidental da normativa e dos registros duráveis do ciclo por edições fora de escopo, mitigado pela guarda determinística de escopo e pela deliberação humana [B] do escalonamento `DLB-001`.
- **Nota de sincronização:** o registro de execução da Fase 4 (`docs/auditoria/consolidado/riscos-residuais-ciclo-01.md` e `docs/ciclos/ciclo-01/riscos-residuais.md`) denomina este risco como `RRS-001`, colidindo com o `RRS-001` normativo preexistente (autenticação e isolamento de rede); este ID foi renumerado aqui para `RRS-005` a fim de preservar os IDs existentes desta Seção 5. Recomenda-se namespace próprio (ex.: `ERR-xxx`) para riscos de execução em ciclos futuros.
- **Origem:** `FIS-001` / `DLB-001` — Etapa `ETP-001`, volta 3, canal terminal.
