# Instruções dos agentes — `sura-app`

Aplicativo Expo/React Native do SURA — Sistema Unificado Rede Andrade —, para Android, iOS e web.

## Expo

O Expo mudou. Leia a documentação versionada em https://docs.expo.dev/versions/v57.0.0/ antes de escrever código ou de alterar dependências, configuração ou APIs do Expo.

## Documentação do projeto: `docs-sura`

A fonte de verdade do SURA é o repositório [`SURA-Team/docs-sura`](https://github.com/SURA-Team/docs-sura), na branch `main`: requisitos, regras de negócio, Feature Specs, ADRs, contratos OpenAPI e Tasks. Quando ele estiver clonado ao lado deste repositório (`../docs-sura`), leia de lá; caso contrário, consulte a `main` no GitHub.

Antes de implementar:

1. localize a Task pelo identificador (`TASK-…`) em [`docs/09-tasks/`](https://github.com/SURA-Team/docs-sura/tree/main/docs/09-tasks) e leia-a inteira: ela deve bastar para cerca de 80% do trabalho;
2. siga os links da Task para a Feature Spec, as regras (`RN-…`), os requisitos (`RF-…`, `RNF-…`), os ADRs e o contrato em [`docs/04-contratos/openapi/`](https://github.com/SURA-Team/docs-sura/tree/main/docs/04-contratos/openapi);
3. confira o campo `status` de cada documento: só `aprovado` vale como decisão; `em-revisao` pode ser citado com a ressalva de que ainda não foi validado; nada de `rascunhos/` vale como fonte.

Regras:

- O código segue os ADRs e os contratos aprovados. Quando o código atual divergir deles, a divergência é trabalho de uma Task, e não regra a ser preservada ou documentada como vigente.
- Não registre neste repositório requisitos, regras de negócio, decisões de arquitetura, ADRs ou contratos. Eles pertencem ao `docs-sura` e seguem o fluxo de `rascunhos/` e aprovação humana descrito no [`AGENTS.md` do `docs-sura`](https://github.com/SURA-Team/docs-sura/blob/main/AGENTS.md).
- A documentação deste repositório (`README.md`, `CONTRIBUTING.md` e `docs/`) descreve somente como o código funciona e como trabalhar nele. Quando precisar de uma regra ou decisão, cite o identificador e o link do `docs-sura` em vez de copiá-la.
- Cite requisitos, regras, features, Tasks e ADRs pelos identificadores do `docs-sura` (`RF-AUTH-01`, `RN-AUTH-12`, `FEAT-AUTH-001`, `TASK-AUTH-024`, `ADR-005`) em código, testes, commits e pull requests.
- Se uma fonte faltar, for ambígua ou entrar em conflito com outra, não invente nem escolha silenciosamente: registre a pendência no pull request e avise quem pediu.
- Escreva em português do Brasil: textos da interface, comentários, documentação, mensagens de commit e descrições de pull request.

## Branches e pull requests

- A branch base de desenvolvimento é a `dev`. A `main` é reservada para produção.
- Use o nome de branch indicado na tarefa do ClickUp ou na Task. Pela governança do `docs-sura`, quem cria a branch é o responsável pela tarefa; o agente só cria uma branch quando isso for pedido explicitamente.
- Quando a entrega concluir uma Task, a Task concluída vai para o `docs-sura` em um pull request irmão, com o mesmo nome de branch e criado a partir da `main` do `docs-sura`. Cada pull request traz o link do outro, e o pull request de código recebe merge primeiro, conforme a [seção 7 do Guia de execução de tasks](https://github.com/SURA-Team/docs-sura/blob/main/docs/00-governanca/guia-de-execucao-de-tasks.md#7-etapa-3--execução-em-repositório-externo).
- O agente não faz merge.

## Documentação deste repositório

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

```bash
npm test
npm run lint
npx tsc --noEmit
```

As lacunas conhecidas dessas verificações estão no [`README.md`](README.md#qualidade-e-validação). Não declare uma verificação como aprovada sem executá-la.
