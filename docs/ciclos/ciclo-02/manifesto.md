# Manifesto do Ciclo 02

- **Ciclo:** 02
- **Status:** fechado
- **Atualizado em:** 2026-12-23T14:36:10-03:00
- **Commit base:** 08eb75315d1f8dba901d74d30cf42097f3ba341a
- **Commit final:** a354eb9ac95021399365f234e7d731f9dc30327b
- **Plano durável:** `plano.md` (sha256: 46d1933db68dcbcbaa99312bb0c3df7963c969d65fbced7757e14d4baaea7726)
- **Deliberação durável:** `deliberacao.md` (sha256: 728dd8819805beb83b3f40ed939f34677d6eddd8679890dd884c39af6b35266a)

## Rastreabilidade das Etapas

| Etapa | Título técnico | Commit | Status |
| --- | --- | --- | --- |
| ETP-001 | feat(config): centralizar leitura e validacao de ambiente | `661d45bedf03` | concluida |
| ETP-002 | feat(auth): exigir token nas rotas operacionais | `d43d68cdedf5` | concluida |
| ETP-003 | feat(webhooks): propagar token nas notificacoes de saida | `2dc142d12606` | concluida |
| ETP-004 | feat(schema): declarar contrato de entrada 1.1.0 | `1be8e5e46dc3` | concluida |
| ETP-005 | feat(status): diferenciar mensagens e preservar estados terminais | `b0be29f381ad` | concluida |
| ETP-006 | docs(operacao): alinhar contrato, rede privada e inventario | `d53bcb1b0028` | concluida |
| ETP-008 | test(webhooks): validar token, Redis e isolamento de falhas | `ffa5a32b8a94` | concluida |
| ETP-007 | docs(contrato): documentar campos opcionais, estados e resgate | `cd41a7a1f0ec` | concluida |
| ETP-009 | test(integracao): exercitar Redis e RQ reais no fluxo critico | `11e979d02230` | concluida |
| ETP-011 | test(auth): cobrir token, contrato 1.1.0 e estados terminais | `17deaefd4c91` | concluida |
| ETP-010 | ci(quality): fechar gates de formatacao, tipagem e lockfile | `a354eb9ac950` | concluida |

## Commits do Ciclo

- `661d45bedf03` feat(config): centralizar leitura e validacao de ambiente
- `d43d68cdedf5` feat(auth): exigir token nas rotas operacionais
- `2dc142d12606` feat(webhooks): propagar token nas notificacoes de saida
- `1be8e5e46dc3` feat(schema): declarar contrato de entrada 1.1.0
- `b0be29f381ad` feat(status): diferenciar mensagens e preservar estados terminais
- `d53bcb1b0028` docs(operacao): alinhar contrato, rede privada e inventario
- `ffa5a32b8a94` test(webhooks): validar token, Redis e isolamento de falhas
- `cd41a7a1f0ec` docs(contrato): documentar campos opcionais, estados e resgate
- `11e979d02230` test(integracao): exercitar Redis e RQ reais no fluxo critico
- `17deaefd4c91` test(auth): cobrir token, contrato 1.1.0 e estados terminais
- `a354eb9ac950` ci(quality): fechar gates de formatacao, tipagem e lockfile

## Artefatos

- `plano.md` e `deliberacao.md` são o núcleo decisório durável.
- `riscos-residuais.md` e `gate.md` são preservados quando existem.
- Artefatos brutos de execução são descartáveis e não integram este histórico.
- `plano.md` é registro histórico; instruções de execução já superadas não valem para ciclos futuros. A rastreabilidade corrente é este manifesto.
