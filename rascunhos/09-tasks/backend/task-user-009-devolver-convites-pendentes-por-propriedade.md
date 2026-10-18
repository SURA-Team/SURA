---
tipo: task
status: rascunho
identificador: TASK-USER-009
execucao:
modulo:
  - usuarios
  - estrutura-organizacional
area: backend
atualizado_em: 2026-10-18
aprovado_por:
aprovado_em:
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

O contrato de Usuários passou a declarar `pendingInvitationsCount` em cada item de `countPropertyUserLinks`, como campo obrigatório, no pull request docs-sura#80 (TASK-USER-003). A [TASK-USER-003](../../../docs/09-tasks/backend/task-user-003-consulta-de-vinculos-e-contagens.md) implementa a consulta de vínculos e `collaboratorsCount` e deixa a contagem de convites fora, por decisão de Eduardo Kipper. A [TASK-ORG-008](../../../docs/09-tasks/backend/task-org-008-implementar-cadastro-e-manutencao-de-propriedades.md) registra, na pendência do bloqueio por convites pendentes, que falta a Task que implementa esse campo.

## Repositório e branch

- **Repositório:** PENDENTE
- **Branch de trabalho:** `feature/task-user-009-convites-pendentes-por-propriedade`
- **Branch base:** PENDENTE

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

- [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), operação `countPropertyUserLinks` (na versão do docs-sura#80);
- [Regras de negócio de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md), `RN-ORG-16` (status: em revisão);
- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md).

## Dependências

Bloqueada por:

- merge do docs-sura#80, que declara o campo no contrato;
- [TASK-USER-003 — Expor a consulta de vínculos e contagens no Serviço de Usuários](../../../docs/09-tasks/backend/task-user-003-consulta-de-vinculos-e-contagens.md), que implementa a operação;
- [TASK-USER-005 — Implementar o convite de funcionário com vínculo oficial](../../../docs/09-tasks/backend/task-user-005-implementar-cadastro-de-usuario.md), que cria os usuários em `invited`, com o vínculo indicado no convite.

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

> **PENDENTE:** definir o repositório e a branch base.

> **PENDENTE:** confirmar com Eduardo Kipper o identificador, o escopo e a ordem desta Task. Ela foi redigida a partir do pedido registrado na revisão do docs-sura#80 e da pendência da TASK-ORG-008, sem decisão própria.

> **PENDENTE:** a TASK-USER-005 ainda não define onde fica guardado o vínculo indicado no convite, de que depende a contagem por propriedade.
