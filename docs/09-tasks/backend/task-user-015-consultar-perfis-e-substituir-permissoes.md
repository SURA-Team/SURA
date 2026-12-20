---
tipo: task
status: aprovado
identificador: TASK-USER-015
modulo: usuarios
area: backend
atualizado_em: 2026-10-23
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-23
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/usuarios
  - execucao/concluida
execucao: concluida
---

# TASK-USER-015 — Consultar perfis e substituir as permissões do perfil

## Objetivo

Implementar no Serviço de Usuários as quatro operações de perfis que o aplicativo já chama — `listRoles`, `getRole`, `listPermissions` e `replaceRolePermissions` —, para que o cadastro de cargo carregue os perfis e a tela de Vínculos consulte e altere as permissões de um perfil sem os mocks.

## Contexto

Categoria: backend. Módulo: Usuários.

A [TASK-USER-010](../../09-tasks/backend/task-user-010-manter-perfis-do-cargo.md) implementou os perfis do cargo e registrou como pendência: "criar a Task da gestão de perfis (`listRoles`, `createRole`, `getRole`, `updateRole`, `deleteRole`, `replaceRolePermissions` e `listPermissions`, todas `APROVADO_NAO_IMPLEMENTADO` no contrato)". Essa Task não foi criada.

O aplicativo, na `dev` do `sura-app` em 2026-10-23, chama `listRoles` no cadastro de cargo (`src/app/job-titles/new.jsx`) e `getRole`, `listPermissions` e `replaceRolePermissions` em Vínculos (TASK-ORG-018). O `users-api` não tem nenhuma dessas rotas. No teste manual de 2026-10-22, o cadastro de cargo parou em "Não foi possível carregar o cadastro — Verifique sua conexão", porque `listRoles` não respondeu.

Esta Task fica restrita às operações que o aplicativo já consome. O cadastro, a edição e a exclusão de perfil ficam em Pendências.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/users-api`
- **Branch de trabalho:** `backend/task-user-015-consultar-perfis-e-substituir-permissoes`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

- `listRoles` (`GET /roles`), protegida por `users.roles.read`: perfis cadastrados, inclusive o `admin`, ordenados por `name`, paginados pelos parâmetros `page` e `pageSize` do contrato;
- `getRole` (`GET /roles/{code}`), protegida por `users.roles.read`: o perfil com as permissões vinculadas; para o `admin`, `permissions` vazio e `protected: true`; perfil inexistente devolve HTTP 404 com `ROLE_NOT_FOUND`;
- `listPermissions` (`GET /permissions`), protegida por `users.roles.read`: o catálogo registrado, com `service`, `description`, `allowedScopes` e `status`, ordenado por `code`, com os filtros `service` e `includeDiscontinued`;
- `replaceRolePermissions` (`PUT /roles/{code}/permissions`), protegida por `users.roles.update`: substitui a lista completa, com as validações, a recusa do `admin` com `ROLE_IS_PROTECTED`, a invalidação do cache de autorização dos usuários com o perfil e o evento de auditoria descritos no contrato.

## Fora do escopo

- `createRole`, `updateRole` e `deleteRole` (ver Pendências);
- `getUserRoles` e `replaceUserRoles`, da FEAT-USER-011;
- o registro do catálogo `users`, na [TASK-USER-014](task-user-014-registrar-catalogo-de-permissoes-de-usuarios.md);
- telas do aplicativo, já entregues pela TASK-ORG-013 e pela TASK-ORG-018.

## Regras e referências

- [Contrato OpenAPI — Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), operações `listRoles`, `getRole`, `listPermissions` e `replaceRolePermissions`, e respostas `RoleNotFound` e `RoleIsProtected`;
- [Contrato OpenAPI — Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), operação `invalidateAuthorizationCache`, com `userIds`;
- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- [FEAT-USER-009 — Gestão de perfis](../../03-modulos/usuarios/features/feat-user-009-gestao-de-perfis.md) e [FEAT-USER-010 — Vínculo de permissões ao perfil](../../03-modulos/usuarios/features/feat-user-010-vinculo-de-permissoes-ao-perfil.md);
- [TASK-USER-004](../../09-tasks/backend/task-user-004-manter-perfis-e-expor-a-auth-api.md), que criou as tabelas de perfis e permissões.

## Requisitos técnicos

- Usar as tabelas de perfis, permissões e vínculos criadas pela TASK-USER-004, sem nova fonte de dados;
- em `replaceRolePermissions`, validar o corpo antes de chamar a Auth API e só gravar depois da confirmação da invalidação; com a Auth API indisponível, responder HTTP 503 com `SERVICE_UNAVAILABLE` sem alterar o perfil;
- respostas no envelope e em camelCase, conforme os ADR-010 e ADR-011.

## Critérios de aceite

- [x] `GET /roles` com `users.roles.read` devolve os perfis ordenados por `name`, com o `admin` marcado `protected: true`, e `pagination` coerente com `page` e `pageSize`.
- [x] `GET /roles` sem `users.roles.read` retorna HTTP 403 com `FORBIDDEN`.
- [x] `GET /roles/admin` devolve `permissions` vazio e `protected: true`; `GET /roles/inexistente` retorna HTTP 404 com `ROLE_NOT_FOUND`.
- [x] `GET /permissions` devolve só as permissões ativas, ordenadas por `code`; com `includeDiscontinued=true`, inclui as descontinuadas; com `service=structures`, só as de Estrutura Organizacional.
- [x] `PUT /roles/recepcao/permissions` com uma lista válida substitui as permissões, devolve o perfil atualizado, invalida o cache dos usuários com o perfil e gera evento de auditoria.
- [x] `PUT /roles/{code}/permissions` com código fora do catálogo, código descontinuado, código repetido, escopo fora de `allowedScopes` ou `users.adminRole.assign` retorna HTTP 400 com `VALIDATION_ERROR` e o código recusado em `details.field`, sem alterar o perfil.
- [x] `PUT /roles/admin/permissions` retorna HTTP 409 com `ROLE_IS_PROTECTED`.
- [x] Com a Auth API indisponível, `PUT /roles/{code}/permissions` retorna HTTP 503 com `SERVICE_UNAVAILABLE`, e as permissões do perfil não mudam.
- [x] Com a TASK-INFRA-019 e a TASK-USER-014 aplicadas, o cadastro de cargo no aplicativo, sem mocks, lista os perfis da carga local. (Ponto 2 do teste no aparelho, 2026-10-23: Galaxy S24 pelo Expo Go listou Cozinha, Gerente de propriedade e Recepção; `GET /roles` 200 pelo gateway.)

## Pendências

> **PENDENTE:** criar a Task de `createRole`, `updateRole` e `deleteRole`. Sem elas, fora do ambiente local o único perfil é o `admin`, que não pode ser vinculado a cargo, e nenhum cargo pode receber perfil. A especificação de UX/UI de Vínculos prevê "+ Adicionar perfil".

> **PENDENTE:** o `users-api` invalida hoje todo o cache (`invalidate_all`). Confirmar se esta Task passa a invalidar só os `userIds` com o perfil, como o contrato descreve, ou se mantém a invalidação total.
