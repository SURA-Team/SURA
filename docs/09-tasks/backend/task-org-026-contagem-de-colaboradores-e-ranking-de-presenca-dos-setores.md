---
tipo: task
status: aprovado
identificador: TASK-ORG-026
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-10-23
execucao: concluida
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-23
tags:
  - tipo/task
  - status/aprovado
  - execucao/concluida
  - area/backend
  - modulo/estrutura-organizacional
---

# TASK-ORG-026 — Contar colaboradores dos setores e expor o ranking de presença

## Objetivo

Fazer o `org-api` devolver `collaboratorsCount` nos setores e implementar `getSectorPresenceRanking` (`GET /sectors/presence-ranking`), para que a lista de setores do aplicativo deixe de mostrar "Colaboradores: undefined" e a comparação de presença carregue.

## Contexto

Categoria: backend. Módulo: Estrutura Organizacional.

No teste de 2026-10-22, a lista de setores mostrou "Colaboradores: undefined" e "Não foi possível carregar a comparação". Na `dev` do `SURA`:

- `listSectors` e `getSector` omitem `collaboratorsCount` (`sector_presenters.py`: "fica de fora enquanto a contagem por setor não vem do Serviço de Usuários"), embora o campo seja obrigatório no schema `Sector` do contrato;
- `GET /sectors/presence-ranking` responde 404: a operação está `APROVADO_NAO_IMPLEMENTADO` no contrato.

A contagem por setor já existe no Serviço de Usuários: `countSectorUserLinks`, entregue pela [TASK-USER-012](../../09-tasks/backend/task-user-012-contar-vinculos-por-setor.md), que deixou fora do escopo "`Sector.collaboratorsCount`, o ranking de presença e a coluna Colaboradores do relatório de setores". A [TASK-ORG-015](../../09-tasks/backend/task-org-015-integrar-setores-tipos-de-propriedade-e-cargos.md) registra a pendência de o campo ser obrigatório enquanto a contagem não existia. Nenhuma Task implementa esses pontos.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/org-api`
- **Branch de trabalho:** `backend/task-org-026-colaboradores-e-ranking-dos-setores`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

- Preencher `collaboratorsCount` em `listSectors`, `getSector` e na coluna Colaboradores de `exportSectorsReport`, a partir de `countSectorUserLinks`, em lotes dentro do limite da operação;
- implementar `getSectorPresenceRanking` com as métricas `properties` e `collaborators`, só com setores ativos, ordenação decrescente por `value` com desempate estável e o parâmetro `limit`, como o contrato descreve;
- aplicar timeout, retentativa de leitura idempotente e circuit breaker, como na contagem por propriedade.

## Fora do escopo

- A contagem no Serviço de Usuários, já entregue pela TASK-USER-012;
- telas do aplicativo, já entregues pela [TASK-ORG-006](../../09-tasks/frontend/task-org-006-ajustes-do-aplicativo-de-estrutura.md).

## Regras e referências

- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), schema `Sector`, `listSectors`, `getSector`, `exportSectorsReport` e `getSectorPresenceRanking`;
- [Contrato OpenAPI — Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), `countSectorUserLinks`;
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md);
- [HLD geral do SURA, seção 5.4](../../02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços).

## Critérios de aceite

- [x] `GET /sectors` e `GET /sectors/{id}` devolvem `collaboratorsCount` igual à soma da contagem do setor em todas as propriedades. (Também com o `users-api` real, Ponto 4, composição da branch local `teste/ponto-4` (SURA#101–#111 juntos), pelo ponto de entrada, 2026-10-23: `listSectors` com 1, 2 e 0, iguais à soma de `linkedUsersCount` de `countSectorUserLinks` nas quatro propriedades.)
- [x] A coluna Colaboradores do relatório de setores traz a mesma contagem.
- [x] `GET /sectors/presence-ranking` sem `metric` ordena por número de propriedades; com `metric=collaborators`, por colaboradores; só setores ativos aparecem, e `limit` corta a lista. (Ponto 4: `metric=collaborators` contra o `users-api` real ordenou 2, 1, 0 com `max` 2.)
- [x] Com o Serviço de Usuários indisponível, as respostas seguem a pendência abaixo, e a chamada abre o circuito depois de falhas seguidas. (Ponto 4: com o `users-api` parado, `listSectors` e `getSector` 200 com `collaboratorsCount: null`, e o ranking `metric=collaborators` 200 com `value: null` e `max: null`; o `users-api` voltou em seguida.)

## Pendências

> **DECIDIDO (Eduardo Kipper, 2026-10-22):** com o Serviço de Usuários fora do ar, `collaboratorsCount` vem `null` (nullable no contrato), e o mesmo vale para o ranking com `metric=collaborators` (`value` e `max` `null`). O ajuste do [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml) está em rascunho no pull request irmão da Task.
