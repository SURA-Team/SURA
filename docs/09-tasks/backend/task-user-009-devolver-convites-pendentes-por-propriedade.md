---
tipo: task
status: aprovado
identificador: TASK-USER-009
modulo:
  - usuarios
  - estrutura-organizacional
area: backend
atualizado_em: 2026-11-17
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/usuarios
  - modulo/estrutura-organizacional
---

# TASK-USER-009 — Devolver a contagem de convites pendentes por propriedade

## Objetivo

Implementar no Serviço de Usuários o campo `pendingInvitationsCount` de `countPropertyUserLinks`, que Estrutura Organizacional usa para informar, em `details.effects.pendingInvitationsCount` do 409 `PROPERTY_HAS_LINKED_USERS` de `inactivateProperty`, quantos convites pendentes a inativação da propriedade cancelaria. Pela [TASK-DOC-066](../documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md), o convite pendente não impede mais a inativação: ele é cancelado, e a contagem apenas informa esse efeito.

## Contexto

Categoria: backend. Módulo: Usuários, a serviço de Estrutura Organizacional.

O [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml) declara `pendingInvitationsCount` em cada item de `countPropertyUserLinks`, como campo obrigatório. A [TASK-USER-003](task-user-003-consulta-de-vinculos-e-contagens.md) implementou a consulta de vínculos e `collaboratorsCount` e deixou a contagem de convites fora, por decisão do Tech Lead. Por isso, o `users-api` da `dev` ainda devolve só `propertyId` e `collaboratorsCount` em `countPropertyUserLinks` (conferido em 2026-11-17), e o contrato marca a operação como `AJUSTE_APROVADO`. A [TASK-ORG-008](task-org-008-implementar-cadastro-e-manutencao-de-propriedades.md) registra, na pendência dos convites pendentes, que falta a Task que implementa esse campo.

A [TASK-USER-005](task-user-005-implementar-cadastro-de-usuario.md), concluída, registra o usuário convidado com o vínculo indicado no convite, que é o dado de que esta contagem depende. A [TASK-USER-012](task-user-012-contar-vinculos-por-setor.md), concluída, já conta os convites pendentes (`invited` e `invitation_expired`) por setor e propriedade em `countSectorUserLinks`, com o mesmo sentido de convite pendente.

## Repositório e branch

- **Repositório:** `SURA-Team/SURA`
- **Branch de trabalho:** `backend/task-user-009-convites-pendentes-por-propriedade`
- **Branch base:** `dev`
- **Responsável:** definido na tarefa do Suricato

## O que deve ser feito (escopo)

- Devolver `pendingInvitationsCount` em cada item de `countPropertyUserLinks`, conforme o contrato de Usuários;
- contar como convite pendente o usuário em `invited` ou `invitation_expired` cujo vínculo indicado no convite está na propriedade, no mesmo sentido de convite pendente de `inviteUser` e de `listInvitations`;
- não contar os convites em `invitation_cancelled` nem os usuários em outras situações;
- devolver `pendingInvitationsCount: 0` para propriedade sem convites pendentes ou desconhecida pelo Serviço de Usuários, e não erro.

## O que não deve ser feito (fora do escopo)

- `collaboratorsCount` e `listPropertyUserLinks`, tratados na TASK-USER-003;
- o envio, o reenvio, o cancelamento e a expiração de convites, tratados na [TASK-USER-005](task-user-005-implementar-cadastro-de-usuario.md);
- o cancelamento dos convites pendentes na inativação da propriedade e o `details.effects` do 409 em Estrutura Organizacional, tratados na TASK-ORG-008 e na TASK-ORG-005, conforme a TASK-DOC-066.

## Regras e referências

- [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), operação `countPropertyUserLinks`;
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RN-ORG-16`, ainda escrita como impedimento, em conflito com a decisão do Tech Lead de 2026-10-31 registrada na TASK-DOC-066 (a conciliação é da TASK-DOC-052);
- [TASK-USER-012 — Contar usuários e convites por setor, consultar os cargos distintos por propriedade e bloquear a retirada de setor do tipo](task-user-012-contar-vinculos-por-setor.md), que já conta os convites pendentes por setor e propriedade;
- [TASK-DOC-066 — Bloqueios de inativação e de retirada de vínculo](../documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md), que fez o convite pendente deixar de impedir a inativação e passar a ser cancelado;
- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md).

## Dependências

Bloqueada por: nenhuma. As dependências já foram atendidas:

- o contrato de Usuários já declara o campo em `countPropertyUserLinks`;
- a [TASK-USER-003 — Expor a consulta de vínculos e contagens no Serviço de Usuários](task-user-003-consulta-de-vinculos-e-contagens.md), concluída, implementou a operação;
- a [TASK-USER-005 — Implementar o convite de funcionário com vínculo oficial](task-user-005-implementar-cadastro-de-usuario.md), concluída, cria os usuários em `invited`, com o vínculo indicado no convite.

Desbloqueia: o `details.effects.pendingInvitationsCount` do 409 `PROPERTY_HAS_LINKED_USERS` em Estrutura Organizacional, hoje pendente na [TASK-ORG-008](task-org-008-implementar-cadastro-e-manutencao-de-propriedades.md).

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

- repositório e branch base: definidos conforme a sugestão do Tech Lead na revisão de 2026-10-18 do pull request desta Task (docs-sura#98), no padrão da TASK-USER-003 e da TASK-USER-004;
- identificador, escopo e ordem: o Tech Lead confirmou o identificador 009 e aprovou o escopo e os critérios na mesma revisão;
- vínculo indicado no convite: a TASK-USER-005, concluída, registra o usuário convidado com o vínculo indicado no convite.
