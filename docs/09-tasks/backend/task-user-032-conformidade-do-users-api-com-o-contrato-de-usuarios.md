---
tipo: task
status: aprovado
identificador: TASK-USER-032
modulo: usuarios
area: backend
execucao: concluida
atualizado_em: 2026-10-29
aprovado_por: João Emanuel Danielski
aprovado_em: 2026-10-29
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/usuarios
  - execucao/concluida
---

# TASK-USER-032 — Adequar o users-api ao contrato de Usuários

## Objetivo

Implementar no `users-api` as operações e as regras que o contrato aprovado de Usuários já define e que ainda não existem na `dev`: edição do próprio perfil, cadastro, edição e exclusão de perfis, consulta e substituição dos perfis de um usuário, bloqueio do último responsável de propriedade e devolução dos dados pessoais a quem tem `users.personalData.read`.

## Contexto

Categoria: backend. Módulo: Usuários. Origem: levantamento de impactos da revisão de telas de 2026-10-28, a partir do relatório do backend.

Na `dev` do `SURA`, em 2026-10-28:

- não existem as rotas de `updateMyProfile` (`PATCH /users/me`), `createRole` (`POST /roles`), `updateRole` (`PUT /roles/{code}`), `deleteRole` (`DELETE /roles/{code}`), `getUserRoles` (`GET /users/{id}/roles`) e `replaceUserRoles` (`PUT /users/{id}/roles`). Estão implementadas `listRoles`, `getRole`, `replaceRolePermissions`, `getJobTitleRoles` e `replaceJobTitleRoles`;
- `inactivateUser` não recusa com `USER_IS_LAST_PROPERTY_MANAGER`: o código não aparece no serviço;
- `_present_user` (`api/routes.py:698-736`) nunca devolve `cpf` nem `address`: o comentário registra que `users.personalData.read` "ainda não é avaliada".

O contrato não precisa de decisão para esses pontos, salvo as pendências próprias de `updateMyProfile` (ver Pendências).

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/users-api`
- **Branch de trabalho:** `backend/task-user-032-conformidade-do-users-api-com-o-contrato-de-usuarios`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

- `updateMyProfile`, com corpo `ProfileUpdateInput` e resposta `UserEnvelope`: altera só os campos enviados entre os que o contrato lista; exige a situação `active` (`USER_INVALID_STATE` em `registration_pending`); recusa nome, sobrenome, CPF, e-mail, vínculo e admissão como campos desconhecidos; auditoria com valor anterior e novo, sem CPF ou endereço em texto claro;
- `createRole` (`RoleInput`, 201, `ROLE_ALREADY_EXISTS`), `updateRole` (`RoleUpdateInput`, só nome e descrição) e `deleteRole` (204, `ROLE_IN_USE` com `details.jobTitlesCount` e `details.usersCount`, `ROLE_IS_PROTECTED` para o `admin`), cada um com auditoria;
- `getUserRoles` (`UserRolesEnvelope`) e `replaceUserRoles` (`RoleCodesInput`): `users.adminRole.assign` para incluir ou retirar o `admin`, `USER_ADMIN_MINIMUM`, `USER_WITHOUT_ROLES`, `USER_INVALID_STATE`, perfil inexistente com `VALIDATION_ERROR` e `details.field` igual a `roles`, invalidação do cache de autorização do usuário na Auth API antes de responder (503 `SERVICE_UNAVAILABLE` sem ela, e nada muda) e auditoria por perfil incluído ou retirado;
- `inactivateUser` recusa com HTTP 409 `USER_IS_LAST_PROPERTY_MANAGER` e `details.propertyIds` a inativação que deixaria uma propriedade sem responsável ativo, sem alterar a situação e sem pedir revogação à Auth API;
- `getUser` devolve `cpf`, `address` e `documentFileIds` a quem tem `users.personalData.read` e os omite (com `documentFileIds` vazio) para os demais, conforme o schema `User`.

## Fora do escopo

- A edição de outro usuário e a reativação, na TASK-USER-031;
- os dados opcionais e os documentos de `updateMyProfile` ainda pendentes no contrato;
- a atualização de `x-sura-status` no contrato, na TASK-DOC-078;
- as telas do aplicativo.

## Regras e referências

- [Contrato OpenAPI — Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), operações `updateMyProfile`, `createRole`, `updateRole`, `deleteRole`, `getUserRoles`, `replaceUserRoles`, `inactivateUser` e `getUser` e schemas `ProfileUpdateInput`, `RoleInput`, `RoleUpdateInput`, `RoleCodesInput`, `UserRolesEnvelope` e `User`;
- [FEAT-USER-014 — Dados do próprio perfil](../../../docs/03-modulos/usuarios/features/feat-user-014-dados-do-proprio-perfil.md), [FEAT-USER-009 — Gestão de perfis de acesso](../../../docs/03-modulos/usuarios/features/feat-user-009-gestao-de-perfis.md), [FEAT-USER-011 — Vínculo de perfil ao usuário](../../../docs/03-modulos/usuarios/features/feat-user-011-vinculo-de-perfil-ao-usuario.md), [FEAT-USER-006 — Inativação de usuário com motivo e lista restritiva](../../../docs/03-modulos/usuarios/features/feat-user-006-inativacao-de-usuario.md) e [FEAT-USER-004 — Consulta e edição de usuários](../../../docs/03-modulos/usuarios/features/feat-user-004-consulta-e-edicao-de-usuarios.md);
- `RN-USER-85`, nas [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão);
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md) e [ADR-007 — Modelo de autorização](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- [ADR-008 — Retenção e integridade da auditoria](../../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md).

## Requisitos técnicos

- Respostas no envelope do contrato;
- campo desconhecido recusado com HTTP 400 e `VALIDATION_ERROR` (ADR-011);
- auditoria de cada alteração (ADR-008);
- testes de contrato de cada operação nova ou alterada.

## Dependências

- **Relacionada:** TASK-DOC-078, que sincroniza `x-sura-status` e lista as operações não implementadas.
- **Destrava** a verificação contra a API real de:
  - [TASK-USER-026](../../../docs/09-tasks/frontend/task-user-026-atualizar-o-detalhe-do-usuario.md) (dados pessoais no detalhe);
  - [TASK-USER-028](../../../docs/09-tasks/frontend/task-user-028-atualizar-a-inativacao-do-usuario.md) (último responsável);
  - [TASK-USER-029](../../../docs/09-tasks/frontend/task-user-029-atualizar-o-autocadastro-no-primeiro-acesso.md).

## Critérios de aceite

- [x] `PATCH /users/me` de usuário `active` altera só os campos enviados e devolve o `UserEnvelope`; em `registration_pending`, retorna HTTP 409 com `USER_INVALID_STATE`; com `cpf` ou `email` no corpo, retorna HTTP 400 com `VALIDATION_ERROR`.
- [x] `POST /roles` cria o perfil sem permissões e devolve HTTP 201; código repetido retorna HTTP 409 com `ROLE_ALREADY_EXISTS`.
- [x] `PUT /roles/{code}` altera nome e descrição sem mudar o código.
- [x] `DELETE /roles/{code}` de perfil sem uso devolve HTTP 204; perfil vinculado a cargo ou usuário retorna HTTP 409 com `ROLE_IN_USE` e as contagens; o `admin` retorna HTTP 409 com `ROLE_IS_PROTECTED`.
- [x] `GET /users/{id}/roles` devolve os perfis do usuário.
- [x] `PUT /users/{id}/roles` substitui os perfis e invalida o cache de autorização antes de responder; lista vazia retorna `USER_WITHOUT_ROLES`; retirar o `admin` deixando menos de dois administradores ativos retorna `USER_ADMIN_MINIMUM`; incluir ou retirar o `admin` sem `users.adminRole.assign` retorna HTTP 403; com a Auth API indisponível, HTTP 503 e nada muda.
- [ ] Inativar o último responsável ativo de uma propriedade retorna HTTP 409 com `USER_IS_LAST_PROPERTY_MANAGER` e `details.propertyIds`, sem alterar a situação.
- [x] Com `users.personalData.read`, `getUser` devolve `cpf` e `address`; sem ela, os campos não existem no objeto e `documentFileIds` vem vazio.
- [x] Cada alteração gera evento de auditoria, sem CPF ou endereço em texto claro.
- [ ] Os testes de contrato cobrem os casos acima.

## Pendências

> **PENDENTE:** `updateMyProfile` traz em `x-sura-pendencia` a lista de dados opcionais além da data de nascimento e a lista, os tipos e o tamanho dos documentos aceitos (INV-001). Esses campos ficam fora desta Task até serem definidos no contrato.

> **PENDENTE:** o levantamento aponta que a inclusão de permissões no catálogo não invalida o cache do `admin`. O contrato de `registerPermissionCatalog` só exige a invalidação quando uma permissão é descontinuada. Exigir a invalidação também na inclusão depende de decisão registrada no contrato de Usuários; documento de destino: TASK-DOC-078 ou Task de documentação a definir.

> **PENDENTE:** o bloqueio do último responsável de propriedade em `inactivateUser` (`USER_IS_LAST_PROPERTY_MANAGER`, `RN-USER-85`) não foi implementado nesta entrega. A responsabilidade por propriedade pertence à Estrutura Organizacional, e o contrato dela não expõe hoje uma operação que diga em quais propriedades um usuário é responsável nem quem são os responsáveis ativos de uma propriedade (`listProperties` não filtra por `managerId`), então o Serviço de Usuários não tem como fazer a checagem — a mesma lacuna observada na TASK-USER-002 e na TASK-USER-006. Depende de a Estrutura Organizacional expor essa consulta (Task a definir no `org-api`/contrato de Estrutura). Decisão de João Emanuel Danielski, 2026-10-29. Os critérios de aceite do último responsável e da cobertura de testes correspondente ficam, por isso, pendentes.
