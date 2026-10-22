---
tipo: task
status: rascunho
identificador: TASK-USER-012
execucao: concluida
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
  - execucao/concluida
---

# TASK-USER-012 — Contar usuários e convites por setor, consultar os cargos distintos por propriedade e bloquear a retirada de setor do tipo

## Objetivo

Implementar no Serviço de Usuários a contagem por setor e propriedade declarada pela TASK-DOC-046 e fazer o org-api consultá-la. Com isso, a substituição dos setores de um tipo de propriedade passa a recusar com `SECTOR_HAS_LINKED_USERS` a retirada de um setor com usuários ativos ou convites pendentes.

Implementar também no Serviço de Usuários a consulta dos cargos distintos por propriedade declarada pela TASK-DOC-046, que o org-api usa para o `jobTitlesCount` da [TASK-ORG-010 — Implementar o vínculo de cargos ao setor](../backend/task-org-010-implementar-vinculo-de-cargos-ao-setor.md).

## Contexto

Categoria: backend. Módulos: Usuários e Estrutura Organizacional.

O [ADR-017](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md) exige o bloqueio. O código do org-api já tem o erro e o formato do 409 de `replacePropertyTypeSectors`, e o serviço de vínculo de setores por tipo já consulta um inspetor (`PropertyTypeSectorInspector.inspect_removal`). O inspetor ligado hoje é o `NoPropertyTypeSectorInspector`, que sempre responde "sem vínculos", porque o Serviço de Usuários não tem contagem por setor.

Este critério veio da [TASK-ORG-002](../../09-tasks/backend/task-org-002-controle-otimista-e-vinculo-de-setores.md) para a [TASK-ORG-005](../../09-tasks/backend/task-org-005-consulta-de-vinculos-e-contagens.md) (decisão P4 de 2026-10-15). Em 2026-10-21, Guilherme Fischer decidiu transferi-lo da TASK-ORG-005 para esta Task. A TASK-USER-003, que a TASK-ORG-005 apontava como entrega da contagem, foi concluída só com a contagem por propriedade.

## Repositório e branch

- **Repositório:** `SURA-Team/SURA`
- **Branch de trabalho:** `backend/task-user-012-contar-vinculos-por-setor`
- **Branch base:** `dev`
- **Responsável:** Guilherme Fischer
- **Pull request de código:** [SURA-Team/SURA#91](https://github.com/SURA-Team/SURA/pull/91), com a evidência de cada critério de aceite

## O que deve ser feito (escopo)

- Implementar no users-api a operação de contagem por setor e propriedade definida pela [TASK-DOC-046](../documentacao/task-doc-046-declarar-contagem-de-vinculos-por-setor.md), com os critérios de contagem do contrato;
- verificar a permissão de quem chama pela Auth API, como nas demais consultas de vínculos do users-api;
- no org-api, implementar o adaptador de `PropertyTypeSectorInspector` que consulta essa operação para os setores retirados e as propriedades do tipo, e ligá-lo no lugar do `NoPropertyTypeSectorInspector`;
- aplicar ao cliente do org-api o timeout, a retentativa de leitura idempotente e o circuit breaker já usados na contagem por propriedade;
- recusar a substituição com HTTP 409 `SECTOR_HAS_LINKED_USERS` e os detalhes do contrato quando algum setor retirado tiver usuários ativos ou convites pendentes em alguma propriedade do tipo, sem alterar nenhum vínculo;
- implementar no users-api a consulta dos cargos distintos por propriedade definida pela TASK-DOC-046, sem filtrar pela situação do cargo nem do setor.

## O que não deve ser feito (fora do escopo)

- A elaboração do contrato, tratada na TASK-DOC-046;
- o bloqueio da inativação de setor por vínculos (`NoSectorLinksInspector`, `RN-ORG-61` a `RN-ORG-64`), tratado na [TASK-ORG-015](../../09-tasks/backend/task-org-015-integrar-setores-tipos-de-propriedade-e-cargos.md);
- `Sector.collaboratorsCount`, o ranking de presença e a coluna Colaboradores do relatório de setores;
- `pendingInvitationsCount` por propriedade, tratado na TASK-USER-009, sem Task aprovada;
- o consumo da consulta de cargos pelo org-api e o cálculo do `jobTitlesCount`, tratados na TASK-ORG-010.

## Regras e referências

- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md);
- [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md) e [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md);
- [ADR-021 — Mocks de dependências entre serviços](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md), quanto à verificação contra o serviço real;
- [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), na versão da TASK-DOC-046;
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operação `replacePropertyTypeSectors`, resposta 409;
- [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md), seção 5.4.

## Dependências

Bloqueada por:

- [TASK-DOC-046 — Declarar nos contratos de Usuários e de Estrutura Organizacional a contagem de vínculos por setor e os cargos distintos por propriedade](../documentacao/task-doc-046-declarar-contagem-de-vinculos-por-setor.md), que define as operações no contrato de Usuários e o 503 de `replacePropertyTypeSectors` no contrato de Estrutura Organizacional.

Desbloqueia: o critério 5 da TASK-ORG-010 (`jobTitlesCount`).

## Requisitos técnicos

- A operação do users-api é somente leitura e idempotente, e lê apenas o banco do Serviço de Usuários;
- o org-api não grava nem deriva dado de usuário em seu banco;
- as respostas de erro seguem o catálogo do [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md);
- os critérios que dependem da integração são verificados contra o Serviço de Usuários real, e não só contra mock (seção 5.4 do HLD geral).

## Critérios de aceite

- [x] A operação do users-api devolve, para cada par setor e propriedade, a contagem de usuários ativos e a de convites pendentes, conforme o contrato da TASK-DOC-046.
- [x] Setor ou propriedade sem vínculos ou desconhecidos devolve contagem zero, e não erro.
- [x] Uma chamada sem a permissão exigida retorna HTTP 403 com `FORBIDDEN`.
- [x] A operação não altera nenhum registro.
- [x] A substituição dos setores de um tipo de propriedade que retira um setor com usuários ativos ou convites pendentes em alguma propriedade do tipo retorna HTTP 409 com `SECTOR_HAS_LINKED_USERS` e os detalhes do contrato, e nenhum vínculo é alterado. (Vindo da TASK-ORG-005, decisão de 2026-10-21.)
- [x] A substituição que retira só setores sem usuários ativos nem convites pendentes nas propriedades do tipo é aplicada.
- [x] Com o Serviço de Usuários indisponível, a substituição que retira algum setor retorna HTTP 503 com `SERVICE_UNAVAILABLE`, e nenhum vínculo é alterado.
- [x] Com o Serviço de Usuários indisponível, a substituição que só acrescenta setores é aplicada.
- [x] A consulta de cargos do users-api devolve, por propriedade, os `jobTitleId` distintos das pessoas com vínculo oficial, conforme o contrato da TASK-DOC-046, contando uma vez o cargo repetido.
- [x] Propriedade sem vínculos ou desconhecida devolve lista vazia de cargos, e não erro.

## Pendências

**Serviço de Usuários indisponível (decisão de Guilherme Fischer em 2026-10-21, sob revisão de Eduardo Kipper no pull request desta Task).** A substituição que retira algum setor é recusada com HTTP 503 e `SERVICE_UNAVAILABLE`, código transversal do [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md), e nenhum vínculo é alterado. A substituição que só acrescenta setores não depende da contagem e é aplicada. O 503 entra no contrato de Estrutura Organizacional pela TASK-DOC-046.

## Decisões

- **Cache na contagem por setor (Guilherme Fischer, 2026-10-22).** A contagem por setor não usa cache: a retirada consulta o Serviço de Usuários na hora, como a inativação de propriedade da TASK-ORG-005, porque a decisão bloqueia uma escrita (revisão de Eduardo Kipper no SURA#57).
