---
tipo: task
status: aprovado
identificador: TASK-USER-003
execucao: concluida
modulo:
  - usuarios
  - estrutura-organizacional
area: backend
atualizado_em: 2026-10-18
aprovado_por: João Emanuel
aprovado_em: 2026-10-18
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/usuarios
  - modulo/estrutura-organizacional
  - execucao/concluida
---

# TASK-USER-003 — Expor a consulta de vínculos e contagens no Serviço de Usuários

## Objetivo

Implementar no Serviço de Usuários a consulta de vínculos e contagens de colaboradores por propriedade, que Estrutura Organizacional passa a consumir conforme o ADR-016.

## Contexto

Módulo de Usuários, a serviço de Estrutura Organizacional. O [ADR-016](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) mantém o dado do colaborador com o seu dono e faz Estrutura Organizacional obtê-lo por consulta síncrona, sem réplica. A [TASK-ORG-005](task-org-005-consulta-de-vinculos-e-contagens.md) implementa o consumo. Esta task implementa a origem.

Esta é a primeira task do módulo de Usuários, que ainda não tem documentação em `docs/03-modulos/usuarios/`.

## Escopo

- Implementar a operação de consulta definida pela [TASK-DOC-030](../documentacao/task-doc-030-elaborar-contrato-openapi-de-usuarios.md);
- devolver os vínculos e a contagem de colaboradores por propriedade;
- verificar a autorização da operação, conforme a [seção 7 do HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md#7-segurança-e-lgpd).

## Fora do escopo

- `POST /users/{id}/transfer` e `POST /users/{id}/inactivate`, que não são dependência da TASK-ORG-005;
- cache sobre o resultado, que fica no consumidor, na TASK-ORG-005;
- demais operações do módulo de Usuários.

## Regras e referências

- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md);
- [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md);
- [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md), seções 5.4 e 6.1.

## Dependências

Bloqueada por:

- [TASK-DOC-030 — Elaborar o contrato OpenAPI do Serviço de Usuários](../documentacao/task-doc-030-elaborar-contrato-openapi-de-usuarios.md), que define a operação.

Desbloqueia:

- [TASK-ORG-005 — Consultar vínculos e contagens no Serviço de Usuários](task-org-005-consulta-de-vinculos-e-contagens.md).

## Requisitos técnicos

- A operação é somente leitura e idempotente;
- o dado vem apenas do banco do Serviço de Usuários, e nenhum dado é lido do banco de Estrutura Organizacional;
- a resposta não inclui dado pessoal além do definido no contrato;
- o identificador de correlação recebido é propagado aos logs.

## Critérios de aceite

- [x] A consulta devolve os vínculos e a contagem de colaboradores de uma propriedade conforme o contrato da TASK-DOC-030.
- [x] Uma propriedade sem colaboradores devolve contagem zero, e não erro.
- [x] A contagem devolvida é igual ao número de vínculos da propriedade na base do Serviço de Usuários, segundo o critério de contagem definido no contrato.
- [x] Uma chamada sem a permissão exigida retorna HTTP 403 com `FORBIDDEN`.
- [x] A operação não altera nenhum registro.

## Pendências

Nenhuma na especificação da Task. As da entrega estão em "Estado da entrega".

## Estado da entrega

Código: [SURA#64](https://github.com/SURA-Team/SURA/pull/64), aprovado por Eduardo Kipper e Henrique Gravi em 2026-10-16 e mesclado na `dev` em 2026-10-18. Os contratos acompanham o [docs-sura#80](https://github.com/SURA-Team/docs-sura/pull/80), mesclado em 2026-10-18.

| Critério | Situação | Evidência ou lacuna |
|---|---|---|
| Vínculos e contagem conforme o contrato | Atendido | `listPropertyUserLinks` e `countPropertyUserLinks` seguem o contrato nos testes de contrato e na verificação com PostgreSQL 16. O `pendingInvitationsCount`, que o docs-sura#80 acrescentou depois ao contrato, fica fora desta Task, na TASK-USER-009, conforme a decisão de Eduardo Kipper registrada na descrição do SURA#64 |
| Propriedade sem colaboradores devolve zero | Atendido | `property-2` e propriedade desconhecida: página vazia e contagem 0, em teste de contrato e com PostgreSQL |
| Contagem igual ao número de vínculos | Atendido | teste compara `totalItems` de `listPropertyUserLinks` com `collaboratorsCount` em três propriedades; critério de colaborador `active`, `registration_pending` e `blocked` |
| Sem a permissão: HTTP 403 `FORBIDDEN` | Atendido | verificação ponta a ponta de 2026-10-18 sobre a **`dev`** (commit `2577894`, já com o SURA#64 e o SURA#68 da TASK-USER-004), com a **Auth API real** e o **Serviço de Usuários real** apontando um para o outro, sobre PostgreSQL 16, sem simulação: a Auth API resolveu as permissões por `getUserAuthorization`, e o catálogo `users` foi registrado por `registerPermissionCatalog`. Perfil com `users.links.read` → 200 na lista e na contagem; perfil só com `users.users.read` → 403 `FORBIDDEN` com `requiredPermission: users.links.read`; token inválido → 401; Auth API sem alcançar a fonte de permissões e Auth API fora do ar → 503 `SERVICE_UNAVAILABLE` |
| A operação não altera nenhum registro | Atendido | teste e verificação real comparam as tabelas antes e depois |

### Decisões e pendências

- **Decidido:** `pendingInvitationsCount` fica fora da TASK-USER-003 e é entregue pela TASK-USER-009, que depende desta Task. Confirmado por Eduardo Kipper no docs-sura#101 em 2026-10-18.
- **Verificação do 403 com o serviço real:** feita primeiro contra a branch do SURA#68 e repetida em 2026-10-18 sobre a `dev`, depois do merge do SURA#68, com o mesmo resultado, como pediu a decisão S1 de Eduardo Kipper no docs-sura#101. As tabelas de usuários e de vínculos ficaram idênticas antes e depois.
- **Limites da verificação:** o 403 de senha temporária (`AUTH_PASSWORD_CHANGE_REQUIRED`) não foi exercitado com a Auth API real, que ainda não o emite; ele tem teste automatizado e verificação com a Auth API simulada (SURA#64). A autenticação entre serviços segue sem ADR, e as rotas de Usuários não têm credencial de serviço.
