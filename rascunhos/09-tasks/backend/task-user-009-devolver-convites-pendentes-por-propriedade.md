---
tipo: task
status: rascunho
identificador: TASK-USER-009
execucao:
modulo:
  - usuarios
  - estrutura-organizacional
area: backend
atualizado_em: 2026-10-22
aprovado_por: Guilherme Fischer
aprovado_em: 2026-10-22
tags:
  - tipo/task
  - status/rascunho
  - area/backend
  - modulo/usuarios
  - modulo/estrutura-organizacional
---

# TASK-USER-009 — Devolver a contagem de convites pendentes por propriedade

## Objetivo

Implementar no Serviço de Usuários o campo `pendingInvitationsCount` de `countPropertyUserLinks`, que Estrutura Organizacional usa para recusar a inativação da propriedade com convites pendentes (`RN-ORG-16`).

## Contexto

Categoria: backend. Módulo: Usuários, a serviço de Estrutura Organizacional.

O [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml) declara `pendingInvitationsCount` em cada item de `countPropertyUserLinks`, como campo obrigatório. A [TASK-USER-003](../../../docs/09-tasks/backend/task-user-003-consulta-de-vinculos-e-contagens.md) implementou a consulta de vínculos e `collaboratorsCount` e deixou a contagem de convites fora, por decisão de Eduardo Kipper. Por isso, o `users-api` da `dev` ainda devolve só `propertyId` e `collaboratorsCount` em `countPropertyUserLinks`. A [TASK-ORG-008](../../../docs/09-tasks/backend/task-org-008-implementar-cadastro-e-manutencao-de-propriedades.md) registra, na pendência do bloqueio por convites pendentes, que falta a Task que implementa esse campo.

A [TASK-USER-005](../../../docs/09-tasks/backend/task-user-005-implementar-cadastro-de-usuario.md), concluída, registra o usuário convidado com o vínculo indicado no convite, que é o dado de que esta contagem depende. A [TASK-USER-012](../../../docs/09-tasks/backend/task-user-012-contar-vinculos-por-setor.md), concluída, já conta os convites pendentes (`invited` e `invitation_expired`) por setor e propriedade em `countSectorUserLinks`, com o mesmo sentido de convite pendente.

## Repositório e branch

- **Repositório:** `SURA-Team/SURA`
- **Branch de trabalho:** `backend/task-user-009-convites-pendentes-por-propriedade`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Devolver `pendingInvitationsCount` em cada item de `countPropertyUserLinks`, conforme o contrato de Usuários;
- contar como convite pendente o usuário em `invited` ou `invitation_expired` cujo vínculo indicado no convite está na propriedade, no mesmo sentido de convite pendente de `inviteUser` e de `listInvitations`;
- não contar os convites em `invitation_cancelled` nem os usuários em outras situações;
- devolver `pendingInvitationsCount: 0` para propriedade sem convites pendentes ou desconhecida pelo Serviço de Usuários, e não erro.

## O que não deve ser feito (fora do escopo)

- `collaboratorsCount` e `listPropertyUserLinks`, tratados na TASK-USER-003;
- o envio, o reenvio, o cancelamento e a expiração de convites, tratados na [TASK-USER-005](../../../docs/09-tasks/backend/task-user-005-implementar-cadastro-de-usuario.md);
- o bloqueio da inativação da propriedade em Estrutura Organizacional, tratado na TASK-ORG-008 e na TASK-ORG-005.

## Regras e referências

- [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), operação `countPropertyUserLinks`;
- [Regras de negócio de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md), `RN-ORG-16` (status: em revisão);
- [TASK-USER-012 — Contar usuários e convites por setor, consultar os cargos distintos por propriedade e bloquear a retirada de setor do tipo](../../../docs/09-tasks/backend/task-user-012-contar-vinculos-por-setor.md), que já conta os convites pendentes por setor e propriedade;
- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md).

## Dependências

Bloqueada por: nenhuma. As dependências já foram atendidas:

- o contrato de Usuários já declara o campo em `countPropertyUserLinks`;
- a [TASK-USER-003 — Expor a consulta de vínculos e contagens no Serviço de Usuários](../../../docs/09-tasks/backend/task-user-003-consulta-de-vinculos-e-contagens.md), concluída, implementou a operação;
- a [TASK-USER-005 — Implementar o convite de funcionário com vínculo oficial](../../../docs/09-tasks/backend/task-user-005-implementar-cadastro-de-usuario.md), concluída, cria os usuários em `invited`, com o vínculo indicado no convite.

Desbloqueia: o bloqueio da inativação da propriedade por convites pendentes em Estrutura Organizacional, hoje pendente na [TASK-ORG-008](../../../docs/09-tasks/backend/task-org-008-implementar-cadastro-e-manutencao-de-propriedades.md).

## Critérios de aceite

- [ ] `countPropertyUserLinks` devolve `pendingInvitationsCount` em cada item.
- [ ] Um usuário em `invited` com o vínculo do convite na propriedade é contado em `pendingInvitationsCount`.
- [ ] Um usuário em `invitation_expired` com o vínculo do convite na propriedade é contado em `pendingInvitationsCount`.
- [ ] Um usuário em `invitation_cancelled` não é contado em `pendingInvitationsCount`.
- [ ] Um convite pendente não é contado em `collaboratorsCount`, e um usuário `active` não é contado em `pendingInvitationsCount`.
- [ ] Uma propriedade sem convites pendentes, ou desconhecida pelo Serviço de Usuários, devolve `pendingInvitationsCount: 0`.
- [ ] A operação não altera nenhum registro.

## Pendências

Nenhuma. As pendências da primeira versão foram resolvidas:

- repositório e branch base: definidos conforme a sugestão de Eduardo Kipper na revisão de 2026-10-18 do pull request desta Task (docs-sura#98), no padrão da TASK-USER-003 e da TASK-USER-004;
- identificador, escopo e ordem: Eduardo Kipper confirmou o identificador 009 e aprovou o escopo e os critérios na mesma revisão;
- vínculo indicado no convite: a TASK-USER-005, concluída, registra o usuário convidado com o vínculo indicado no convite.
