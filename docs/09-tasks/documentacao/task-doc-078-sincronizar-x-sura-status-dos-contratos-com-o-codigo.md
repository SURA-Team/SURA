---
tipo: task
status: aprovado
identificador: TASK-DOC-078
execucao: concluida
modulo:
  - estrutura-organizacional
  - usuarios
area: documentacao
atualizado_em: 2026-11-11
aprovado_por: Henrique Gravi
aprovado_em: 2026-11-11
tags:
  - tipo/task
  - status/aprovado
  - execucao/concluida
  - area/documentacao
  - modulo/estrutura-organizacional
  - modulo/usuarios
---

# TASK-DOC-078 — Sincronizar o `x-sura-status` dos contratos com o código

## Objetivo

Atualizar o `x-sura-status` de cada operação dos contratos de Estrutura Organizacional e de Usuários para o estado real no `SURA` (`origin/dev`), e listar as operações do contrato que ainda não existem no código.

## Contexto

Categoria: documentação. Módulos: Estrutura Organizacional e Usuários. Origem: levantamento de impactos da revisão de telas de 2026-10-28.

- Nos contratos de Estrutura Organizacional e de Usuários, a maioria das operações está `APROVADO_NAO_IMPLEMENTADO` (65 ocorrências nos quatro contratos em `origin/main`), embora muitas já estejam implementadas. Exemplo: `transferUser`, implementada na [TASK-USER-017](../../../docs/09-tasks/backend/task-user-017-transferir-usuario.md), já concluída.
- Ao mesmo tempo, há operações no contrato que não existem no código: `listPropertyLinkedUsers`, `updateJobTitleParent`, `updateMyProfile`, o CRUD de perfis e `/users/{id}/roles`.
- Os valores de `x-sura-status` estão definidos no [README dos contratos OpenAPI](../../../docs/04-contratos/openapi/README.md) (status: em revisão).

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-078-x-sura-status-dos-contratos`
- **Branch base:** `main`
- **Responsável:** Henrique Gravi

## Escopo

- Conferir cada operação do [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) e do [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml) contra as rotas do `org-api` e do `users-api` em `SURA-Team/SURA`, `origin/dev`;
- atualizar o `x-sura-status` de cada operação para o estado encontrado, com os valores do README dos contratos OpenAPI;
- produzir a lista das operações do contrato que não existem no código e entregá-la às TASK-ORG-056, TASK-ORG-057 e TASK-USER-032.

## Fora do escopo

- Implementar as operações faltantes, nas TASK-ORG-056, TASK-ORG-057 e TASK-USER-032;
- alterar o comportamento descrito das operações;
- os contratos de Autenticação e de Arquivos.

## Regras e referências

- [README dos contratos OpenAPI](../../../docs/04-contratos/openapi/README.md) (status: em revisão), valores de `x-sura-status`;
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml);
- [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml);
- [Fluxo de alteração do acervo](../../../docs/00-governanca/fluxo-de-alteracao-do-acervo.md).

## Dependências

- Nenhuma decisão pendente; pode começar já;
- a lista produzida alimenta as TASK-ORG-056, TASK-ORG-057 e TASK-USER-032.

## Critérios de aceite

- [x] Cada operação dos contratos de Estrutura Organizacional e de Usuários tem `x-sura-status` igual ao estado da rota correspondente em `SURA/origin/dev`, com o commit conferido citado na descrição do pull request.
- [x] Os dois arquivos passam na validação OpenAPI usada no repositório.
- [x] A lista das operações do contrato que não existem no código está na descrição do pull request e foi entregue às TASK-ORG-056, TASK-ORG-057 e TASK-USER-032.
- [x] A alteração segue o Fluxo de alteração do acervo e está submetida ao autor de cada contrato para aprovação.

## Resultado

Conferência feita em `SURA-Team/SURA`, `origin/dev`, no commit `fb3cb02`, de 2026-11-10. A primeira conferência, no commit `4df2e15`, foi refeita depois do merge da TASK-ORG-057 (SURA-Team/SURA#117), que levou `listJobTitles`, `getJobTitle`, `inactivateJobTitle` e `updateJobTitleParent` para `IMPLEMENTADO`. O `users-api` não mudou entre os dois commits.

| Contrato | Operações | `IMPLEMENTADO` | `AJUSTE_APROVADO` | `APROVADO_NAO_IMPLEMENTADO` |
| --- | ---: | ---: | ---: | ---: |
| Estrutura Organizacional | 31 | 26 | 4 | 1 |
| Usuários | 32 | 24 | 2 | 6 |

`AJUSTE_APROVADO` marca a rota que existe, mas que uma Task aprovada e ainda não mergeada ajusta ao contrato: `listProperties`, `getProperty` e `updateProperty` (TASK-ORG-056), `exportSectorsReport` (TASK-ORG-062), `getUser` e `inactivateUser` (TASK-USER-032).

Operações do contrato que não existem no código:

| Operação | Task que a implementa |
| --- | --- |
| `listPropertyLinkedUsers` | TASK-ORG-056 |
| `updateMyProfile`, `createRole`, `updateRole`, `deleteRole`, `getUserRoles` e `replaceUserRoles` | TASK-USER-032 |

`updateJobTitleParent`, que constava da lista no commit `4df2e15`, foi implementada pela TASK-ORG-057.

Os dois rascunhos passam em `npx @redocly/cli@1 lint`, com a configuração do `redocly.yaml`, sem erros nem avisos (2026-11-11, commit `e77e393`).

A lista está na descrição do [SURA-Team/docs-sura#234](https://github.com/SURA-Team/docs-sura/pull/234). Ela foi entregue à TASK-USER-032 em 2026-11-11, em comentário no [SURA-Team/docs-sura#227](https://github.com/SURA-Team/docs-sura/pull/227#issuecomment-6795457893), e à TASK-ORG-056 pelo SURA-Team/docs-sura#235, que parte deste pull request. A TASK-ORG-057 já foi concluída com `updateJobTitleParent`.

## Pendências

Nenhuma pendência identificada.
