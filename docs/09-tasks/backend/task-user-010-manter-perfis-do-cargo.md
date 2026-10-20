---
tipo: task
status: aprovado
identificador: TASK-USER-010
execucao:
modulo: usuarios
area: backend
atualizado_em: 2026-10-19
aprovado_por: João Emanuel Danielski
aprovado_em: 2026-10-20
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/usuarios
---

# TASK-USER-010 — Manter os perfis do cargo

## Objetivo

Implementar no Serviço de Usuários a consulta e a substituição dos perfis de um cargo (`getJobTitleRoles` e `replaceJobTitleRoles`), que servem de modelo para o convite: o convidado recebe uma cópia dos perfis do cargo, conforme o ADR-030.

## Contexto

Categoria: backend. Módulo: Usuários.

O [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md) mantém no Serviço de Usuários os perfis de cada cargo, como um modelo. O convite copia esses perfis para o convidado, e mudar os perfis do cargo depois não altera quem já o ocupa. O [Contrato OpenAPI — Usuários](../../04-contratos/openapi/usuarios.openapi.yaml) já descreve as duas operações em `/job-title-roles/{jobTitleId}`, com `x-sura-status: APROVADO_NAO_IMPLEMENTADO`.

A [TASK-USER-005 — Implementar o convite de funcionário com vínculo oficial](task-user-005-implementar-cadastro-de-usuario.md) depende desta Task. Sem os perfis do cargo, todo convite é recusado com `JOB_TITLE_WITHOUT_ROLES`, porque o convidado não conseguiria autenticar (`RN-AUTH-12`). Esse código vem do contrato de Usuários, na descrição de `inviteUser` e na resposta `InvitationConflict`, e do ADR-030, que lista a TASK-USER-005 entre os documentos que precisam incorporar o caso do cargo sem perfil. A USER-005 foi atualizada com esse caso no docs-sura#114.

A gestão dos perfis (`listRoles`, `createRole`, `replaceRolePermissions` e as demais operações de `/roles`) também não tem Task. Hoje o único perfil do banco é o `admin`, que não pode ser vinculado a cargo. Por decisão de João Emanuel Danielski em 2026-10-18, esta Task fica restrita aos perfis do cargo, e a carga do ambiente local cria perfis fictícios para o fluxo funcionar ali. A gestão dos perfis fica registrada em Pendências.

O cargo pertence a Estrutura Organizacional. A substituição valida o cargo pela operação `getJobTitle` do [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), já implementada no `org-api`.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/users-api`
- **Branch de trabalho:** `backend/task-user-010-manter-perfis-do-cargo`
- **Branch base:** `dev`
- **Responsável:** João Emanuel Danielski

## Escopo

- Persistir os perfis de cada cargo no banco do Serviço de Usuários;
- implementar `getJobTitleRoles` (`GET /job-title-roles/{jobTitleId}`), protegida por `users.roles.read`, que devolve os perfis do cargo com código e nome. Cargo sem perfil ou desconhecido devolve lista vazia, sem erro e sem consultar Estrutura Organizacional;
- implementar `replaceJobTitleRoles` (`PUT /job-title-roles/{jobTitleId}`), protegida por `users.jobTitleRoles.update`, que substitui a lista completa de perfis do cargo;
- na substituição, recusar a lista vazia, o perfil repetido e o perfil inexistente com `VALIDATION_ERROR` e `details.field` igual a `roles`, e o `admin` com HTTP 409 e `ROLE_IS_PROTECTED`;
- na substituição, validar em Estrutura Organizacional que o cargo existe e está ativo, recusando o contrário com `VALIDATION_ERROR` e `details.field` igual a `jobTitleId`;
- responder HTTP 503 com `SERVICE_UNAVAILABLE` quando Estrutura Organizacional não responder, sem alterar nada;
- registrar evento de auditoria na substituição;
- criar na carga do ambiente local perfis fictícios e os perfis dos cargos usados nos dados fictícios.

## Fora do escopo

- A gestão dos perfis e das permissões de cada perfil (`/roles`, `/roles/{code}` e `/roles/{code}/permissions`), que não tem Task (ver Pendências);
- o uso dos perfis do cargo no convite, que fica na TASK-USER-005, e a sugestão na transferência;
- a tela de Vínculos → Cargos que chama a substituição.

## Regras e referências

- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) e [ADR-013 — Identidade e papéis na autenticação](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md);
- [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- [Contrato OpenAPI — Usuários](../../04-contratos/openapi/usuarios.openapi.yaml): `getJobTitleRoles`, `replaceJobTitleRoles`, `JobTitleRolesEnvelope`, `RoleCodesInput` e `RoleRef`;
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml): `getJobTitle`;
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-12`;
- [HLD geral do SURA, seção 5.4](../../02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços).

## Requisitos técnicos

- Os perfis do cargo vivem apenas no banco do Serviço de Usuários, conforme o ADR-001;
- a substituição não altera os perfis de quem já ocupa o cargo nem invalida o cache de autorização de ninguém, conforme o contrato;
- a consulta a Estrutura Organizacional usa timeout, retentativa só de leitura e circuit breaker, conforme a seção 5.4 do HLD, e repassa o identificador de correlação;
- a consulta a `getJobTitle` repassa o token de quem chama, como o `org-api` faz nas consultas ao Serviço de Usuários, porque a autenticação entre serviços está pendente. Como `getJobTitle` é uma operação voltada ao cliente, que exige `structures.jobTitles.read` e não tem `x-sura-consumidor`, quem tem `users.jobTitleRoles.update` sem `structures.jobTitles.read` cai no caso da segunda pendência;
- as respostas de erro seguem o ADR-011 e o catálogo do ADR-019, sem devolver o valor recebido.

## Dependências

Bloqueada por: nenhuma. O Serviço de Usuários, os perfis (TASK-USER-004) e o `getJobTitle` do `org-api` já existem.

Desbloqueia: [TASK-USER-005 — Implementar o convite de funcionário com vínculo oficial](task-user-005-implementar-cadastro-de-usuario.md), quanto à cópia dos perfis do cargo.

## Critérios de aceite

- [ ] `getJobTitleRoles` de um cargo com perfis devolve `jobTitleId` e os perfis com `code` e `name`.
- [ ] `getJobTitleRoles` de um cargo sem perfil ou desconhecido devolve lista vazia, sem erro.
- [ ] `replaceJobTitleRoles` com perfis existentes substitui a lista inteira, e a consulta seguinte devolve somente os perfis enviados.
- [ ] A substituição com lista vazia, perfil repetido ou perfil inexistente retorna HTTP 400 com `VALIDATION_ERROR` e `details.field` igual a `roles`, e nada muda.
- [ ] A substituição com o `admin` retorna HTTP 409 com `ROLE_IS_PROTECTED`, e nada muda.
- [ ] A substituição de cargo inexistente ou inativo em Estrutura Organizacional retorna HTTP 400 com `VALIDATION_ERROR` e `details.field` igual a `jobTitleId`, e nada muda.
- [ ] Com Estrutura Organizacional indisponível, a substituição retorna HTTP 503 com `SERVICE_UNAVAILABLE`, e nada muda.
- [ ] A substituição não altera os perfis de quem já ocupa o cargo.
- [ ] Sem `users.roles.read`, a consulta retorna HTTP 403 com `FORBIDDEN`; sem `users.jobTitleRoles.update`, a substituição retorna o mesmo HTTP 403. Nas duas, `details.requiredPermission` informa a permissão exigida (ADR-019).
- [ ] A substituição gera evento de auditoria com o cargo e os perfis.
- [ ] No ambiente local, a carga deixa perfis nos cargos usados nos dados fictícios.

## Pendências

> **PENDENTE:** criar a Task da gestão de perfis (`listRoles`, `createRole`, `getRole`, `updateRole`, `deleteRole`, `replaceRolePermissions` e `listPermissions`, todas `APROVADO_NAO_IMPLEMENTADO` no contrato). Sem ela, fora do ambiente local não há perfil a vincular ao cargo além do `admin`, que é recusado.

> **PENDENTE:** definir a resposta quando Estrutura Organizacional recusar a consulta do cargo com HTTP 401 ou 403, por exemplo quando quem chama não tem `structures.jobTitles.read`. Esta Task responde HTTP 503 com `SERVICE_UNAVAILABLE` nesse caso, sem alterar nada.
