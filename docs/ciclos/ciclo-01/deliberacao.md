# DELIBERAÇÃO DO CICLO 01 — MODO HÍBRIDO v2

- **Ciclo:** 01
- **Origem:** importação determinística do Modo Híbrido v2.

## 1. Resumo da Rodada (Ciclo 01)

- **Itens no escopo aprovado:** 29
- **Aprovadas:** 29
- **Adiadas:** 0
- **Descartadas:** 0

## 2. Ata das Deliberações do Ciclo 01

### DOS-001 — Validação de entrada, unicidade e integridade referencial

- **Natureza:** DIRETRIZ_TECNICA_RECOMENDADA
- **Resolução:** APROVADA
- **Escolha vencedora:** [Documentar estado atual e pré-condições] Documentar que a validação síncrona na borda verifica apenas tipos e limites numéricos básicos, que erros no formato de dias e horários falham de modo assíncrono no trabalhador e que a unicidade de identificadores, a integridade referencial e a ausência de sobreposição temporal na mesma turma são pré-condições obrigatórias de responsabilidade do sistema chamador.
- **Condicionantes do decisor:** Nenhuma alteração deve ser introduzida nos esquemas de validação ou no código de produção durante este ciclo, cujo objetivo é retratar fielmente o funcionamento atual do serviço.
- **Vedações (opções rejeitadas):** [Implementar validação síncrona na borda] Alterar o código dos esquemas de entrada neste ciclo para impor validadores de unicidade, integridade referencial, sobreposição de horários, rejeição de campos extras e limites de cardinalidade com retorno de erro síncrono.
- **Impacto normativo:** Cria `DTC-001`, `RRS-003`, `CTN-006`
- **Justificativa da decisão:** Preserva intacto o contrato atual com o sistema produtor e registra de forma precisa na documentação técnica o que o serviço valida na entrada e quais garantias dependem do chamador.

### DOS-002 — Semântica dos estados de alocação e métricas de resultado

- **Natureza:** DELIBERACAO_POLITICA_NEGOCIO
- **Resolução:** APROVADA
- **Escolha vencedora:** [B] Manter dois campos com semântica documentada, registrando que turmas alocadas em uma única sala figuram em alocações definitivas, enquanto turmas sem sala e turmas integralmente divididas entre salas distintas figuram na lista de não alocadas, diferenciando-se a divisão completa pela presença de sugestões por horário.
- **Condicionantes do decisor:** O contrato de saída não pode ser alterado porque o sistema consumidor não será modificado nesta fase e utiliza essa separação intencionalmente para exigir validação humana antes de confirmar reservas de salas com horário dividido.
- **Vedações (opções rejeitadas):** [A] Criar estado explícito de divisão no contrato de saída; [C] Remover sugestões e reportar apenas turmas não alocadas.
- **Impacto normativo:** Cria `INV-002`, `RGN-001`, `CTN-001`
- **Justificativa da decisão:** Evita quebra contratual com o monólito consumidor e documenta a razão operacional pela qual as turmas divididas permanecem fora das alocações automáticas definitivas.

### DOS-003 — Autenticação, autorização e posse do job

- **Natureza:** DELIBERACAO_POLITICA_NEGOCIO
- **Resolução:** APROVADA
- **Escolha vencedora:** [A] Isolar por rede e firewall, mantendo a aplicação sem autenticação interna neste ciclo e documentando o isolamento de rede como requisito obrigatório de implantação.
- **Condicionantes do decisor:** O serviço deve ser documentado exatamente como opera hoje, sem introduzir exigência de credenciais, assinatura ou verificação de posse que altere o código ou o cliente neste ciclo.
- **Vedações (opções rejeitadas):** [B] Implantar proxy autenticado com assinatura e posse do trabalho neste ciclo; [C] Implantar identidade de serviço com certificados mútuos neste ciclo.
- **Impacto normativo:** Cria `INV-004`, `RRS-001`, `CTN-007`
- **Justificativa da decisão:** Retrata com fidelidade a arquitetura vigente do microserviço e formaliza a proteção por perímetro de rede privada como premissa operacional.

### DOS-004 — Retenção, durabilidade e expurgo de dados e resultados

- **Natureza:** DELIBERACAO_POLITICA_NEGOCIO
- **Resolução:** APROVADA
- **Escolha vencedora:** [A] Manter apenas expiração automática e declarar ausência de expurgo, documentando integralmente os prazos de expiração automática das chaves na memória compartilhada e o armazenamento local de arquivos históricos de calibração.
- **Condicionantes do decisor:** Nenhuma rotina de expurgo manual, alteração de configuração de persistência ou nova infraestrutura de cópia de segurança deve ser implementada no código neste ciclo documental.
- **Vedações (opções rejeitadas):** [B] Adicionar durabilidade contínua, cópia de segurança e rota de expurgo por solicitação neste ciclo; [C] Encurtar prazos de expiração e desligar a retenção de falhas neste ciclo.
- **Impacto normativo:** Cria `INV-003`, `RGN-009`, `RRS-002`, `CTN-007`
- **Justificativa da decisão:** Descreve fielmente a política de ciclo de vida baseada em tempo de expiração automático vigente no serviço.

### DOS-005 — Gates de integração contínua e verificação executável

- **Natureza:** DIRETRIZ_TECNICA_RECOMENDADA
- **Resolução:** APROVADA
- **Escolha vencedora:** [Documentar suíte e pipeline atuais] Documentar a suíte de testes existente, os simuladores utilizados em memória, as verificações executadas pelo pipeline contínuo e as lacunas conhecidas de cobertura automatizada sobre a camada de recuperação de falhas.
- **Condicionantes do decisor:** Não alterar a configuração do pipeline contínuo nem adicionar novas ferramentas de verificação ou novos arquivos de teste durante este ciclo documental.
- **Vedações (opções rejeitadas):** [Endurecer gates no pipeline neste ciclo] Adicionar verificadores de tipo, cobertura, formatação bloqueante, varredura de vulnerabilidades e serviço real de memória compartilhada ao pipeline neste ciclo.
- **Impacto normativo:** Cria `DTC-002`, `RRS-004`, `CTN-008`
- **Justificativa da decisão:** Fornece um retrato exato e verificável do estado atual dos testes e do pipeline contínuo para a documentação técnica.

### DOS-006 — Implantação operacional, construção de imagem e reversão

- **Natureza:** DIRETRIZ_TECNICA_RECOMENDADA
- **Resolução:** APROVADA
- **Escolha vencedora:** [Documentar implantação atual] Documentar o processo real de implantação manual via reconstrução de containers no servidor com o arquivo de composição produtiva e o procedimento manual de reversão via controle de versão.
- **Condicionantes do decisor:** Não modificar os arquivos de construção de imagem, composição de containers ou fluxos de integração contínua neste ciclo.
- **Vedações (opções rejeitadas):** [Automatizar publicação de artefato imutável neste ciclo] Publicar imagem imutável em registro externo por identificador de commit e alterar o arquivo de composição produtiva neste ciclo.
- **Impacto normativo:** Cria `DTC-003`, `CTN-008`
- **Justificativa da decisão:** Garante que o guia de operação e implantação descreva os comandos e procedimentos que realmente funcionam na estrutura atual.

### DOS-007 — Contrato de erro assíncrono e exposição de pilha técnica

- **Natureza:** DIRETRIZ_TECNICA_RECOMENDADA
- **Resolução:** APROVADA
- **Escolha vencedora:** [Documentar contrato de erro e três emissores atuais] Documentar o esquema atual de resposta de erro — incluindo o campo de pilha de execução — e os três fluxos que o emitem (exceção no trabalhador, rotina de falha da fila e processo varredor), acrescentando recomendação documental para que o consumidor não exiba a pilha técnica ao usuário final.
- **Condicionantes do decisor:** O esquema de erro não deve ser modificado nem ter o campo de pilha removido do código neste ciclo, preservando-se a compatibilidade com o cliente.
- **Vedações (opções rejeitadas):** [Alterar o contrato de erro no código neste ciclo] Remover o campo de pilha técnica do esquema público e introduzir novos campos de código de erro e retentativa no código neste ciclo.
- **Impacto normativo:** Cria `DTC-004`, `CTN-005`
- **Justificativa da decisão:** Documenta com precisão o formato de erro vigente e os três caminhos de falha sem introduzir quebra contratual.

### DOS-008 — Política de saída de notificações e restrição de rede

- **Natureza:** DIRETRIZ_TECNICA_RECOMENDADA
- **Resolução:** APROVADA
- **Escolha vencedora:** [Documentar envio direto e requisito de rede] Documentar que as notificações de resultado e de progresso são enviadas diretamente aos endereços informados no pedido sem lista restritiva no código e registrar a restrição de saída de tráfego como requisito de rede do ambiente.
- **Condicionantes do decisor:** Nenhuma validação de lista permitida de domínios, bloqueio de faixas de rede ou remoção de registros deve ser codificada na aplicação neste ciclo.
- **Vedações (opções rejeitadas):** [Implementar filtro de saída no código neste ciclo] Codificar lista permitida de servidores e bloqueio de endereços internos na aplicação neste ciclo.
- **Impacto normativo:** Cria `INV-004`, `DTC-005`, `RRS-001`, `CTN-007`
- **Justificativa da decisão:** Retrata o comportamento real de envio de notificações e orienta a proteção adequada na camada de infraestrutura de rede.

### DOS-009 — Entrega de notificação, progresso e rota de resgate

- **Natureza:** DIRETRIZ_TECNICA_RECOMENDADA
- **Resolução:** APROVADA
- **Escolha vencedora:** [Documentar tentativa única, faixa de progresso e rota de resgate] Documentar que os disparos de notificação ocorrem em tentativa única sem assinatura criptográfica, que as notificações de progresso cobrem a faixa de quinze a oitenta e cinco por cento enquanto o marco de cem por cento é gravado apenas na memória compartilhada e que a rota de consulta de resultado é o mecanismo oficial de resgate.
- **Condicionantes do decisor:** Não alterar o mecanismo de envio de notificações nem adicionar novas chamadas ou cabeçalhos de assinatura no código neste ciclo.
- **Vedações (opções rejeitadas):** [Implementar retentativa, caixa de saída e evento terminal via notificação neste ciclo] Alterar o trabalhador e o acompanhamento de soluções para reenviar notificações com assinatura e emitir o marco de cem por cento via chamada externa neste ciclo.
- **Impacto normativo:** Cria `DTC-006`, `RRS-002`, `CTN-004`
- **Justificativa da decisão:** Esclarece com exatidão para a equipe e para o sistema consumidor como o progresso e o resultado final são entregues e resgatados hoje.

### DOS-010 — Comportamento de submissão sem deduplicação automática

- **Natureza:** DELIBERACAO_POLITICA_NEGOCIO
- **Resolução:** APROVADA
- **Escolha vencedora:** [C] Não deduplicar e documentar, registrando que cada submissão gera um identificador novo e enfileira um trabalho independente, ficando sob responsabilidade do sistema chamador evitar reenvios duplicados.
- **Condicionantes do decisor:** Manter a rota de submissão inalterada, sem exigir cabeçalhos adicionais ou travas por período letivo.
- **Vedações (opções rejeitadas):** [A] Exigir chave de idempotência e deduplicar na aplicação; [B] Desduplicar automaticamente por conteúdo em janela curta.
- **Impacto normativo:** Cria `RGN-005`, `RRS-003`, `CTN-006`
- **Justificativa da decisão:** Mantém a simplicidade e a compatibilidade da rota de submissão, documentando claramente a divisão de responsabilidades com o sistema principal.

### DOS-011 — Admissão, concorrência serial e limites do trabalhador

- **Natureza:** DIRETRIZ_TECNICA_RECOMENDADA
- **Resolução:** APROVADA
- **Escolha vencedora:** [Documentar trabalhador serial e limites atuais] Documentar a execução serial em trabalhador único, o cálculo do tempo máximo do trabalho na fila e os limites configuráveis de memória e paralelismo interno do solucionador.
- **Condicionantes do decisor:** Não alterar o arquivo de composição produtiva nem adicionar bloqueios de tamanho de fila ou teto de tempo no esquema de entrada neste ciclo.
- **Vedações (opções rejeitadas):** [Impor teto de fila, limite de taxa e réplicas no código neste ciclo] Alterar os esquemas e a composição de containers para limitar a fila e escalar réplicas neste ciclo.
- **Impacto normativo:** Cria `DTC-007`, `RRS-003`, `CTN-006`
- **Justificativa da decisão:** Documenta fielmente os mecanismos de controle de memória e tempo que já existem no serviço e governam sua capacidade real.

### DOS-012 — Protocolo de escrita do resultado terminal e varredura de órfãos

- **Natureza:** DIRETRIZ_TECNICA_RECOMENDADA
- **Resolução:** APROVADA
- **Escolha vencedora:** [Documentar protocolo atual dos três escritores] Documentar o ciclo de vida das chaves de metadados, sinal de vida e resultado final, explicando como o trabalhador, a rotina de falha da fila e o varredor de órfãos interagem e verificam a existência prévia de resultado.
- **Condicionantes do decisor:** Não alterar a lógica de persistência na memória compartilhada nem introduzir scripts ou travas atômicas no código neste ciclo.
- **Vedações (opções rejeitadas):** [Implementar transição terminal atômica no código neste ciclo] Reescrever a gravação de resultados no trabalhador e no varredor com travas de exclusividade neste ciclo.
- **Impacto normativo:** Cria `DTC-008`, `RRS-002`, `CTN-005`
- **Justificativa da decisão:** Permite documentar com fidelidade o mecanismo de detecção de morte abrupta do trabalhador e suas condições reais de funcionamento.

### DOS-013 — Observabilidade, registros em saída padrão e diagnóstico

- **Natureza:** DIRETRIZ_TECNICA_RECOMENDADA
- **Resolução:** APROVADA
- **Escolha vencedora:** [Documentar registros atuais em saída padrão] Documentar os registros emitidos pelo trabalhador e pelo varredor em saída padrão — incluindo avisos de falha de notificação e detecção de órfãos — e os procedimentos de consulta de registros para diagnóstico operacional.
- **Condicionantes do decisor:** Não alterar o formato de registro no código nem adicionar bibliotecas de telemetria neste ciclo.
- **Vedações (opções rejeitadas):** [Implementar registros estruturados, métricas e ocultação no código neste ciclo] Alterar o código da aplicação para emitir registros estruturados com identificador de correlação e métricas neste ciclo.
- **Impacto normativo:** Cria `DTC-009`, `CTN-008`
- **Justificativa da decisão:** Fornece ao guia de operação e solução de problemas as mensagens e os comportamentos exatos que o operador encontra no sistema em produção.

### DOS-014 — Rota de saúde estática, variáveis padrão e memória compartilhada

- **Natureza:** DIRETRIZ_TECNICA_RECOMENDADA
- **Resolução:** APROVADA
- **Escolha vencedora:** [Documentar verificação estática de saúde e configuração atual] Documentar que a rota de saúde retorna resposta estática sem consultar a memória compartilhada, registrar os valores padrão de endereço da memória compartilhada no código e no exemplo de ambiente e descrever a configuração atual de volume persistente.
- **Condicionantes do decisor:** Não modificar a rota de saúde, a inicialização de conexão ou a configuração do serviço de memória compartilhada neste ciclo.
- **Vedações (opções rejeitadas):** [Alterar rota de saúde e configuração de memória compartilhada neste ciclo] Modificar a rota de saúde para testar a conexão, impor falha de inicialização e alterar políticas de memória neste ciclo.
- **Impacto normativo:** Cria `DTC-010`, `RRS-002`, `CTN-008`
- **Justificativa da decisão:** Impede interpretações equivocadas sobre o alcance da rota de saúde e documenta com precisão os valores padrão de configuração.

### DOS-015 — Arquitetura real de pacotes e mapa de estado compartilhado

- **Natureza:** DIRETRIZ_TECNICA_RECOMENDADA
- **Resolução:** APROVADA
- **Escolha vencedora:** [Documentar arquitetura real e mapa de chaves] Documentar a estrutura real dos pacotes da aplicação, a referência mútua entre a camada de rotas e a camada do trabalhador através do módulo de esquemas e a tabela completa das cinco chaves compartilhadas com seus tempos de expiração, leitores e escritores.
- **Condicionantes do decisor:** Não mover arquivos nem refatorar importações entre pacotes neste ciclo documental.
- **Vedações (opções rejeitadas):** [Extrair pacote de contratos e módulo de estado no código neste ciclo] Refatorar a árvore de código para criar novos pacotes de contratos e de acesso à memória compartilhada neste ciclo.
- **Impacto normativo:** Cria `DTC-011`, `CTN-008`
- **Justificativa da decisão:** Garante que os diagramas e descrições arquiteturais da documentação correspondam exatamente à organização física do código.

### DOS-016 — Inventário de dependências, alertas transitivos e calibração offline

- **Natureza:** DIRETRIZ_TECNICA_RECOMENDADA
- **Resolução:** APROVADA
- **Escolha vencedora:** [Documentar pacotes fixados e uso offline da calibração] Documentar o inventário completo de dependências diretas e transitivas fixadas no projeto, explicar que a biblioteca de calibração está declarada no grupo principal para uso pelo script offline (excluído da imagem final) e registrar os alertas de segurança conhecidos nos pacotes transitivos.
- **Condicionantes do decisor:** Não alterar o manifesto de pacotes nem o arquivo de trava de versões durante este ciclo documental.
- **Vedações (opções rejeitadas):** [Atualizar pacotes travados e reclassificar grupos no manifesto neste ciclo] Modificar os arquivos de dependências do repositório neste ciclo.
- **Impacto normativo:** Cria `DTC-012`, `RRS-004`, `CTN-008`
- **Justificativa da decisão:** Mantém total rastreabilidade e fidelidade documental em relação ao estado exato das dependências no commit auditado.

### DOS-017 — Empacotamento de containers e configuração da memória compartilhada

- **Natureza:** DIRETRIZ_TECNICA_RECOMENDADA
- **Resolução:** APROVADA
- **Escolha vencedora:** [Documentar containers e memória compartilhada como estão] Documentar a definição real da imagem do container em estágio único, o comando padrão do servidor web com dois trabalhadores, a execução sob usuário padrão e o serviço interno de memória compartilhada sem autenticação.
- **Condicionantes do decisor:** Não alterar os arquivos de construção de imagem ou de composição de containers neste ciclo.
- **Vedações (opções rejeitadas):** [Aplicar endurecimento de containers e senha na memória compartilhada neste ciclo] Modificar a imagem para usuário restrito e exigir autenticação na memória compartilhada neste ciclo.
- **Impacto normativo:** Cria `DTC-013`, `RRS-001`, `CTN-007`
- **Justificativa da decisão:** Retrata com precisão a infraestrutura de containers vigente e suas condições reais de operação.

### DOS-018 — Restrição de exposição de rede ao ambiente privado

- **Natureza:** DELIBERACAO_POLITICA_NEGOCIO
- **Resolução:** APROVADA
- **Escolha vencedora:** [A] Manter apenas em rede privada, sem porta pública, documentando a publicação de porta existente no arquivo de composição produtiva e a diretriz operacional de manter o serviço acessível exclusivamente na rede interna privada.
- **Condicionantes do decisor:** Não exigir nem configurar infraestrutura adicional de proxy reverso ou certificados neste ciclo documental.
- **Vedações (opções rejeitadas):** [B] Implantar proxy reverso com criptografia, autenticação e limite neste ciclo; [C] Expor o serviço diretamente de forma pública com proteção de borda.
- **Impacto normativo:** Cria `INV-004`, `RRS-001`, `CTN-007`
- **Justificativa da decisão:** Harmoniza a documentação de implantação com o modelo de operação interna em rede privada adotado pelo projeto.

### DOS-019 — Política de capacidade relaxada e pré-alocação soberana

- **Natureza:** DELIBERACAO_POLITICA_NEGOCIO
- **Resolução:** APROVADA
- **Escolha vencedora:** [C] Manter e declarar que é responsabilidade do chamador, estabelecendo como cláusula pétrea que o relaxamento da capacidade estrita transfere ao chamador a responsabilidade integral pelos pesos de penalidade enviados e que a pré-alocação manual é soberana sobre restrições automáticas.
- **Condicionantes do decisor:** Esta deliberação deve ser consagrada como cláusula pétrea do sistema, sendo vedada qualquer alteração no comportamento do motor ou no contrato para impor penalidades mínimas ou avisos adicionais.
- **Vedações (opções rejeitadas):** [A] Exigir penalidade positiva obrigatória na validação e adicionar campo de aviso no resultado; [B] Criar parâmetro independente de penalidade linear de excesso de capacidade.
- **Impacto normativo:** Cria `INV-001`, `INV-002`, `CTN-002`
- **Justificativa da decisão:** Fixa como regra imutável de domínio a autonomia do sistema controlador sobre a calibragem de pesos e a soberania absoluta das travas manuais de sala.

### DOS-020 — Fórmula de penalidades e prioridade de coorte

- **Natureza:** DELIBERACAO_POLITICA_NEGOCIO
- **Resolução:** APROVADA
- **Escolha vencedora:** [C] Aceitar o comportamento e corrigir a documentação, descrevendo fielmente a fórmula implementada de penalidade por horário sem sala dividida pelo número máximo de horários da requisição e o custo linear de divisão de coorte.
- **Condicionantes do decisor:** Preservar integralmente a equação atual da função objetivo no motor matemático e os pesos calibrados, ajustando exclusivamente a explicação documental para eliminar promessas imprecisas.
- **Vedações (opções rejeitadas):** [A] Alterar o motor para penalizar por grupo inteiro; [B] Alterar o motor para normalizar a penalidade pelo número individual de horários de cada grupo.
- **Impacto normativo:** Cria `RGN-002`, `CTN-003`
- **Justificativa da decisão:** Garante correspondência exata entre a documentação do modelo matemático e o cálculo real executado pelo solucionador.

### DOS-021 — Política de interrupção cooperativa em regime de melhor esforço

- **Natureza:** DELIBERACAO_POLITICA_NEGOCIO
- **Resolução:** APROVADA
- **Escolha vencedora:** [B] Manter como melhor esforço documentado, explicando que o pedido de parada grava um sinalizador consultado apenas quando o solucionador encontra nova solução intermediária, sem cancelar trabalhos ainda na fila e sem verificar conclusão prévia.
- **Condicionantes do decisor:** Não alterar a rota de parada nem o acompanhamento de soluções no código neste ciclo.
- **Vedações (opções rejeitadas):** [A] Alterar o código para remover trabalhos da fila e validar estado concluído antes de responder; [C] Alterar o solucionador para checar a parada periodicamente fora do evento de nova solução.
- **Impacto normativo:** Cria `RGN-003`, `CTN-004`
- **Justificativa da decisão:** Documenta com honestidade técnica o alcance e as limitações reais do mecanismo de parada graciosa implementado.

### DOS-022 — Envelope nominal de capacidade e retorno parcial no tempo limite

- **Natureza:** DELIBERACAO_POLITICA_NEGOCIO
- **Resolução:** APROVADA
- **Escolha vencedora:** [A] Definir metas, teto de entrada e parcial explícita na documentação técnica, registrando o envelope nominal observado nos semestres históricos, os limites de memória configurados e a entrega de solução parcial quando o tempo ou a memória de busca se esgotam.
- **Condicionantes do decisor:** Registrar as metas e o envelope nominal como referência documental do sistema atual, sem alterar os esquemas de validação no código neste ciclo.
- **Vedações (opções rejeitadas):** [B] Aumentar o tempo limite padrão e o dimensionamento físico de servidores neste ciclo; [C] Reescrever o motor matemático para particionar e recombinar o problema.
- **Impacto normativo:** Cria `RGN-006`, `RRS-003`, `CTN-006`
- **Justificativa da decisão:** Estabelece parâmetros claros de volumetria, memória e tempo de resposta na documentação técnica sem modificar a implementação.

### DOS-023 — Mapeamento de tempo esgotado sem solução como erro

- **Natureza:** DELIBERACAO_POLITICA_NEGOCIO
- **Resolução:** APROVADA
- **Escolha vencedora:** [C] Manter como erro e documentar, registrando que o esgotamento do tempo limite sem encontrar nenhuma solução viável produz estado desconhecido no solucionador, levanta exceção interna e é entregue ao consumidor no formato padrão de erro.
- **Condicionantes do decisor:** Não adicionar novos valores ao conjunto de estados do contrato de saída neste ciclo.
- **Vedações (opções rejeitadas):** [A] Adicionar estado próprio de tempo esgotado ao contrato e ao código; [B] Mapear o esgotamento de tempo sem solução como estado de inviabilidade matemática.
- **Impacto normativo:** Cria `RGN-004`, `CTN-005`
- **Justificativa da decisão:** Preserva a estabilidade do contrato de estados com o cliente e documenta com clareza o comportamento real diante de busca inconclusiva.

### DOS-024 — Escopo editorial de contrato, fronteira de confiança e privacidade

- **Natureza:** DELIBERACAO_POLITICA_NEGOCIO
- **Resolução:** APROVADA
- **Escolha vencedora:** [B] Contrato público mais fronteira de confiança e privacidade, estruturando a documentação técnica com a descrição fiel dos contratos, os requisitos de isolamento em rede privada, a matriz completa de tempos de expiração na memória compartilhada, o idioma português fixo e a declaração de operador sem tratamento de dados pessoais.
- **Condicionantes do decisor:** A documentação deve refletir o sistema exatamente como ele é construído hoje, sem exigir modificações prévias no código.
- **Vedações (opções rejeitadas):** [A] Documentar apenas o contrato superficial omitindo requisitos de rede, retenção e privacidade; [C] Publicar modelo ofensivo completo de ameaças na documentação geral.
- **Impacto normativo:** Cria `INV-002`, `INV-003`, `INV-004`, `RGN-010`, `CTN-007`
- **Justificativa da decisão:** Assegura uma documentação técnica completa, precisa e responsável para implantação, integração e governança.

### DOS-025 — Papel de executor efêmero e responsabilidade pelo histórico

- **Natureza:** DELIBERACAO_POLITICA_NEGOCIO
- **Resolução:** APROVADA
- **Escolha vencedora:** [B] Manter executor efêmero e pesos opacos, documentando que o microserviço não armazena histórico por período letivo nem versiona conjuntos de pesos, cabendo essa responsabilidade ao monólito controlador.
- **Condicionantes do decisor:** Não adicionar novos campos de linhagem ao resultado nem criar banco de dados histórico neste ciclo.
- **Vedações (opções rejeitadas):** [A] Alterar o contrato de resultado para incluir versão dos pesos e metadados de linhagem; [C] Criar armazenamento externo persistente para consulta histórica de semestres.
- **Impacto normativo:** Cria `INV-003`, `RGN-007`, `CTN-001`
- **Justificativa da decisão:** Reflete fielmente a separação arquitetural de responsabilidades entre o monólito principal e o trabalhador matemático sem estado.

### DOS-026 — Classificação textual de bloco e turno e horário civil local

- **Natureza:** DELIBERACAO_POLITICA_NEGOCIO
- **Resolução:** APROVADA
- **Escolha vencedora:** [B] Manter a convenção de nome e documentar, especificando na documentação a inferência dos blocos A e B pelo prefixo do nome da sala, a comparação normalizada sem acentos do tipo de curso, as abreviações aceitas para os dias da semana e o uso de horário civil local sem fuso horário.
- **Condicionantes do decisor:** Não alterar os esquemas de sala, grupo ou horário no código neste ciclo.
- **Vedações (opções rejeitadas):** [A] Adicionar novos campos obrigatórios de bloco e enumeração de turno ao contrato de entrada; [C] Codificar validação restritiva de nomes de salas contra lista fixa.
- **Impacto normativo:** Cria `RGN-008`, `CTN-002`
- **Justificativa da decisão:** Documenta de maneira exata as regras de negócio textuais e temporais que o solucionador aplica atualmente.

### DOS-027 — Documentação de campos inertes, superfície interna e rota de resgate

- **Natureza:** DIRETRIZ_TECNICA_RECOMENDADA
- **Resolução:** APROVADA
- **Escolha vencedora:** [Documentar campos ignorados, retorno polimórfico e estrutura interna] Documentar na especificação do contrato quais campos de entrada são validados porém ignorados pelo motor, esclarecer que a rota de resgate retorna código de sucesso tanto para resultado de otimização quanto para erro persistido e registrar as funções auxiliares do trabalhador e o módulo inativo existente no pacote do solucionador.
- **Condicionantes do decisor:** Não remover campos do contrato, não apagar arquivos do repositório e não alterar assinaturas de funções neste ciclo documental.
- **Vedações (opções rejeitadas):** [Refatorar superfície da aplicação no código neste ciclo] Remover campos inertes ou arquivos inativos e alterar a tipagem da rota de resgate no código neste ciclo.
- **Impacto normativo:** Cria `RGN-007`, `DTC-014`, `CTN-001`
- **Justificativa da decisão:** Elimina ambiguidades para quem consome ou mantém o serviço sem tocar no código em produção.

### DOS-028 — Alinhamento factual da documentação ao código de passo único

- **Natureza:** CORRECAO_TECNICA_UNANIME
- **Resolução:** APROVADA
- **Escolha vencedora:** [Alinhar textos documentais ao código real] Basear toda a documentação técnica exclusivamente na implementação real do motor unificado de passo único, na estrutura real de diretórios e arquivos, na numeração completa das restrições matemáticas e no comportamento real de validação e estados.
- **Condicionantes do decisor:** Garantir que nenhuma afirmação histórica defasada dos textos antigos seja repetida na documentação técnica completa, sem alterar o código de produção.
- **Vedações (opções rejeitadas):** [Reproduzir textos históricos defasados] Manter menções a solucionador de dois passes, diretório de configuração global inexistente ou validação semântica integral na borda.
- **Impacto normativo:** Cria `INV-002`, `RGN-010`, `DTC-015`, `CTN-003`, `CTN-008`
- **Justificativa da decisão:** Resolve de forma definitiva todas as contradições documentais identificadas na auditoria, cumprindo a missão central do ciclo.

### DOS-029 — Inventário documental completo de variáveis, baseline e código inativo

- **Natureza:** CORRECAO_TECNICA_UNANIME
- **Resolução:** APROVADA
- **Escolha vencedora:** [Documentar variáveis, baseline e módulo inativo sem alterar código] Incluir no inventário documental todas as variáveis de ambiente efetivamente lidas pelo código — incluindo o intervalo de varredura do processo varredor e os valores padrão de conexão —, o estado real do baseline executável de testes e formatação e o registro do módulo residual inativo.
- **Condicionantes do decisor:** Preservar os arquivos de código e configuração sem edição direta neste ciclo, tratando os pontos de higiene como registro documental fiel do estado atual do repositório.
- **Vedações (opções rejeitadas):** [Omitir variáveis não listadas no exemplo ou editar código de produção] Deixar de documentar a variável de intervalo do varredor ou modificar arquivos de código durante este ciclo documental.
- **Impacto normativo:** Cria `INV-002`, `DTC-014`, `DTC-015`, `CTN-008`
- **Justificativa da decisão:** Completa o levantamento factual de configuração e estado do repositório sem violar a diretriz de não alterar o código neste ciclo.

### Itens fora de escopo

Nenhum item de deliberação recebeu resolução global de adiamento ou descarte, pois todos os vinte e nove itens foram aprovados sob o enquadramento de documentação fiel do sistema atual. Por força das condicionantes estabelecidas pelo decisor humano, encontram-se estritamente fora de escopo de execução neste ciclo quaisquer alterações em código de produção, contratos de entrada e saída, esquemas de validação, arquivos de configuração de containers, manifestos e travas de dependências, fluxos de integração contínua e suíte de testes automatizados.

### Vedações do ciclo

1. É vedado alterar a semântica ou a estrutura dos campos de resposta para criar novos estados de divisão de turmas ou de tempo esgotado, bem como remover a lista de sugestões ou o campo de pilha técnica de erro.
2. É vedado alterar o motor matemático para exigir penalidade mínima na capacidade relaxada, modificar a fórmula proporcional da penalidade por horário sem sala, alterar o custo linear de quebra de coorte ou modificar a inferência textual de blocos e turnos.
3. É vedado alterar o comportamento da rota de submissão, da rota de interrupção ou da rota de resgate para impor autenticação nativa, deduplicação de trabalhos, remoção de itens da fila ou validadores adicionais de entrada.
4. É vedado modificar os arquivos de construção de imagem, composição de containers, manifesto de pacotes, arquivo de trava de versões, fluxos de integração contínua ou arquivos de código e teste do repositório.
5. Nenhuma norma anterior foi revogada neste ciclo inaugural, permanecendo protegidos contra edição não autorizada a normativa canônica, o dossiê consolidado, a pauta de governança e a totalidade do código-fonte do projeto.

## 3. Delta Normativo do Ciclo 01

### 3.1 Novas regras criadas neste ciclo

### INV-001 — Soberania da pré-alocação manual e responsabilidade do chamador na capacidade relaxada

- **Cláusula Pétrea:** Sim
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO o modo de capacidade estrita estiver desativado ou uma turma possuir sala pré-alocada manualmente, O SISTEMA DEVE preservar a soberania da pré-alocação manual sobre restrições automáticas de capacidade, blocos e disponibilidade para distribuição automática, cabendo exclusivamente ao sistema chamador a responsabilidade pela configuração dos pesos de penalidade na requisição.
- **DOS de origem:** `DOS-019`

### INV-002 — Preservação integral do código, contratos e infraestrutura no ciclo documental

- **Cláusula Pétrea:** Sim
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** ENQUANTO vigorar o ciclo voltado ao levantamento da documentação técnica do estado atual do serviço, O SISTEMA NÃO DEVE sofrer alterações em código de produção, contratos de entrada e saída, suíte de testes automatizados, manifestos de pacotes ou arquivos de orquestração de containers.
- **DOS de origem:** `DOS-002`, `DOS-019`, `DOS-024`, `DOS-028`, `DOS-029`

### INV-003 — Natureza efêmera do executor e ausência de tratamento de dados pessoais

- **Cláusula Pétrea:** Sim
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO processar trabalhos de otimização de alocação de salas, O SISTEMA DEVE operar exclusivamente como executor matemático efêmero sobre identificadores institucionais e contagens agregadas de demanda, sem coletar, identificar ou persistir dados pessoais de pessoas naturais e delegando a guarda histórica por período letivo ao sistema controlador.
- **DOS de origem:** `DOS-004`, `DOS-024`, `DOS-025`

### INV-004 — Isolamento em rede privada como fronteira de confiança obrigatória

- **Cláusula Pétrea:** Sim
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** ENQUANTO a aplicação operar sem mecanismo nativo de autenticação, autorização por posse de trabalho ou lista restritiva de destinos de notificação, O SISTEMA DEVE ser mantido exclusivamente em rede interna privada protegida por regras de bloqueio de borda, vedando-se a exposição pública direta de suas portas de comunicação.
- **DOS de origem:** `DOS-003`, `DOS-008`, `DOS-018`, `DOS-024`

### RGN-001 — Semântica de alocação em sala única, falta de sala e sugestão de divisão

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO a otimização matemática for concluída, O SISTEMA DEVE registrar na lista de alocações definitivas apenas as turmas com todos os horários atendidos em uma única sala e incluir na lista de turmas não alocadas tanto as turmas sem atendimento integral quanto as turmas integralmente atendidas em salas distintas, emitindo sugestões por horário exclusivamente para as turmas totalmente atendidas de forma dividida, a fim de exigir validação humana no sistema consumidor antes da reserva.
- **DOS de origem:** `DOS-002`

### RGN-002 — Cálculo proporcional da penalidade por horário sem sala e prioridade de coortes

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO compor a função objetivo do modelo matemático, O SISTEMA DEVE calcular a penalidade unitária por horário sem sala dividindo o peso de turma não alocada pelo maior número de horários entre as turmas da requisição com arredondamento para cima, aplicando o fator multiplicador de mil vezes aos horários sem sala de turmas vinculadas a uma coorte e penalizando linearmente cada sala adicional utilizada pelo conjunto da coorte.
- **DOS de origem:** `DOS-020`

### RGN-003 — Interrupção cooperativa em regime de melhor esforço

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO receber uma solicitação de interrupção para um trabalho existente no registro da fila, O SISTEMA DEVE gravar o sinalizador temporário de parada com validade de uma hora para que o motor interrompa a busca na próxima solução intermediária encontrada e devolva o estado interrompido, operando em regime de melhor esforço sem remover trabalhos ainda aguardando na fila e sem verificar conclusão prévia.
- **DOS de origem:** `DOS-021`

### RGN-004 — Mapeamento de esgotamento de tempo sem solução como estado de erro

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO o tempo limite de execução do motor matemático expirar sem que nenhuma solução viável tenha sido encontrada, O SISTEMA DEVE tratar o estado desconhecido retornado pelo solucionador como exceção interna e reportar o desfecho ao consumidor utilizando o contrato de erro com estado de erro.
- **DOS de origem:** `DOS-023`

### RGN-005 — Geração independente de trabalhos a cada submissão sem deduplicação

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO receber uma requisição de submissão de problema de alocação, O SISTEMA DEVE gerar um novo identificador único universal e enfileirar um trabalho independente sem deduplicação por período letivo ou conteúdo, cabendo ao sistema chamador evitar reenvios duplicados e conciliar eventuais resultados concorrentes.
- **DOS de origem:** `DOS-010`

### RGN-006 — Envelope nominal de capacidade e retorno de solução parcial por limite de tempo

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO operar dentro do envelope nominal de referência observado nos semestres históricos — cerca de cento e oitenta turmas, trinta e sete salas, cem horários e limite de trezentos segundos sob teto de quatro gigabytes de memória no trabalhador —, O SISTEMA DEVE encerrar a busca ao atingir o tempo máximo ou o teto configurado de memória do solucionador e retornar a melhor solução viável encontrada até aquele instante.
- **DOS de origem:** `DOS-022`

### RGN-007 — Opacidade de versão de pesos e descarte de metadados informativos na conversão

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO converter o payload recebido para as estruturas internas de cálculo e montar a resposta final, O SISTEMA DEVE aplicar diretamente os pesos numéricos enviados na configuração do pedido e ignorar os campos informativos de versão do contrato, identificador do período letivo, rótulo textual de horário, tipo de agrupamento, lista de turmas originais e código de disciplina.
- **DOS de origem:** `DOS-025`, `DOS-027`

### RGN-008 — Convenção textual de blocos e turnos e representação temporal civil local

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO avaliar restrições rígidas e penalidades direcionais de prédio e converter a grade de horários, O SISTEMA DEVE inferir o pertencimento aos blocos A e B pelo prefixo textual do nome da sala, identificar os cursos de graduação e pós-graduação pela comparação exata do texto normalizado sem acentos e converter as abreviações em português dos sete dias da semana e os horários civis locais em minutos contínuos sem fuso horário.
- **DOS de origem:** `DOS-026`

### RGN-009 — Ciclo de retenção por expiração automática na memória compartilhada

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO armazenar estados operacionais na memória compartilhada, O SISTEMA DEVE aplicar expiração automática de oitenta e seis mil e quatrocentos segundos para resultados finais e metadados de trabalho, três mil e seiscentos segundos para registros de progresso e sinais de parada e trinta segundos renovados a cada quinze segundos para sinais de vida do trabalhador, sem oferecer rotina ou rota de expurgo manual sob demanda.
- **DOS de origem:** `DOS-004`

### RGN-010 — Transparência documental sobre fronteira de confiança, retenção, idioma e privacidade

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO a documentação técnica completa do serviço for redigida, O SISTEMA DEVE ter declarados de forma explícita o contrato público observável, a exigência de isolamento em rede privada por ausência de autenticação nativa, a tabela integral de prazos de expiração na memória compartilhada, a emissão de mensagens exclusivamente em língua portuguesa e o papel de operador técnico que não trata dados pessoais.
- **DOS de origem:** `DOS-024`, `DOS-028`

### DTC-001 — Validação estrutural na borda e pré-condições semânticas do payload

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO documentar a validação de entrada da rota de submissão, O SISTEMA DEVE ter especificado que o aceite síncrono valida apenas a estrutura e os tipos básicos de dados, enquanto a validação do formato de dias e horários ocorre de forma assíncrona no trabalhador, constituindo pré-condições obrigatórias de responsabilidade do produtor a unicidade de identificadores, a integridade referencial de salas e horários e a ausência de sobreposição temporal dentro da mesma turma.
- **DOS de origem:** `DOS-001`

### DTC-002 — Escopo da suíte de testes automatizados e verificações do pipeline de integração

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO documentar a verificação executável e a estratégia de qualidade do repositório, O SISTEMA DEVE ter descritos os testes automatizados que exercitam o motor matemático real e simulam a memória compartilhada, o trabalhador síncrono e as chamadas externas em memória, bem como as etapas de verificação estática e construção de imagem do pipeline contínuo, registrando explicitamente a ausência de testes automatizados sobre o processo varredor de órfãos, o sinal de vida e a falha não capturada da fila.
- **DOS de origem:** `DOS-005`

### DTC-003 — Procedimento operacional de construção, implantação e reversão manual

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO documentar o fluxo de entrega e operação em produção, O SISTEMA DEVE ter descrito o procedimento real de implantação manual no servidor por meio de reconstrução local dos containers a partir do arquivo de composição produtiva e do arquivo de variáveis de ambiente local, bem como o processo manual de reversão por controle de versão.
- **DOS de origem:** `DOS-006`

### DTC-004 — Estrutura do contrato de erro assíncrono e três canais de emissão

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO documentar o tratamento de falhas assíncronas, O SISTEMA DEVE ter detalhados o contrato de resposta de erro — composto por identificador do trabalho, estado de erro, mensagem textual e pilha de execução — e os três emissores reais que o produzem (captura geral no trabalhador, rotina de falha da fila e processo varredor de trabalhos órfãos), orientando o sistema consumidor a não exibir a pilha técnica diretamente ao operador final.
- **DOS de origem:** `DOS-007`

### DTC-005 — Disparo direto de notificações de retorno e requisito de controle de saída

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO documentar o envio de notificações de resultado e de progresso, O SISTEMA DEVE ter explicitado que o trabalhador e o processo varredor realizam requisições diretamente para os endereços informados nos metadados do pedido sem lista interna de restrição de destinos no código, cabendo à infraestrutura de rede restringir a saída de tráfego dos containers exclusivamente ao servidor da aplicação principal.
- **DOS de origem:** `DOS-008`

### DTC-006 — Entrega de notificações em tentativa única, faixa de progresso e rota de resgate

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO documentar o protocolo de notificações e acompanhamento de progresso, O SISTEMA DEVE ter especificado que as notificações de retorno operam em tentativa única sem assinatura criptográfica, com tempo limite de dez segundos para o resultado final e três segundos em fluxo paralelo para o progresso limitado à faixa de quinze a oitenta e cinco por cento, sendo o marco de cem por cento gravado apenas na memória compartilhada e servindo a rota de consulta de resultado como mecanismo oficial de resgate durante vinte e quatro horas.
- **DOS de origem:** `DOS-009`

### DTC-007 — Topologia de trabalhador serial único, tempo limite de fila e proteção de memória

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO documentar a capacidade e o dimensionamento operacional, O SISTEMA DEVE ter registrados o processamento serial em instância única de trabalhador com nomes fixos de containers, o cálculo do tempo máximo de execução na fila como a soma do tempo limite do solucionador com cento e oitenta segundos de margem e os parâmetros de proteção contra esgotamento de memória (limite de quatro gigabytes no container, teto de três mil e quinhentos megabytes no solucionador e quatro fluxos paralelos de busca).
- **DOS de origem:** `DOS-011`

### DTC-008 — Protocolo de escrita do resultado terminal e detecção de trabalhos órfãos

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO documentar a resiliência contra interrupções abruptas e estouro de memória, O SISTEMA DEVE ter descrito o protocolo coordenado entre o registro de metadados do trabalho, a renovação periódica do sinal de vida e a varredura em processo separado a cada trinta segundos, esclarecendo que a rotina de falha da fila e o varredor verificam a existência prévia de resultado antes de gravar erro, embora a escrita final ocorra sem trava atômica de exclusividade.
- **DOS de origem:** `DOS-012`

### DTC-009 — Emissão de registros operacionais em saída padrão e diagnóstico de falhas

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO documentar o guia de operação e diagnóstico de problemas, O SISTEMA DEVE ter catalogados os registros emitidos em saída padrão pelo trabalhador e pelo varredor — incluindo os avisos de falha de rede ou código de erro em notificações de retorno e a detecção de trabalhos órfãos — e os comandos de inspeção de registros dos containers.
- **DOS de origem:** `DOS-013`

### DTC-010 — Verificação estática de saúde da aplicação, valores padrão de conexão e persistência

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO documentar a monitoração de saúde e a configuração da memória compartilhada, O SISTEMA DEVE ter esclarecido que a rota de saúde da interface web retorna resposta estática de disponibilidade sem testar a conexão com a memória compartilhada, que a variável de endereço da memória compartilhada possui valor padrão local no código distinto do exemplo de configuração para containers e que a instância produtiva utiliza volume persistente em disco sem política explícita de teto de memória.
- **DOS de origem:** `DOS-014`

### DTC-011 — Organização real dos pacotes da aplicação e mapa canônico de chaves compartilhadas

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO documentar a arquitetura interna do serviço, O SISTEMA DEVE ter representados os quatro pacotes reais do repositório (interface web, núcleo solucionador, trabalhador de fila e utilitários de calibração), a dependência mútua entre a camada de rotas e a camada de tarefas em torno do módulo de esquemas de dados e a tabela canônica das cinco chaves utilizadas na memória compartilhada com seus respectivos produtores, consumidores e tempos de expiração.
- **DOS de origem:** `DOS-015`

### DTC-012 — Inventário de dependências fixadas, uso offline da calibração e alertas transitivos

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO documentar as dependências de software e a ferramenta de calibração, O SISTEMA DEVE ter listados os pacotes diretos e versões travadas para o interpretador Python 3.14, explicando que a biblioteca de calibração bayesiana integra o grupo principal de pacotes embora o script consumidor seja excluído da imagem de produção e registrando os avisos de segurança conhecidos em pacotes transitivos.
- **DOS de origem:** `DOS-016`

### DTC-013 — Configuração de empacotamento dos containers e execução da memória compartilhada

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO documentar o empacotamento e a segurança de infraestrutura, O SISTEMA DEVE ter descritos a construção da imagem em estágio único sobre Debian Trixie com execução padrão sem usuário restrito, a inicialização do servidor web com dois processos trabalhadores e a execução da memória compartilhada sem senha em rede interna de containers.
- **DOS de origem:** `DOS-017`

### DTC-014 — Retorno polimórfico da rota de resgate e catalogação de componentes internos

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO documentar o contrato da rota de resgate de resultado e a estrutura interna de módulos, O SISTEMA DEVE ter explicitado que a consulta de resultado concluído retorna código de sucesso tanto para o objeto de alocação quanto para o objeto de erro persistido, além de identificar as funções auxiliares de conversão do trabalhador e a presença de módulo residual inativo no pacote do solucionador.
- **DOS de origem:** `DOS-027`, `DOS-029`

### DTC-015 — Fidelidade documental estrita ao motor unificado de passo único e às variáveis reais

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO redigir a documentação técnica completa do projeto, O SISTEMA DEVE ser descrito exclusivamente segundo a implementação real em passo único com variável tridimensional de grupo, horário e sala, corrigindo menções históricas a dois passes ou a diretórios de configuração inexistentes e inventariando todas as variáveis de ambiente efetivamente lidas pelo código, incluindo o intervalo de varredura do processo varredor e o estado de formatação do baseline.
- **DOS de origem:** `DOS-028`, `DOS-029`

### RRS-001 — Aceitação da ausência de autenticação nativa mitigada por isolamento de rede

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO o serviço operar no ciclo atual sem autenticação de rotas, sem verificação de posse de trabalho, sem filtro interno de destinos de notificação e com containers e memória compartilhada em configuração padrão, O SISTEMA DEVE ter esse risco residual formalmente aceito sob a condição obrigatória de operação exclusiva em rede privada isolada por firewall.
- **DOS de origem:** `DOS-003`, `DOS-008`, `DOS-017`, `DOS-018`

### RRS-002 — Aceitação de entrega em tentativa única e expiração volátil mitigadas pela rota de resgate

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO o serviço operar com notificações de retorno em tentativa única, memória compartilhada sem registro contínuo de escrita em disco e escrita de resultado terminal sem trava atômica, O SISTEMA DEVE ter esse risco residual formalmente aceito e mitigado pela persistência prévia do resultado por vinte e quatro horas para consulta ativa pelo sistema consumidor na rota de resgate.
- **DOS de origem:** `DOS-004`, `DOS-009`, `DOS-012`, `DOS-014`

### RRS-003 — Aceitação de validação semântica assíncrona e ausência de deduplicação sob controle do chamador

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO o serviço aceitar requisições sem validar na borda a unicidade de identificadores, as referências cruzadas, a sobreposição de horários e o teto de cardinalidade e sem deduplicar submissões repetidas, O SISTEMA DEVE ter esse risco residual formalmente aceito sob a premissa contratual de que o monólito produtor garante a integridade dos dados enviados e controla o reenvio de trabalhos.
- **DOS de origem:** `DOS-001`, `DOS-010`, `DOS-011`, `DOS-022`

### RRS-004 — Aceitação do estado atual de dependências transitivas e cobertura simulada no ciclo documental

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** ENQUANTO vigorar a vedação de alterações em código e manifestos no ciclo documental, O SISTEMA DEVE ter formalmente aceito o risco residual referente aos alertas de segurança em pacotes transitivos e à ausência de testes automatizados sobre o processo varredor com memória compartilhada real, registrando ambos os pontos de forma transparente na documentação técnica.
- **DOS de origem:** `DOS-005`, `DOS-016`

### CTN-001 — Verificação documental dos estados de alocação, divisão de turmas e campos ignorados

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Vinculação:** `RGN-001`, `RGN-007`, `DTC-014`
- **Enunciado:** Caso de verificação normativa sobre a fidelidade da documentação do contrato de entrada e saída para alocações únicas, divisões de turmas e metadados ignorados.
- **Dado:** O código real de extração de resultados do solucionador e de conversão de estruturas no trabalhador.
- **Quando:** A especificação do contrato de entrada e saída for verificada na documentação técnica.
- **Então:** A documentação deve distinguir claramente turmas em sala única, turmas sem sala e turmas com divisão completa acompanhada de sugestões para validação humana, listar todos os campos de entrada ignorados pelo motor e explicitar que a rota de resgate retorna código de sucesso tanto para resultado de otimização quanto para objeto de erro.
- **DOS de origem:** `DOS-002`, `DOS-025`, `DOS-027`

### CTN-002 — Verificação documental da soberania da pré-alocação manual e das regras de bloco e capacidade

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Vinculação:** `INV-001`, `RGN-008`
- **Enunciado:** Caso de verificação normativa sobre a cláusula pétrea de responsabilidade do chamador na capacidade relaxada, a soberania da trava manual e as convenções de bloco, turno e horário.
- **Dado:** O modelo matemático implementado com restrições condicionais de capacidade e prefixos de sala.
- **Quando:** As seções de regras de negócio e modelo matemático da documentação forem inspecionadas.
- **Então:** A documentação deve declarar como invariante que a pré-alocação manual sobrepõe capacidade, restrições de bloco e bloqueio automático, que o relaxamento de capacidade depende exclusivamente do peso de aperto enviado pelo chamador e que blocos, níveis de curso, dias da semana e horários seguem a convenção textual e temporal civil local.
- **DOS de origem:** `DOS-019`, `DOS-026`

### CTN-003 — Verificação documental da função objetivo, piso proporcional e coortes em passo único

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Vinculação:** `RGN-002`, `DTC-015`
- **Enunciado:** Caso de verificação normativa sobre a descrição matemática do motor unificado de passo único e da hierarquia real de penalidades.
- **Dado:** A implementação real da função objetivo escalada por fator mil no solucionador e a inexistência de segundo passe.
- **Quando:** A documentação da arquitetura e da formulação matemática for revisada.
- **Então:** A documentação deve descrever exclusivamente o modelo unificado de passo único, apresentar a equação exata da penalidade por horário sem sala dividida pelo maior número de horários da requisição e explicar que a prioridade de coorte incide como multiplicador sobre horários sem sala enquanto a quebra de coorte possui custo linear.
- **DOS de origem:** `DOS-020`, `DOS-028`

### CTN-004 — Verificação documental do ciclo de parada cooperativa, progresso e resgate de resultado

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Vinculação:** `RGN-003`, `DTC-006`
- **Enunciado:** Caso de verificação normativa sobre o funcionamento em melhor esforço do pedido de parada, a faixa de progresso via notificação e a rota de resgate.
- **Dado:** O comportamento real da classe de acompanhamento de soluções e das rotas de controle.
- **Quando:** O fluxo de acompanhamento de progresso, interrupção e recuperação de resultado for verificado na documentação.
- **Então:** A documentação deve explicitar que o sinal de parada é verificado apenas quando o solucionador encontra nova solução intermediária e não cancela trabalhos na fila, que a notificação de progresso opera em tentativa única entre quinze e oitenta e cinco por cento enquanto o marco de cem por cento é gravado apenas na memória compartilhada e que a rota de resgate preserva o resultado por vinte e quatro horas.
- **DOS de origem:** `DOS-009`, `DOS-021`

### CTN-005 — Verificação documental do tratamento de tempo esgotado e dos três emissores de erro

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Vinculação:** `RGN-004`, `DTC-004`, `DTC-008`
- **Enunciado:** Caso de verificação normativa sobre o mapeamento de esgotamento de tempo sem solução e os três fluxos de emissão de erro assíncrono.
- **Dado:** O mapeamento de estados do solucionador e as rotinas de falha do trabalhador, da fila e do varredor de órfãos.
- **Quando:** A documentação de erros, resiliência e recuperação de falhas for auditada.
- **Então:** A documentação deve demonstrar que o término do tempo limite sem solução viável resulta em exceção convertida para o estado de erro, detalhar o protocolo de sinal de vida e varredura de órfãos e recomendar que a pilha técnica contida no contrato de erro não seja exibida diretamente ao usuário final.
- **DOS de origem:** `DOS-007`, `DOS-012`, `DOS-023`

### CTN-006 — Verificação documental das pré-condições de entrada, ausência de deduplicação e capacidade

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Vinculação:** `RGN-005`, `RGN-006`, `DTC-001`, `DTC-007`
- **Enunciado:** Caso de verificação normativa sobre as pré-condições de validação do payload, a geração de trabalhos independentes e os limites operacionais do trabalhador.
- **Dado:** Os esquemas de entrada, a rota de submissão e os parâmetros de memória e tempo configurados para o trabalhador.
- **Quando:** A documentação de limites contratuais, submissão e capacidade operacional for inspecionada.
- **Então:** A documentação deve registrar as pré-condições de unicidade, integridade referencial e não sobreposição exigidas do chamador, a criação de trabalho independente a cada submissão, o cálculo do tempo limite da fila e o envelope nominal de execução sob quatro gigabytes de memória no container e três mil e quinhentos megabytes no solucionador.
- **DOS de origem:** `DOS-001`, `DOS-010`, `DOS-011`, `DOS-022`

### CTN-007 — Verificação documental da fronteira de rede privada, retenção, privacidade e containers

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Vinculação:** `INV-003`, `INV-004`, `RGN-009`, `RGN-010`, `DTC-005`, `DTC-013`
- **Enunciado:** Caso de verificação normativa sobre os requisitos de segurança de rede, a matriz de retenção na memória compartilhada e a postura de privacidade.
- **Dado:** A ausência de autenticação nativa nas rotas, o disparo direto de notificações e a configuração dos containers e da memória compartilhada.
- **Quando:** A seção de segurança, privacidade e infraestrutura da documentação técnica for avaliada.
- **Então:** A documentação deve declarar a obrigatoriedade de isolamento em rede privada e controle de saída por firewall, apresentar a tabela completa de tempos de expiração das cinco chaves compartilhadas, confirmar o idioma português fixo e atestar que o serviço atua como operador sem dados pessoais.
- **DOS de origem:** `DOS-003`, `DOS-004`, `DOS-008`, `DOS-017`, `DOS-018`, `DOS-024`

### CTN-008 — Verificação documental da arquitetura de pacotes, variáveis de ambiente, operação e baseline

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Vinculação:** `INV-002`, `DTC-002`, `DTC-003`, `DTC-009`, `DTC-010`, `DTC-011`, `DTC-012`, `DTC-015`
- **Enunciado:** Caso de verificação normativa sobre a arquitetura real de módulos, o inventário de variáveis de ambiente, o fluxo de operação e o baseline de testes e dependências.
- **Dado:** A árvore real do repositório, os arquivos de composição, os manifestos de pacotes e a suíte de testes no commit auditado.
- **Quando:** As seções de arquitetura, configuração, implantação, testes e manutenção da documentação forem verificadas.
- **Então:** A documentação deve retratar fielmente os pacotes e o mapa de estado compartilhado, listar todas as variáveis de ambiente lidas pelo código com seus valores padrão reais, descrever o procedimento real de implantação e reversão, detalhar o papel offline do script de calibração e registrar o estado exato da suíte de testes e dos pacotes transitivos sem que nenhum arquivo de código tenha sido alterado.
- **DOS de origem:** `DOS-005`, `DOS-006`, `DOS-013`, `DOS-014`, `DOS-015`, `DOS-016`, `DOS-028`, `DOS-029`

### 3.2 Regras de ciclos anteriores alteradas neste ciclo

### 3.3 Regras de ciclos anteriores revogadas neste ciclo

### 3.4 Riscos residuais aceitos neste ciclo

### RRS-001 — Aceitação da ausência de autenticação nativa mitigada por isolamento de rede

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO o serviço operar no ciclo atual sem autenticação de rotas, sem verificação de posse de trabalho, sem filtro interno de destinos de notificação e com containers e memória compartilhada em configuração padrão, O SISTEMA DEVE ter esse risco residual formalmente aceito sob a condição obrigatória de operação exclusiva em rede privada isolada por firewall.
- **DOS de origem:** `DOS-003`, `DOS-008`, `DOS-017`, `DOS-018`

### RRS-002 — Aceitação de entrega em tentativa única e expiração volátil mitigadas pela rota de resgate

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO o serviço operar com notificações de retorno em tentativa única, memória compartilhada sem registro contínuo de escrita em disco e escrita de resultado terminal sem trava atômica, O SISTEMA DEVE ter esse risco residual formalmente aceito e mitigado pela persistência prévia do resultado por vinte e quatro horas para consulta ativa pelo sistema consumidor na rota de resgate.
- **DOS de origem:** `DOS-004`, `DOS-009`, `DOS-012`, `DOS-014`

### RRS-003 — Aceitação de validação semântica assíncrona e ausência de deduplicação sob controle do chamador

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** QUANDO o serviço aceitar requisições sem validar na borda a unicidade de identificadores, as referências cruzadas, a sobreposição de horários e o teto de cardinalidade e sem deduplicar submissões repetidas, O SISTEMA DEVE ter esse risco residual formalmente aceito sob a premissa contratual de que o monólito produtor garante a integridade dos dados enviados e controla o reenvio de trabalhos.
- **DOS de origem:** `DOS-001`, `DOS-010`, `DOS-011`, `DOS-022`

### RRS-004 — Aceitação do estado atual de dependências transitivas e cobertura simulada no ciclo documental

- **Cláusula Pétrea:** Não
- **Vigência:** Ativa (Criada no Ciclo 1)
- **Enunciado:** ENQUANTO vigorar a vedação de alterações em código e manifestos no ciclo documental, O SISTEMA DEVE ter formalmente aceito o risco residual referente aos alertas de segurança em pacotes transitivos e à ausência de testes automatizados sobre o processo varredor com memória compartilhada real, registrando ambos os pontos de forma transparente na documentação técnica.
- **DOS de origem:** `DOS-005`, `DOS-016`

## 4. Escopo Obrigatório para o Planejador Técnico

| DOS | Natureza | Título | RGN/INV/DTC/CTN vinculados | Evidência / arquivo central |
|---|---|---|---|---|
| `DOS-001` | DIRETRIZ_TECNICA_RECOMENDADA | Escopo aprovado | CTN-006, DTC-001, RRS-003 | `app/api/schemas.py:SolveRequest` |
| `DOS-002` | DELIBERACAO_POLITICA_NEGOCIO | Escopo aprovado | CTN-001, INV-002, RGN-001 | `app/solver/engine.py:run_solver` |
| `DOS-003` | DELIBERACAO_POLITICA_NEGOCIO | Escopo aprovado | CTN-007, INV-004, RRS-001 | `app/api/routes.py:solve` |
| `DOS-004` | DELIBERACAO_POLITICA_NEGOCIO | Escopo aprovado | CTN-007, INV-003, RGN-009, RRS-002 | `app/worker/processor.py:_save_result_to_redis` |
| `DOS-005` | DIRETRIZ_TECNICA_RECOMENDADA | Escopo aprovado | CTN-008, DTC-002, RRS-004 | `.github/workflows/ci.yml:quality-and-tests` |
| `DOS-006` | DIRETRIZ_TECNICA_RECOMENDADA | Escopo aprovado | CTN-008, DTC-003 | `docker-compose.prod.yml:services` |
| `DOS-007` | DIRETRIZ_TECNICA_RECOMENDADA | Escopo aprovado | CTN-005, DTC-004 | `app/worker/tasks.py:process_job` |
| `DOS-008` | DIRETRIZ_TECNICA_RECOMENDADA | Escopo aprovado | CTN-007, DTC-005, INV-004, RRS-001 | `app/worker/processor.py:_send_webhook` |
| `DOS-009` | DIRETRIZ_TECNICA_RECOMENDADA | Escopo aprovado | CTN-004, DTC-006, RRS-002 | `app/solver/callbacks.py:StopAwareCallback` |
| `DOS-010` | DELIBERACAO_POLITICA_NEGOCIO | Escopo aprovado | CTN-006, RGN-005, RRS-003 | `app/api/routes.py:solve` |
| `DOS-011` | DIRETRIZ_TECNICA_RECOMENDADA | Escopo aprovado | CTN-006, DTC-007, RRS-003 | `docker-compose.prod.yml:worker` |
| `DOS-012` | DIRETRIZ_TECNICA_RECOMENDADA | Escopo aprovado | CTN-005, DTC-008, RRS-002 | `app/worker/sweeper.py:_sweep_once` |
| `DOS-013` | DIRETRIZ_TECNICA_RECOMENDADA | Escopo aprovado | CTN-008, DTC-009 | `app/worker/sweeper.py:main` |
| `DOS-014` | DIRETRIZ_TECNICA_RECOMENDADA | Escopo aprovado | CTN-008, DTC-010, RRS-002 | `app/api/routes.py:health_check` |
| `DOS-015` | DIRETRIZ_TECNICA_RECOMENDADA | Escopo aprovado | CTN-008, DTC-011 | `app/api/schemas.py:SolveResponse` |
| `DOS-016` | DIRETRIZ_TECNICA_RECOMENDADA | Escopo aprovado | CTN-008, DTC-012, RRS-004 | `pyproject.toml:dependencies` |
| `DOS-017` | DIRETRIZ_TECNICA_RECOMENDADA | Escopo aprovado | CTN-007, DTC-013, RRS-001 | `Dockerfile:CMD` |
| `DOS-018` | DELIBERACAO_POLITICA_NEGOCIO | Escopo aprovado | CTN-007, INV-004, RRS-001 | `docker-compose.prod.yml:api` |
| `DOS-019` | DELIBERACAO_POLITICA_NEGOCIO | Escopo aprovado | CTN-002, INV-001, INV-002 | `app/solver/engine.py:run_solver` |
| `DOS-020` | DELIBERACAO_POLITICA_NEGOCIO | Escopo aprovado | CTN-003, RGN-002 | `app/solver/engine.py:run_solver` |
| `DOS-021` | DELIBERACAO_POLITICA_NEGOCIO | Escopo aprovado | CTN-004, RGN-003 | `app/api/routes.py:stop_job` |
| `DOS-022` | DELIBERACAO_POLITICA_NEGOCIO | Escopo aprovado | CTN-006, RGN-006, RRS-003 | `app/solver/engine.py:run_solver` |
| `DOS-023` | DELIBERACAO_POLITICA_NEGOCIO | Escopo aprovado | CTN-005, RGN-004 | `app/solver/engine.py:run_solver` |
| `DOS-024` | DELIBERACAO_POLITICA_NEGOCIO | Escopo aprovado | CTN-007, INV-002, INV-003, INV-004, RGN-010 | `docs/API_CONTRACT.md:1` |
| `DOS-025` | DELIBERACAO_POLITICA_NEGOCIO | Escopo aprovado | CTN-001, INV-003, RGN-007 | `app/worker/processor.py:_to_internal_groups` |
| `DOS-026` | DELIBERACAO_POLITICA_NEGOCIO | Escopo aprovado | CTN-002, RGN-008 | `app/solver/utils.py:build_global_minutes` |
| `DOS-027` | DIRETRIZ_TECNICA_RECOMENDADA | Escopo aprovado | CTN-001, DTC-014, RGN-007 | `app/api/routes.py:get_result` |
| `DOS-028` | CORRECAO_TECNICA_UNANIME | Escopo aprovado | CTN-003, CTN-008, DTC-015, INV-002, RGN-010 | `README.md:1` |
| `DOS-029` | CORRECAO_TECNICA_UNANIME | Escopo aprovado | CTN-008, DTC-014, DTC-015, INV-002 | `app/worker/sweeper.py:SWEEP_INTERVAL_SECONDS` |

## 5. Fora de Escopo e Vedações do Ciclo

- Nenhum item `ADIADA` ou `DESCARTADA` na Ata.
- Nenhuma norma revogada neste ciclo.
