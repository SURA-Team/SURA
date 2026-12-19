---
description: "Lista de tarefas da SPEC-038 — Painel da equipe"
---

# Tarefas: Painel da equipe

**Entrada**: documentos de desenho em `specs/038-painel-da-equipe/`

**Tarefa no Suricato**: SPEC-038. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/README.md](contracts/README.md) e os três contratos, já alterados nesta branch.

**Testes**: cada cenário de aceite tem ao menos uma tarefa de teste, citada pelo número do cenário. Sem migração nesta spec.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo
- **[História]**: US1 a US4, como no `spec.md`
- `TA` = `services/tasks-api`; `OA` = `services/org-api`; `UA` = `services/users-api`; `APP` = `apps/mobile/src`.

---

## Fase 1: Preparação

- [X] T001 [P] Regenerar os mocks dos três contratos em `infra/compose/mocks/` (ADR-021)
- [X] T002 [P] Acrescentar as três funções da equipe, com o formato do contrato, na fachada e no mock em `apps/mobile/src/services/tasks/`
- [X] T040 Criar o job `python-tasks-api` em `.github/workflows/ci.yml` (filtro de mudanças, PostgreSQL 16, `TASKS_TEST_POSTGRES_URL`, `ruff` e `pytest`), no padrão do `python-chat-api`: o CI ainda não roda o `tasks-api`, e a constituição (VI) exige testes e CI verdes. Se a SPEC-037, a 038 ou a 039 já o tiver criado, só conferir. Commit à parte, porque o gancho do Spec Kit não leva `.github/`

---

## Fase 2: Base (bloqueia todas as histórias)

**⚠️ CRÍTICO**: nenhuma história começa antes desta fase.

- [X] T003 Unidades do gestor em `services/org-api/src/org_api/application/organizational_manager_queries.py`: fonte `sector` pelo principal do setor (`property_sector_manager_repository`, `RN-ORG-114`) e fonte `property` para os setores sem principal próprio (`RN-ORG-115`); adicionais fora (`RN-ORG-116`); propriedade e setor inativos fora; a mesma regra em `resolve` (`resolveOrganizationalManager`), que hoje só olha a propriedade
- [X] T004 Rota `GET /organizational-managers/managed-units` para o token de serviço de `gerenciamento-de-tarefas` em `services/org-api/src/org_api/api/routes/organizational_managers.py`
- [X] T005 [P] Testes de `getOrganizationalManagerUnits` (principal da propriedade, principal do setor que tira o setor do principal da propriedade, `resolveOrganizationalManager` concordando com as unidades, adicionais fora, inativos fora, lista vazia, serviço não autorizado com 403) em `services/org-api/tests/unit/test_managed_units.py` e `services/org-api/tests/contract/test_organizational_manager_units_contract.py`
- [X] T006 [P] Parâmetro `sectorId` (até 50, só com `propertyId`) de `listUserDirectory` na rota e na consulta do `users-api` (`services/users-api/src/users_api/`), com teste em `services/users-api/tests/contract/test_user_directory_sector_contract.py`
- [X] T007 Porta e cliente `getOrganizationalManagerUnits` em `services/tasks-api/src/tasks_api/application/ports/managed_units.py` e `infrastructure/clients/org_api_managed_units.py`, e a consulta por propriedade e setores em `infrastructure/clients/users_api_directory.py`
- [X] T008 Equipe do gestor (unidades, pessoas ativas, sem o próprio gestor, `canAssign`) em `services/tasks-api/src/tasks_api/application/team_scope.py`, com *fail closed* em 503
- [X] T009 [P] Código `TASK_TEAM_NOT_MANAGER` e schemas novos em `services/tasks-api/src/tasks_api/api/errors.py` e `api/schemas.py`
- [X] T010 Testes da equipe (casos de borda do próprio gestor, saída por transferência ou troca do principal, FR-009; dependência fora dá 503) em `services/tasks-api/tests/unit/test_team_scope.py`

**Ponto de verificação**: a equipe é derivada nos três serviços, com testes.

---

## Fase 3: História 1 — Ver a situação da equipe (P1) 🎯 MVP

**Teste independente**: gestor com três pessoas, tarefas e lembretes em vários status.

### Testes

- [X] T011 [P] [US1] Testes unitários dos indicadores (1.2, 1.3, SC-003, arredondamento e `on_time` com e sem hora) em `services/tasks-api/tests/unit/test_team_indicators.py`
- [X] T012 [US1] Testes de integração de 1.1, 1.2, 1.3, 1.5 (SC-002), 1.7 e dos casos de borda (devolvida, passada ao gestor, atribuída por alguém de fora e da equipe para fora) em `services/tasks-api/tests/integration/test_team_panel.py`
- [X] T013 [P] [US1] Testes de contrato de `getTeamAccess` e `getTeamPanel`, inclusive 1.4 e 1.6 (403), em `services/tasks-api/tests/contract/test_team_panel_contract.py`
- [X] T014 [US1] Teste de carga de SC-001 (50 pessoas, 2.000 abertas, até 3 s) em `services/tasks-api/tests/integration/test_team_panel_load.py`
- [X] T015 [P] [US1] Testes da tela: indicadores e pessoas sem ranking (1.4), "sem dado" (1.3), zeros (1.7) e acesso direto de não gestor com o TAR 38.06 (1.6) em `apps/mobile/src/features/tasks/__tests__/team-panel.test.js`

### Implementação

- [X] T016 [P] [US1] Funções `concluded_on_time` e `on_time_percent` em `services/tasks-api/src/tasks_api/domain/team_indicators.py`
- [X] T017 [US1] Consulta agregada por `assignee_id` (`data-model.md`, "Consulta agregada da equipe") em `services/tasks-api/src/tasks_api/infrastructure/postgres_task_repository.py`
- [X] T018 [US1] `get_team_access.py` e `get_team_panel.py` em `services/tasks-api/src/tasks_api/application/`, com nome, foto e cargo (degradam com serviço fora) e sem ordem por desempenho (FR-005)
- [X] T019 [US1] Rotas em `services/tasks-api/src/tasks_api/api/routes/team.py`, registradas antes de `/tasks/{taskId}`, e log sem nomes nem títulos (D12), com teste em `services/tasks-api/tests/unit/test_logging.py`
- [X] T020 [US1] Tela `apps/mobile/src/app/tasks/team/index.jsx` e o modelo em `apps/mobile/src/features/tasks/team/`, com os estados carregando, vazio, erro, sem permissão e sem conexão (hora da última atualização, TAR 38.05)
- [X] T021 [US1] **Conferência com o Figma**: TAR 38.01, 38.03, 38.05 e 38.06 e os demais frames do painel no `spec.md`, pelo MCP, com o resultado no PR

**Ponto de verificação**: o painel funciona pela rota.

---

## Fase 4: História 2 — Ver as tarefas de uma pessoa (P1)

**Teste independente**: o gestor abre uma pessoa e o detalhe; tenta concluir pela API e é recusado.

### Testes

- [X] T022 [US2] Testes de integração de 2.1, 2.2, 2.3 (409 `TASK_ACTION_NOT_ALLOWED` em `updateTask`, `changeTaskStatus` e `returnTask`), 2.4, 2.5 (404), FR-006 (404 e `TaskAccessDenied`) e Estrutura ou Usuários fora (503) em `services/tasks-api/tests/integration/test_team_member_tasks.py`
- [X] T023 [P] [US2] Teste de contrato de `listTeamMemberTasks` em `services/tasks-api/tests/contract/test_team_member_tasks_contract.py`
- [X] T024 [P] [US2] Testes da tela da pessoa e do detalhe sem ações (2.3) e com as ações de quem criou (2.4) em `apps/mobile/src/features/tasks/__tests__/team-member.test.js`

### Implementação

- [X] T025 [US2] Terceira via de leitura (gestor, só leitura, *fail closed*) em `services/tasks-api/src/tasks_api/application/visible_task.py`, sem abrir ação nova em `domain/task_actions.py`
- [X] T026 [US2] `list_team_member_tasks.py` com grupos e ordem de `listMyTasks`, a consulta no repositório e a rota em `api/routes/team.py`
- [X] T027 [US2] Tela `apps/mobile/src/app/tasks/team/[userId].jsx` (grupos por prazo e concluídas recolhidas), abrindo o detalhe existente
- [X] T028 [US2] **Conferência com o Figma**: TAR 38.11 a 38.14, com o resultado no PR

---

## Fase 5: História 3 — Atribuir tarefa a alguém da equipe (P2)

- [X] T029 [US3] Testes de integração de 3.2 e de 3.3 (`canAssign` falso e `createTask` recusa) em `services/tasks-api/tests/integration/test_team_assign.py`
- [X] T030 [P] [US3] Testes do app de 3.1 e 3.3 (aviso do TAR 38.16) em `apps/mobile/src/features/tasks/__tests__/team-assign.test.js`
- [X] T031 [US3] "Atribuir tarefa" na pessoa e `apps/mobile/src/app/tasks/new.jsx` aceitando o responsável já escolhido (TAR 38.15); indisponível sem conexão (TAR 38.05)
- [X] T032 [US3] **Conferência com o Figma**: TAR 38.15 e 38.16, com o resultado no PR

---

## Fase 6: História 4 — Filtrar por propriedade e setor (P3)

- [X] T033 [US4] Testes de integração e contrato de 4.1 e 4.2 (unidade que não é do gestor devolve 400) em `services/tasks-api/tests/integration/test_team_filter.py` e `tests/contract/test_team_panel_contract.py`
- [X] T034 [P] [US4] Testes do filtro no app, que não aparece com uma unidade só (4.3), em `apps/mobile/src/features/tasks/__tests__/team-filter.test.js`
- [X] T035 [US4] `propertyId` e `sectorId` em `get_team_panel.py` e o filtro em `apps/mobile/src/features/tasks/team/`
- [X] T036 [US4] **Conferência com o Figma**: TAR 38.08 a 38.10, com o resultado no PR

---

## Fase 7: Entrada no menu e acabamento

- [X] T037 Entrada do gestor por `getTeamAccess`, abaixo de Minhas tarefas (TAR 38.07, D11): feita depois do merge da SPEC-037, em `AppHeader` e `features/tasks/team/useTeamAccess.js`; teste em `apps/mobile/src/features/tasks/__tests__/team-panel.test.js` (1.6)
- [X] T038 [P] Atualizar os `README.md` de `tasks-api` e `org-api` e `apps/mobile/docs/architecture.md`
- [X] T039 Rodar `ruff` e `pytest` dos três serviços, as verificações do app, o lint dos contratos e o `quickstart.md`, com o resultado no PR

---

## Dependências e ordem

- Implementação só depois do merge da SPEC-013 e da SPEC-009 (já na `dev`); o PR fica em rascunho até o merge da SPEC-036.
- Fase 1 → Fase 2 → US1 → US2 → US3 → US4 → Fase 7.
- T003 antes de T004; T007 antes de T008; T016 e T017 antes de T018.
- US3 e US4 dependem da US1; US2 só da Fase 2.

## Paralelismo

- Fase 2: T005, T006 e T009. US1: T011, T013, T015 e T016.

## Estratégia

MVP: Fases 1 a 3. Depois US2, US3 e US4, cada uma testável sozinha.
