---
tipo: task
status: rascunho
identificador: TASK-USER-012
execucao:
modulo:
  - usuarios
  - estrutura-organizacional
area: backend
atualizado_em: 2026-10-21
aprovado_por: Guilherme Fischer
aprovado_em: 2026-10-21
tags:
  - tipo/task
  - status/rascunho
  - area/backend
  - modulo/usuarios
  - modulo/estrutura-organizacional
---

# TASK-USER-012 — Contar usuários e convites por setor e bloquear a retirada de setor do tipo

## Objetivo

Implementar no Serviço de Usuários a contagem por setor e propriedade declarada pela TASK-DOC-046 e fazer o org-api consultá-la. Com isso, a substituição dos setores de um tipo de propriedade passa a recusar com `SECTOR_HAS_LINKED_USERS` a retirada de um setor com usuários ativos ou convites pendentes.

## Contexto

Categoria: backend. Módulos: Usuários e Estrutura Organizacional.

O [ADR-017](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md) exige o bloqueio. O código do org-api já tem o erro e o formato do 409 de `replacePropertyTypeSectors`, e o serviço de vínculo de setores por tipo já consulta um inspetor (`PropertyTypeSectorInspector.inspect_removal`). O inspetor ligado hoje é o `NoPropertyTypeSectorInspector`, que sempre responde "sem vínculos", porque o Serviço de Usuários não tem contagem por setor.

Este critério veio da [TASK-ORG-002](../../../docs/09-tasks/backend/task-org-002-controle-otimista-e-vinculo-de-setores.md) para a [TASK-ORG-005](../../../docs/09-tasks/backend/task-org-005-consulta-de-vinculos-e-contagens.md) (decisão P4 de 2026-10-15). Em 2026-10-21, Guilherme Fischer decidiu transferi-lo da TASK-ORG-005 para esta Task. A TASK-USER-003, que a TASK-ORG-005 apontava como entrega da contagem, foi concluída só com a contagem por propriedade.

## Repositório e branch

- **Repositório:** `SURA-Team/SURA`
- **Branch de trabalho:** `backend/task-user-012-contar-vinculos-por-setor`
- **Branch base:** `dev`
- **Responsável:** Guilherme Fischer

## O que deve ser feito (escopo)

- Implementar no users-api a operação de contagem por setor e propriedade definida pela [TASK-DOC-046](../documentacao/task-doc-046-declarar-contagem-de-vinculos-por-setor.md), com os critérios de contagem do contrato;
- verificar a permissão de quem chama pela Auth API, como nas demais consultas de vínculos do users-api;
- no org-api, implementar o adaptador de `PropertyTypeSectorInspector` que consulta essa operação para os setores retirados e as propriedades do tipo, e ligá-lo no lugar do `NoPropertyTypeSectorInspector`;
- aplicar ao cliente do org-api o timeout, a retentativa de leitura idempotente e o circuit breaker já usados na contagem por propriedade;
- recusar a substituição com HTTP 409 `SECTOR_HAS_LINKED_USERS` e os detalhes do contrato quando algum setor retirado tiver usuários ativos ou convites pendentes em alguma propriedade do tipo, sem alterar nenhum vínculo.

## O que não deve ser feito (fora do escopo)

- A elaboração do contrato, tratada na TASK-DOC-046;
- o bloqueio da inativação de setor por vínculos (`NoSectorLinksInspector`, `RN-ORG-61` a `RN-ORG-64`), tratado na [TASK-ORG-015](../../../docs/09-tasks/backend/task-org-015-integrar-setores-tipos-de-propriedade-e-cargos.md);
- `Sector.collaboratorsCount`, o ranking de presença e a coluna Colaboradores do relatório de setores;
- `pendingInvitationsCount` por propriedade, tratado na TASK-USER-009, ainda em rascunho.

## Regras e referências

- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md);
- [ADR-001 — Persistência por microsserviço](../../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md) e [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md);
- [ADR-021 — Mocks de dependências entre serviços](../../../docs/02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md), quanto à verificação contra o serviço real;
- [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), na versão da TASK-DOC-046;
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operação `replacePropertyTypeSectors`, resposta 409;
- [HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md), seção 5.4.

## Dependências

Bloqueada por:

- [TASK-DOC-046 — Declarar no contrato de Usuários a contagem de vínculos por setor](../documentacao/task-doc-046-declarar-contagem-de-vinculos-por-setor.md), que define a operação.

Desbloqueia: nenhuma task.

## Requisitos técnicos

- A operação do users-api é somente leitura e idempotente, e lê apenas o banco do Serviço de Usuários;
- o org-api não grava nem deriva dado de usuário em seu banco;
- as respostas de erro seguem o catálogo do [ADR-019](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md);
- os critérios que dependem da integração são verificados contra o Serviço de Usuários real, e não só contra mock (seção 5.4 do HLD geral).

## Critérios de aceite

- [ ] A operação do users-api devolve, para cada par setor e propriedade, a contagem de usuários ativos e a de convites pendentes, conforme o contrato da TASK-DOC-046.
- [ ] Setor ou propriedade sem vínculos ou desconhecidos devolve contagem zero, e não erro.
- [ ] Uma chamada sem a permissão exigida retorna HTTP 403 com `FORBIDDEN`.
- [ ] A operação não altera nenhum registro.
- [ ] A substituição dos setores de um tipo de propriedade que retira um setor com usuários ativos ou convites pendentes em alguma propriedade do tipo retorna HTTP 409 com `SECTOR_HAS_LINKED_USERS` e os detalhes do contrato, e nenhum vínculo é alterado. (Vindo da TASK-ORG-005, decisão de 2026-10-21.)
- [ ] A substituição que retira só setores sem usuários ativos nem convites pendentes nas propriedades do tipo é aplicada.

## Pendências

> **PENDENTE:** comportamento da substituição dos setores do tipo quando o Serviço de Usuários estiver indisponível: recusar a substituição que retira setores, ou aplicá-la sem a verificação. Se for recusada, falta definir o código de erro e o HTTP: o contrato de `replacePropertyTypeSectors` declara 503 só para a resolução de permissões (`PermissionResolutionUnavailable`).
> - **O que destrava:** decisão de Eduardo Kipper, registrada no contrato de Estrutura Organizacional. Depois dela, entra o critério de aceite correspondente.

> **PENDENTE:** uso de cache na contagem por setor. Na inativação de propriedade, a TASK-ORG-005 consulta a contagem sem cache porque a decisão bloqueia uma escrita (revisão de Eduardo Kipper no SURA#57); aplicar a mesma regra aqui depende de decisão.
> - **O que destrava:** decisão do responsável pela Task, com a revisão de Eduardo Kipper.
