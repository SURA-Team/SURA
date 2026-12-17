---
tipo: referencia
aliases:
  - Matriz de Permissões — Usuários
status: aprovado
modulo: usuarios
area: produto
atualizado_em: 2026-12-14
tags:
  - tipo/referencia
  - status/aprovado
  - modulo/usuarios
  - area/produto
---

# Matriz de Permissões — Usuários

**S.U.R.A. — Usuários**

## Finalidade

Mapear as permissões declaradas pelo Serviço de Usuários, o que cada uma autoriza e os escopos que aceita, para que seja possível saber, a partir do código de uma permissão, quais operações ela libera. A seção 5 registra os perfis que hoje possuem cada permissão.

As operações e as permissões são as do [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml). Em caso de divergência, vale o contrato. A matriz segue o modelo da [Matriz de Permissões — Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) e foi elaborada na [TASK-DOC-051 — Finalizar a Matriz de permissões da Estrutura Organizacional](../../09-tasks/documentacao/task-doc-051-finalizar-a-matriz-de-permissoes-da-estrutura-organizacional.md), por decisão do Tech Lead de 2026-10-28.

## 1. Como as permissões são concedidas

O servidor cria somente o perfil `admin` ao ser iniciado. Cabe ao administrador criar os demais perfis e atribuir a cada um as permissões correspondentes. Pode executar uma operação quem recebe a permissão que o contrato exige para ela, conforme o [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md).

Cada permissão concedida a um perfil é um par formado pelo código da permissão (`permission`) e por um escopo (`scope`):

- sem escopo, a permissão é irrestrita;
- com escopo, a permissão vale apenas dentro dele. O vocabulário é fechado: `self`, `team`, `sector`, `property` e `managementChain`;
- o escopo só pode ser um dos que a permissão aceita no catálogo (`allowedScopes`). "Nenhum" indica que a permissão só pode ser concedida sem escopo.

Conforme o [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md), seções "Convite" e "Transferência e inativação":

- **convite e cargo de destino da transferência:** com escopo `property` ou `sector`, só alcançam cargos inferiores ao de quem executa, na árvore de cargos de Estrutura Organizacional, dentro da própria propriedade ou do próprio setor. Sem escopo, alcançam qualquer cargo, em qualquer propriedade e setor;
- **transferência e inativação:** valem duas travas, mesmo para a permissão sem escopo. O cargo atual do usuário transferido ou inativado precisa ser inferior ao cargo de quem executa, e quem tem o `admin` está isento desta trava. Quem não tem vínculo oficial e não tem o `admin` não transfere nem inativa. Um usuário com o `admin` só é transferido ou inativado por quem também tem o `admin`, respeitando o mínimo de dois administradores.

A regra de avaliação do escopo no backend e no aplicativo está na [seção “Avaliação do escopo nas operações” do ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md#avaliação-do-escopo-nas-operações).

O `admin` recebe implicitamente todas as permissões registradas, sem escopo, exceto as que o catálogo marca como fora do acesso implícito, como `files.folders.readAll` ([ADR-054](../../02-arquitetura/adrs/ADR-054-modelo-de-acesso-as-pastas-de-arquivos.md)), e as permissões dele não são editáveis (ADR-030).

> **Recorte do MVP:** por decisão do Tech Lead de 2026-10-22, registrada na seção "Recorte do MVP para perfis" da [TASK-ORG-018 — Implementar as telas de Vínculos](../../09-tasks/frontend/task-org-018-telas-de-vinculos.md), o único perfil do MVP é o `admin`.

## 2. Permissões de colaboradores, vínculos e convites

| Permissão | O que permite | Operações | Escopos aceitos |
| --- | --- | --- | --- |
| `users.users.read` | Listar, buscar e consultar usuários. | `listUsers` e `getUser` | `property` e `sector` |
| `users.personalData.read` | Ver CPF, e-mail, telefone, endereço e documentos de outros usuários, e buscar usuários pelo e-mail. Sem ela, nas respostas de `listUsers` e `getUser`, o CPF, o e-mail e o telefone vêm mascarados, e o endereço e os documentos são omitidos, conforme o [ADR-055 — Mascaramento de dados pessoais em Usuários](../../02-arquitetura/adrs/ADR-055-mascaramento-de-dados-pessoais-em-usuarios.md). | Nenhuma própria. Complementa `listUsers` e `getUser` | Nenhum |
| `users.links.read` | Listar os vínculos dos colaboradores de uma propriedade, contar os colaboradores por propriedade e por setor e listar os cargos de quem tem vínculo oficial em cada propriedade. | `listPropertyUserLinks`, `countPropertyUserLinks`, `countSectorUserLinks` e `listPropertyJobTitles` | `property` |
| `users.invitations.create` | Convidar funcionário e consultar, reenviar e cancelar os convites enviados pela própria pessoa. O escopo trava os campos do vínculo no convite. | `inviteUser`, `listInvitations`, `resendInvitation` e `cancelInvitation` | `property` e `sector` |
| `users.users.transfer` | Transferir o usuário de propriedade ou de setor, respeitando as travas de cargo inferior e de `admin` da seção 1. | `transferUser` | `property` e `sector` |
| `users.users.inactivate` | Inativar o usuário e encerrar o vínculo organizacional dele, respeitando as travas de cargo inferior e de `admin` da seção 1. | `inactivateUser` | Nenhum |
| `users.users.reactivate` | Reativar o usuário inativo com um novo vínculo oficial, para qualquer cargo, em qualquer propriedade e setor, conforme o [ADR-056 — Reativação de usuário](../../02-arquitetura/adrs/ADR-056-reativacao-de-usuario.md). | `reactivateUser` (SPEC-016) | Nenhum |

Com escopo, `users.users.read` só alcança os usuários da propriedade ou do setor de quem a recebe, e `users.links.read`, os vínculos e as contagens da propriedade de quem a recebe. `users.personalData.read` não aceita escopo: quem a recebe vê os dados pessoais de todos os usuários que consegue consultar.

## 3. Permissões de perfis

| Permissão | O que permite | Operações | Escopos aceitos |
| --- | --- | --- | --- |
| `users.roles.read` | Consultar perfis, o catálogo de permissões, os perfis de um cargo e os perfis de um usuário. | `listRoles`, `getRole`, `listPermissions`, `getJobTitleRoles` e `getUserRoles` | Nenhum |
| `users.roles.create` | Cadastrar perfil. | `createRole` | Nenhum |
| `users.roles.update` | Editar um perfil e substituir as permissões dele. | `updateRole` e `replaceRolePermissions` | Nenhum |
| `users.roles.delete` | Excluir perfil. | `deleteRole` | Nenhum |
| `users.jobTitleRoles.update` | Substituir os perfis de um cargo. | `replaceJobTitleRoles` | Nenhum |
| `users.userRoles.update` | Substituir os perfis atribuídos diretamente a um usuário. | `replaceUserRoles` | Nenhum |
| `users.adminRole.assign` | Incluir ou retirar o perfil `admin` de um usuário, junto com `users.userRoles.update`. Reservada ao `admin`: não pode ser vinculada a outro perfil. | Exigida em `replaceUserRoles` quando a alteração inclui ou retira o `admin` | Nenhum |

Perfis valem para todo o sistema, e por isso nenhuma permissão de perfis aceita escopo.

## 4. Operações sem permissão de usuário

Estas operações não exigem permissão do catálogo:

- **Só autenticação:** `getMyProfile`, `updateMyProfile`, `completeMyRegistration` e `lookupAddressByPostalCode`, sobre os dados da própria pessoa.
- **Consumidores internos:** `listPropertyManagerCandidates`, chamada por Estrutura Organizacional depois de verificar `structures.properties.read`; `findUserIdentityByEmail`, `getUserIdentity` e `getUserAuthorization`, chamadas pela Auth API; e `registerPermissionCatalog`, chamada pelos serviços na implantação.

A permissão de consulta e exportação da auditoria, `auth.audit.read`, é declarada pela Auth API, sem escopo (ADR-030), e não faz parte desta matriz.

## 5. Perfis que possuem cada permissão

Hoje existe apenas o perfil `admin`, que possui todas as permissões sem escopo. Esta tabela será adaptada quando houver outros perfis cadastrados, com uma coluna para cada perfil e o escopo concedido em cada permissão.

| Permissão | `admin` |
| --- | --- |
| `users.users.read` | Sem escopo |
| `users.personalData.read` | Sem escopo |
| `users.links.read` | Sem escopo |
| `users.invitations.create` | Sem escopo |
| `users.users.transfer` | Sem escopo |
| `users.users.inactivate` | Sem escopo |
| `users.users.reactivate` | Sem escopo |
| `users.roles.read` | Sem escopo |
| `users.roles.create` | Sem escopo |
| `users.roles.update` | Sem escopo |
| `users.roles.delete` | Sem escopo |
| `users.jobTitleRoles.update` | Sem escopo |
| `users.userRoles.update` | Sem escopo |
| `users.adminRole.assign` | Sem escopo; exclusiva do `admin` |

## 6. Origem dos escopos aceitos

| Permissões | Escopos | Fonte |
| --- | --- | --- |
| `users.invitations.create` e `users.users.transfer` | `property` e `sector` | Contrato OpenAPI de Usuários e [TASK-USER-014 — Registrar o catálogo de permissões de Usuários](../../09-tasks/backend/task-user-014-registrar-catalogo-de-permissoes-de-usuarios.md) |
| `users.adminRole.assign` | Nenhum | TASK-USER-014 |
| `users.roles.*`, `users.jobTitleRoles.update` e `users.users.inactivate` | Nenhum | Decisão do Tech Lead de 2026-10-22, confirmada em 2026-10-28 na TASK-DOC-051 |
| `users.users.read` | `property` e `sector` | Decisão do Tech Lead de 2026-10-28, na TASK-DOC-051 |
| `users.links.read` | `property` | Decisão do Tech Lead de 2026-10-28, na TASK-DOC-051 |
| `users.personalData.read` e `users.userRoles.update` | Nenhum | Decisão do Tech Lead de 2026-10-28, na TASK-DOC-051 |
| `users.users.reactivate` | Nenhum | Decisão do Tech Lead de 2026-12-09, no [ADR-056](../../02-arquitetura/adrs/ADR-056-reativacao-de-usuario.md) |

As decisões de 2026-10-28 resolvem a pendência de escopos da TASK-USER-014.

O catálogo do `users-api` e o Contrato OpenAPI de Usuários registram os escopos acima desde a [SPEC-020 — Escopo das permissões no backend e no aplicativo](../../../specs/020-escopo-de-permissoes/spec.md).

## Referências

- [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml)
- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md)
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md)
- [Matriz de Permissões — Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md)
- [Overview do módulo de Usuários](../../03-modulos/usuarios/README.md)
