# Ciclos Duráveis

Cada subdiretório `ciclo-XX/` preserva o núcleo decisório e a rastreabilidade
do ciclo no histórico versionado do projeto:

- `plano.md`: plano de implementação aprovado;
- `deliberacao.md`: decreto do ciclo com as decisões humanas;
- `riscos-residuais.md`: riscos aceitos, quando existirem;
- `gate.md`: selo determinístico da Fase 3, quando existir;
- `manifesto.md`: mapa durável entre etapas, commits e artefatos do ciclo.

Artefatos brutos de execução (diffs, logs, pareceres e relatórios de auditoria)
são descartáveis, não integram o histórico versionado e não são necessários para
compreender o resultado do ciclo. O `plano.md` de cada diretório é registro
histórico; instruções de execução já superadas não se aplicam a ciclos futuros.
