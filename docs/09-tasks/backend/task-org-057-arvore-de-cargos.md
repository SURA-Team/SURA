---
tipo: task
status: aprovado
identificador: TASK-ORG-057
modulo: estrutura-organizacional
area: backend
execucao: concluida
atualizado_em: 2026-10-29
aprovado_por: João Emanuel Danielski
aprovado_em: 2026-10-30
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/estrutura-organizacional
  - execucao/concluida
---

# TASK-ORG-057 — Implementar a árvore de cargos

## Objetivo

Implementar no `org-api` a definição do cargo superior (`updateJobTitleParent`), o filtro `descendantOf` de `listJobTitles` e a recusa de inativação de cargo com cargos inferiores ativos, como o contrato aprovado de Estrutura Organizacional já descreve.

## Contexto

Categoria: backend. Módulo: Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas de 2026-10-28, a partir do relatório do backend.

Na `dev` do `SURA`, em 2026-10-28:

- `PUT /job-titles/{id}/parent` não existe em `api/routes/job_titles.py`; só o seed grava `parent_job_title_id`;
- `JobTitleListQuery` (`api/schemas/job_title.py`) não aceita `descendantOf`;
- `present_job_title` (`api/job_title_presenters.py:12-25`) não devolve `parentJobTitleId`, que só aparece em `getJobTitleAncestors`;
- `JOB_TITLE_HIERARCHY_CYCLE` e `JOB_TITLE_HAS_ACTIVE_SUBORDINATES` não estão implementados;
- `domain/job_title.py:17` marca o formato `CAR-` como provisório, mas o schema `JobTitle` do contrato já o define (`RN-ORG-88`, `RN-ORG-109` e `RN-ORG-110`).

A árvore serve às travas do convite e da transferência (ADR-030), e `getJobTitleAncestors` já foi entregue pela [TASK-USER-017](../../../docs/09-tasks/backend/task-user-017-transferir-usuario.md).

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/org-api`
- **Branch de trabalho:** `backend/task-org-057-arvore-de-cargos`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

- `updateJobTitleParent` (`PUT /job-titles/{id}/parent`), com corpo `JobTitleParentInput` e resposta `JobTitleEnvelope`:
  - `parentJobTitleId` obrigatório; `null` coloca o cargo no topo;
  - cargo superior inexistente, inativo ou igual ao próprio cargo: HTTP 400 com `VALIDATION_ERROR` e `details.field` igual a `parentJobTitleId`;
  - cargo superior abaixo do próprio cargo: HTTP 409 com `JOB_TITLE_HIERARCHY_CYCLE`;
  - permissão `structures.jobTitles.update`; cargo inexistente: HTTP 404 com `JOB_TITLE_NOT_FOUND`;
  - não altera vínculos nem perfis existentes; gera evento de auditoria (ADR-008).
- `listJobTitles` com `descendantOf`: cargos inferiores ao informado, em qualquer nível, sem incluí-lo; cargo inexistente devolve página vazia; combinável com os demais filtros, com `totalItems` e `totalPages` do resultado filtrado.
- `JobTitle.parentJobTitleId` devolvido em `getJobTitle`, `listJobTitles` e `updateJobTitleParent`, com `null` no topo.
- `inactivateJobTitle` recusa o cargo com cargos inferiores ativos: HTTP 409 com `JOB_TITLE_HAS_ACTIVE_SUBORDINATES` e `details.subordinatesCount`.
- Atualização do comentário de formato provisório em `domain/job_title.py`, sem mudar o formato.

## Fora do escopo

- A recusa de inativação por ocupantes ou convites (`JOB_TITLE_HAS_LINKED_USERS`), na TASK-ORG-060;
- o controle otimista na definição do cargo superior: o contrato não prevê `If-Match` em `updateJobTitleParent`;
- o seletor de cargo superior no aplicativo, nas TASK-ORG-048 e TASK-ORG-067.

## Regras e referências

- [Contrato OpenAPI — Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `updateJobTitleParent`, `listJobTitles`, `getJobTitle` e `inactivateJobTitle` e schemas `JobTitle` e `JobTitleParentInput`;
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- [ADR-020 — Catálogo de cargos em rota própria](../../../docs/02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md);
- [FEAT-ORG-005 — Catálogo de cargos e colaboradores do cargo](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-005-catalogo-de-cargos.md) e [FEAT-ORG-008 — Vínculos](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md);
- [ADR-008 — Retenção e integridade da auditoria](../../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md).

## Requisitos técnicos

- Respostas no envelope do contrato;
- corpo ou parâmetro desconhecido recusado com HTTP 400 e `VALIDATION_ERROR` (ADR-011);
- testes de contrato das operações alteradas.

## Dependências

- **Relacionadas:** TASK-DOC-071, que define na interface a opção "Sem cargo superior" (o contrato já aceita `null`); TASK-DOC-078, que sincroniza `x-sura-status`.
- **Destrava** a verificação contra a API real de [TASK-ORG-048](../../../docs/09-tasks/frontend/task-org-048-atualizar-o-cargo-superior-em-vinculos.md) e a TASK-ORG-067.

## Critérios de aceite

- [x] `PUT /job-titles/{id}/parent` com um cargo ativo válido devolve HTTP 200 com `parentJobTitleId` atualizado, e `getJobTitleAncestors` passa a refletir a nova cadeia.
- [x] `parentJobTitleId: null` coloca o cargo no topo, e `getJobTitle` devolve `parentJobTitleId: null`.
- [x] Cargo superior inexistente, inativo ou igual ao próprio cargo retorna HTTP 400 com `VALIDATION_ERROR` e `details.field` igual a `parentJobTitleId`.
- [x] Cargo superior que está abaixo do próprio cargo retorna HTTP 409 com `JOB_TITLE_HIERARCHY_CYCLE`, sem alterar a árvore.
- [x] Sem `structures.jobTitles.update`, a resposta é HTTP 403; cargo inexistente no caminho retorna HTTP 404 com `JOB_TITLE_NOT_FOUND`.
- [x] Cada definição do cargo superior gera evento de auditoria.
- [x] `GET /job-titles?descendantOf=<id>` devolve todos os cargos inferiores, em qualquer nível, sem o próprio cargo; com `descendantOf` inexistente, a página vem vazia.
- [x] `POST /job-titles/{id}/inactivate` de cargo com cargo inferior ativo retorna HTTP 409 com `JOB_TITLE_HAS_ACTIVE_SUBORDINATES` e `details.subordinatesCount`.
- [x] Os testes de contrato cobrem ciclo, cargo superior inativo, o próprio cargo, topo da árvore e `descendantOf`.

## Pendências

> **PENDENTE:** o levantamento previa `If-Match` e HTTP 412 nesta operação, mas o contrato aprovado não os define para `updateJobTitleParent`. Se o controle otimista for desejado, a decisão deve ser registrada no contrato (TASK-DOC-070 trata do controle otimista do cargo) antes de ser implementada.
