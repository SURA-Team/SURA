---
tipo: task
status: rascunho
identificador: TASK-DOC-078
modulo:
  - estrutura-organizacional
  - usuarios
area: documentacao
atualizado_em: 2026-10-28
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-28
tags:
  - tipo/task
  - status/rascunho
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
- **Responsável:** PENDENTE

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

- [ ] Cada operação dos contratos de Estrutura Organizacional e de Usuários tem `x-sura-status` igual ao estado da rota correspondente em `SURA/origin/dev`, com o commit conferido citado na descrição do pull request.
- [ ] Os dois arquivos passam na validação OpenAPI usada no repositório.
- [ ] A lista das operações do contrato que não existem no código está na descrição do pull request e foi entregue às TASK-ORG-056, TASK-ORG-057 e TASK-USER-032.
- [ ] A alteração segue o Fluxo de alteração do acervo e está submetida ao autor de cada contrato para aprovação.

## Pendências

Nenhuma pendência identificada.
