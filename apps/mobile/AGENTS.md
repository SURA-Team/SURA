# Instruções do aplicativo — `apps/mobile`

Aplicativo Expo/React Native do SURA, para Android, iOS e web. As regras de processo estão no [AGENTS.md da raiz](../../AGENTS.md) e valem aqui. Este arquivo tem só o que é do aplicativo.

## Expo

O Expo mudou. Leia a documentação versionada em https://docs.expo.dev/versions/v58.0.0/ antes de escrever código ou de alterar dependências, configuração ou APIs do Expo.

## Telas

- Confira cada peça com o frame, conforme "Telas" no AGENTS.md da raiz. O frame vale sobre o Design System.
- Procure em `src/components/ui/` antes de criar um componente.
- Os estados comuns já têm componente: `SkeletonList` ou `Loading` para carregando; `StateCard` para vazio, erro e sem permissão; `InlineAlert` para aviso dentro da tela. Para sem conexão, use a faixa que o módulo já tem.
- Ícone vem do componente `Icon`, com o Phosphor Regular. Nunca desenhe um ícone à mão.
- Depois do login, o cabeçalho é um só e fica parado: ao trocar de tela, muda só o que está abaixo dele. Nenhuma tela desenha o próprio, e um módulo novo entra em `APP_SCREENS`, em `src/app/_layout.jsx`.

## Contrato

O contrato fica em [`docs/04-contratos/`](../../docs/04-contratos/openapi/README.md). O app não tem regra de negócio do servidor: pode validar para responder rápido, mas a regra vale na API.

## Documentação do aplicativo

Ela descreve só como o código funciona. Regra e decisão são citadas pelo identificador, com link. Atualize o arquivo quando o comportamento do código mudar.

| Arquivo | Conteúdo |
| --- | --- |
| [`README.md`](README.md) | Configuração local, execução, estrutura e validação |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | Convenções de código |
| [`docs/architecture.md`](docs/architecture.md) | Camadas, rotas, interface, estado e serviços |
| [`docs/api-contract.md`](docs/api-contract.md) | Como o app consome a API |
| [`docs/mocks.md`](docs/mocks.md) | Modo mock do aplicativo |
| [`docs/security-and-data.md`](docs/security-and-data.md) | Como o app trata credenciais e dados |
| [`docs/product-status.md`](docs/product-status.md) | O que está implementado, parcial, simulado ou planejado no código |
| [`docs/testing.md`](docs/testing.md) | Testes automatizados e checklist manual |
| [`docs/release.md`](docs/release.md) | Build e distribuição |
| [`docs/skills.md`](docs/skills.md) | Skills de agentes em `.claude/skills` |

## Validação

Rode dentro de `apps/mobile/`:

```bash
npm test
npm run lint
npx tsc --noEmit
```
