---
tipo: task
status: aprovado
identificador: TASK-USER-014
modulo: usuarios
area: backend
execucao: concluida
atualizado_em: 2026-10-23
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-23
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/usuarios
  - execucao/concluida
---

# TASK-USER-014 — Registrar o catálogo de permissões de Usuários

## Objetivo

Registrar no próprio Serviço de Usuários o catálogo das permissões `users.*`, para que o perfil `admin` passe a recebê-las e as operações de Usuários deixem de recusar o administrador com `FORBIDDEN`.

## Contexto

Categoria: backend. Módulo: Usuários.

Pelo [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md), o `admin` recebe todas as permissões **registradas**, e cada serviço registra o próprio catálogo em `registerPermissionCatalog`. A [TASK-USER-004](../../09-tasks/backend/task-user-004-manter-perfis-e-expor-a-auth-api.md) entregou o registro e deixou fora do escopo "o registro do catálogo de permissões dentro de cada serviço de domínio, que pertence a cada serviço". A [TASK-ORG-020](../../09-tasks/backend/task-org-020-opcoes-do-formulario-e-responsaveis-de-propriedade.md) fez isso para Estrutura Organizacional (`org-api-catalogo`).

Na `dev` do `SURA`, em 2026-10-23, nenhuma permissão `users.*` é registrada: a migration cria só o perfil `admin` (`20261018_user004a_create_roles_and_permissions.py`), e a carga local não registra catálogo. Em `getUserAuthorization`, o `admin` recebe só as `structures.*`. Com os serviços reais ligados (TASK-INFRA-019), o `users-api` recusa o administrador em `listUsers`, `inviteUser`, `getJobTitleRoles` e `replaceJobTitleRoles`, o que bloqueia o cadastro de cargo e o convite.

O [Contrato OpenAPI — Usuários](../../04-contratos/openapi/usuarios.openapi.yaml) lista, na descrição e no `x-sura-permissao` das operações, estas permissões: `users.users.read`, `users.users.inactivate`, `users.users.transfer`, `users.invitations.create`, `users.personalData.read`, `users.links.read`, `users.roles.read`, `users.roles.create`, `users.roles.update`, `users.roles.delete`, `users.jobTitleRoles.update`, `users.userRoles.update` e `users.adminRole.assign`.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/users-api`
- **Branch de trabalho:** `backend/task-user-014-registrar-catalogo-de-permissoes-de-usuarios`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

- Declarar no `users-api` o catálogo `users`, com código, descrição e escopos aceitos de cada permissão do contrato de Usuários;
- registrar esse catálogo por um comando de implantação idempotente, com o mesmo efeito de `registerPermissionCatalog` (`PUT /permission-catalogs/users`): inclusão, descontinuação das ausentes, invalidação do cache de autorização e evento de auditoria, como na TASK-USER-004;
- executar o comando na composição local depois das migrations, antes de o `users-api` atender;
- atualizar o `README.md` do `users-api` com o comando.

## Fora do escopo

- O catálogo de Arquivos, na [TASK-ARQ-006](task-arq-006-registrar-catalogo-de-permissoes-de-arquivos.md), e o da Auth API (`auth.audit.read`), que pertence à Auth API (ver Pendências);
- a avaliação de escopo nas operações de Usuários, que continuam exigindo a permissão sem escopo, como hoje (`require_unrestricted`);
- a gestão de perfis, na [TASK-USER-015](task-user-015-consultar-perfis-e-substituir-permissoes.md).

## Regras e referências

- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md), seções "Perfil `admin`" e "Registro do catálogo de permissões";
- [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- [Contrato OpenAPI — Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), descrição geral, operação `registerPermissionCatalog` e `x-sura-permissao` de cada operação;
- [TASK-ORG-020](../../09-tasks/backend/task-org-020-opcoes-do-formulario-e-responsaveis-de-propriedade.md), como referência do comando de registro do `org-api`.

## Requisitos técnicos

- Os escopos aceitos seguem o contrato: `users.invitations.create` e `users.users.transfer` aceitam `property` e `sector`; `users.adminRole.assign` não aceita escopo. As demais seguem a pendência abaixo;
- repetir o comando com o mesmo catálogo não duplica permissões, não descontinua nenhuma e não chama a invalidação; a inclusão de permissões segue a pendência da invalidação, abaixo;
- o comando termina com código de saída diferente de zero quando o registro falha.

## Critérios de aceite

- [x] Depois do comando, `listPermissions` com `service=users`, ou a consulta direta ao banco enquanto a TASK-USER-015 não estiver na `dev`, devolve as 13 permissões `users.*` do contrato, com os escopos aceitos definidos.
- [x] Rodar o comando duas vezes com o mesmo catálogo não altera o catálogo e não chama a invalidação do cache.
- [x] Com o comando executado, `getUserAuthorization` do administrador local devolve as permissões `users.*`, sem escopo.
- [x] Com o comando executado e a TASK-INFRA-019 aplicada, o administrador local recebe HTTP 200 em `listUsers` e em `getJobTitleRoles` pelo ponto de entrada. (Ponto 4, composição da branch local `teste/ponto-4` (SURA#101–#111 juntos), pelo ponto de entrada, 2026-10-23: `admin@sura.local` recebeu `GET /api/v1/users` 200 e `GET /api/v1/job-title-roles/job-title-receptionist` 200, com o perfil `recepcao`; `GET /users` 200 também nos Pontos 1 a 3.)
- [x] Na composição local, o comando roda a cada subida, e uma falha aparece no log e no código de saída do serviço que o executa. (Subidas da composição nos Pontos 2 e 3, 2026-10-23: `users-api-catalogo` rodou em cada `up` e terminou com código 0; com banco inexistente, a imagem gravou o log `ERROR` com `reason` e saiu com código 1, como no SURA#103.)

## Pendências

> **PENDENTE:** definir os escopos aceitos de `users.users.read`, `users.users.inactivate`, `users.personalData.read`, `users.links.read`, `users.roles.*`, `users.jobTitleRoles.update` e `users.userRoles.update`. O contrato não os informa. Proposta, a confirmar: registrar sem escopo (`allowedScopes: []`), como o `org-api` fez na TASK-ORG-020, porque o `users-api` exige hoje a permissão sem escopo.

> **PENDENTE:** a Auth API declara `auth.audit.read` (contrato de Usuários, descrição geral) e também não registra o próprio catálogo. Criar a Task da Auth API, se a consulta da auditoria precisar dessa permissão.

> **PENDENTE — invalidação ao incluir permissões:** o `admin` recebe todas as permissões registradas, mas o [ADR-030](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md), seção "Invalidação do cache de autorização", e a operação `registerPermissionCatalog` só invalidam o cache quando o registro **descontinua** uma permissão. A entrada do cache não expira. No teste de 2026-10-22, depois de registrar os catálogos `users` e `files`, o administrador só recebeu as permissões novas quando a chave do cache foi apagada à mão. Proposta, a confirmar: o registro que **inclui** permissões invalida o cache dos usuários com o `admin`. A mudança exige revisar o ADR-030 e o contrato de Usuários antes da implementação. Sem ela, numa base em que o administrador já tem cache, os critérios que dependem das permissões `users.*` só passam depois de invalidar o cache manualmente.
