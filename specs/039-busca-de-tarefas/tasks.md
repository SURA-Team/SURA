---
description: "Lista de tarefas da SPEC-039 — Busca e filtros de tarefas"
---

# Tarefas: Busca e filtros de tarefas

**Entrada**: documentos de desenho em `specs/039-busca-de-tarefas/`

**Tarefa no Suricato**: SPEC-039. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/README.md](contracts/README.md) e o contrato de Tarefas 0.3.0, já alterado nesta branch.

**Testes**: cada cenário de aceite tem ao menos uma tarefa de teste, citada pelo número do cenário. Os testes de integração que usam o índice de texto exigem PostgreSQL (`TASKS_TEST_POSTGRES_URL`, marcador `requires_postgres`); confira que o job do `tasks-api` no CI os executa.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo
- **[História]**: US1 a US3, como no `spec.md`
- `TA` = `services/tasks-api`; `APP` = `apps/mobile/src`.

---

## Fase 1: Preparação

- [X] T001 Conferir `alembic heads` e ajustar o `down_revision` previsto em `services/tasks-api/alembic/versions/20261218_tar004a_task_search.py` (a SPEC-037 também parte de `20261208_tar002a`)
- [X] T002 [P] Regenerar o mock do contrato de Tarefas em `infra/compose/mocks/` e acrescentar `searchTasks` e `listSearchAssignees` na fachada e no mock em `apps/mobile/src/services/tasks/`
- [X] T032 Criar o job `python-tasks-api` em `.github/workflows/ci.yml` (filtro de mudanças, PostgreSQL 16, `TASKS_TEST_POSTGRES_URL`, `ruff` e `pytest`), no padrão do `python-chat-api`: o CI ainda não roda o `tasks-api`, e a constituição (VI) exige testes e CI verdes. Se a SPEC-037, a 038 ou a 039 já o tiver criado, só conferir. Commit à parte, porque o gancho do Spec Kit não leva `.github/`

---

## Fase 2: Base (bloqueia todas as histórias)

**⚠️ CRÍTICO**: nenhuma história começa antes desta fase.

- [X] T003 Migração com `data-model.md` `tasks.search_text` e os índices `ix_tasks_search_text` (GIN, omitido no SQLite) e `ix_tasks_assignee_visible`, em `services/tasks-api/alembic/versions/20261218_tar004a_task_search.py`, com teste em `services/tasks-api/tests/unit/test_alembic_migrations.py`
- [X] T004 [P] `search_document` e `search_query` em `services/tasks-api/src/tasks_api/domain/search_text.py`, com os casos de texto da SPEC-033 (1.2: "lampada", "LÂMPADA", "Lâmpada"; símbolo vira espaço; só começo de palavra) em `services/tasks-api/tests/unit/test_search_text.py`
- [X] T005 Coluna no modelo (`infrastructure/database/models.py`) e gravação na mesma transação em `create_task.py` e `update_task.py`, sem somar `version`, com teste em `services/tasks-api/tests/unit/test_search_text_writes.py`
- [X] T006 Preenchimento das tarefas antigas em `application/backfill_search_text.py` e `jobs/backfill_search_text.py`, em lotes, sem tocar em `version` nem `updated_at`, idempotente, com teste em `services/tasks-api/tests/integration/test_backfill_search_text.py`

**Ponto de verificação**: toda tarefa nova, editada ou antiga tem texto buscável.

---

## Fase 3: História 1 — Buscar uma tarefa pelo texto (P1) 🎯 MVP

**Teste independente**: criar "Trocar lâmpada do 204", concluir, avançar 40 dias e buscar "lampada".

### Testes

- [X] T007 [US1] Integração de 1.1, 1.2, 1.4, 1.5, 1.8 e da "origem no Chat não é buscada" em `services/tasks-api/tests/integration/test_search_tasks.py`
- [X] T008 [P] [US1] Contrato de `searchTasks`, inclusive 1.1 e 1.3 (400 no campo `q`), em `services/tasks-api/tests/contract/test_search_tasks_contract.py`
- [X] T009 [US1] Carga de SC-001 (10 mil visíveis, primeira página em até 2 s), conferindo o uso dos índices com `EXPLAIN`, em `services/tasks-api/tests/integration/test_search_load.py`
- [X] T010 [P] [US1] App: 1.3 (orientação do TAR 39.06 sem chamar), 1.6, 1.7, 1.8, descarte de resposta de texto antigo, TAR 39.11 e TAR 39.12 em `apps/mobile/src/features/tasks/__tests__/task-search.test.js`

### Implementação

- [X] T011 [US1] Consulta com `scope=mine`, ordem, página e total (`data-model.md`, "Consulta de busca") em `infrastructure/postgres_task_repository.py`
- [X] T012 [US1] `application/search_tasks.py`, com `box`, nomes e fotos que degradam, e a rota em `api/routes/search.py`, registrada antes de `/tasks/{taskId}`
- [X] T013 [US1] Log com contagens e correlação, sem `q`, título nem nome, sem evento de auditoria (D9), com teste em `services/tasks-api/tests/unit/test_logging.py`
- [X] T014 [US1] Tela `apps/mobile/src/app/tasks/search.jsx`, modelo com espera de 400 ms em `features/tasks/search/`, `components/TaskSearchItem` e o campo "Buscar tarefas" em `app/tasks/index.jsx` (DEC-052 q2), limitado a 100 caracteres, o `maxLength` de `q` no contrato
- [X] T015 [US1] **Conferência com o Figma**: TAR 39.01, 39.04, 39.05, 39.06, 39.11 e 39.12, e o campo em TAR 36.01, pelo MCP, com o resultado no PR

**Ponto de verificação**: a busca por texto funciona de ponta a ponta.

---

## Fase 4: História 2 — Só o que a pessoa pode ver (P1)

### Testes

- [X] T016 [US2] Integração de 2.1, 2.2, 2.4 (parte `mine`), 2.6, 2.7, da devolvida visível só a quem criou e de SC-002 (o que a busca devolve é o que `getTask` abre) em `services/tasks-api/tests/integration/test_search_scope.py`
- [X] T017 [US2] **Depois do merge da SPEC-038**: integração de 2.3, 2.4 (parte `team`) e da dependência fora (503) em `services/tasks-api/tests/integration/test_search_team_scope.py`
- [X] T018 [P] [US2] Contrato de 2.5 (403 `TASK_TEAM_NOT_MANAGER`) e 2.8 (nenhum parâmetro amplia o alcance) em `services/tasks-api/tests/contract/test_search_scope_contract.py`
- [X] T019 [P] [US2] App: filtro "Minhas / Equipe" ausente para não gestor (2.5) e presente para gestor em `apps/mobile/src/features/tasks/__tests__/task-search-scope.test.js`

### Implementação

- [X] T020 [US2] **Depois do merge da SPEC-038**: `scope=team` em `search_tasks.py` e no repositório, com `team_scope` da SPEC-038, *fail closed*; juntar as definições repetidas do contrato e renumerar a versão
- [X] T021 [US2] **Depois do merge da SPEC-038**: filtro "Minhas / Equipe" em `features/tasks/components/TaskSearchFilters`, padrão "Minhas", por `getTeamAccess`
- [X] T022 [US2] **Conferência com o Figma**: TAR 39.02 e 39.10, com o resultado no PR

---

## Fase 5: História 3 — Filtrar por status, responsável e prazo (P2)

### Testes

- [X] T023 [US3] Unitário e integração de 3.1, 3.3, 3.4 e 3.5 (inclusive os 400 de `due` com período e de `dueTo` antes de `dueFrom`), com o relógio injetado, em `services/tasks-api/tests/integration/test_search_filters.py`
- [X] T024 [P] [US3] Contrato de `listSearchAssignees` (3.2) e de 3.6 (só filtros; sem nada, 400) em `services/tasks-api/tests/contract/test_search_assignees_contract.py`
- [X] T025 [P] [US3] App: seletor de responsável (3.2), busca só com filtros (3.6) e vazio com "limpar filtros" (3.7) em `apps/mobile/src/features/tasks/__tests__/task-search-filters.test.js`

### Implementação

- [X] T026 [US3] Filtros de status, responsável e prazo, no fuso `TASKS_TIME_ZONE`, em `search_tasks.py` e no repositório
- [X] T027 [US3] `application/list_search_assignees.py` (até 500 ids distintos, nomes de Usuários, filtro em memória) e a rota em `api/routes/search.py`
- [X] T028 [US3] `TaskSearchFilters` e `AssigneeFilterPicker` em `apps/mobile/src/features/tasks/components/`, com o período de datas
- [X] T029 [US3] **Conferência com o Figma**: TAR 39.07, 39.08 e 39.09, com o resultado no PR

---

## Fase 6: Acabamento

- [X] T030 [P] Atualizar `services/tasks-api/README.md` (com a rotina de preenchimento) e `apps/mobile/docs/architecture.md`
- [X] T031 Rodar `ruff`, `pytest` com PostgreSQL, as verificações do app, o lint do contrato e o `quickstart.md`, com o resultado no PR

### Correções da revisão de código (2026-12-19)

- [X] T033 [US1] App: recarregar a busca, com as páginas já abertas, na volta do detalhe e quando a internet volta, e manter a lista, com um aviso, se a recarga falhar; com o aparelho na rede e o servidor fora, manter a falha na tela, sem repetir sozinha (TAR 39.11), em `useTaskSearch.js`, `useConnection.js` e `app/tasks/search.jsx`, com os testes em `task-search.test.js`
- [X] T034 [US3] App: o voltar do Android na escolha do responsável volta aos filtros, e quem deixou de ser gestor volta a "Minhas" também ali; "Tentar novamente" pergunta de novo se a pessoa é gestora (D11), em `app/tasks/search.jsx`, `AssigneeFilterPicker`, `useSearchAssignees.js` e `useTeamAccess.js`, com os testes em `task-search.test.js` e `task-search-scope.test.js`
- [X] T035 App: contar o texto em caracteres, como o servidor, também no mock, e anunciar no próprio campo a data inválida do período, em `task-search-model.js`, `TaskSearchFilters` e `TextField`, com os testes em `task-search-model.test.js` e `task-search.test.js`

---

## Dependências e ordem

- PR em rascunho até o merge da SPEC-036.
- Fase 1 → Fase 2 → US1 → US2 → US3 → Acabamento. T017, T020 e T021 esperam a SPEC-038 e não bloqueiam a US3.
- T003 e T004 antes de T005 e T006; T011 antes de T012.

## Paralelismo

- US1: T008 e T010. US2: T018 e T019. US3: T024 e T025.

## Estratégia

MVP: Fases 1 a 3. Depois a segurança do alcance (US2) e os filtros (US3).
