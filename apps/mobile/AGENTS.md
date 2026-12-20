# Instruções dos agentes — `apps/mobile`

Aplicativo Expo/React Native do SURA — Sistema Unificado Rede Andrade —, para Android, iOS e web. Até o monorepo do [ADR-038](../../docs/02-arquitetura/adrs/ADR-038-monorepo-do-sura.md), ficava no repositório `sura-app`.

## Regras do monorepo

As regras do [AGENTS.md da raiz](../../AGENTS.md) valem aqui: fonte de verdade (`docs/` na `dev` e a aba Decisões do Suricato), decisão que falta, documentos, branches e pull requests. Este arquivo acrescenta só o que é do aplicativo.

- A Task, a Feature Spec, as regras, os ADRs e o contrato OpenAPI ficam no acervo, em [`docs/`](../../docs/README.md). O contrato consumido pelo app fica em [`docs/04-contratos/openapi/`](../../docs/04-contratos/openapi/).
- A documentação desta pasta (`README.md`, `CONTRIBUTING.md` e `docs/`) descreve somente como o código do aplicativo funciona e como trabalhar nele. Quando precisar de uma regra ou decisão, cite o identificador e o link do acervo em vez de copiá-la.

## Expo

O Expo mudou. Leia a documentação versionada em https://docs.expo.dev/versions/v58.0.0/ antes de escrever código ou de alterar dependências, configuração ou APIs do Expo.

## Documentação do aplicativo

| Arquivo | Conteúdo |
| --- | --- |
| [`README.md`](README.md) | Configuração local, execução, estrutura e validação |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | Convenções de código, commits e definição de pronto |
| [`docs/architecture.md`](docs/architecture.md) | Camadas, rotas, interface, estado e serviços |
| [`docs/api-contract.md`](docs/api-contract.md) | Como o app consome a API e onde o código ainda diverge do contrato |
| [`docs/mocks.md`](docs/mocks.md) | Modo mock do aplicativo (mock de cliente, no vocabulário do ADR-021) |
| [`docs/security-and-data.md`](docs/security-and-data.md) | Comportamento técnico do app com credenciais e dados |
| [`docs/product-status.md`](docs/product-status.md) | O que está implementado, parcial, simulado ou planejado no código |
| [`docs/testing.md`](docs/testing.md) | Testes automatizados e checklist manual |
| [`docs/release.md`](docs/release.md) | Build e distribuição |
| [`docs/skills.md`](docs/skills.md) | Skills de agentes versionadas em `.claude/skills` |

Atualize esses arquivos quando o comportamento do código mudar.

## Validação

Rode dentro de `apps/mobile/`:

```bash
npm test
npm run lint
npx tsc --noEmit
```

As lacunas conhecidas dessas verificações estão no [`README.md`](README.md#qualidade-e-validação). Não declare uma verificação como aprovada sem executá-la.
