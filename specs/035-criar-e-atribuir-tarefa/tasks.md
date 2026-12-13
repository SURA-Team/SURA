---

description: "Lista de tarefas para implementar a SPEC-035 — Criar e atribuir tarefa"
---

# Tarefas: Criar e atribuir tarefa

**Entrada**: documentos de desenho em `specs/035-criar-e-atribuir-tarefa/`

**Tarefa no Suricato**: SPEC-035. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md) (D1 a D15), [data-model.md](data-model.md), [contracts/README.md](contracts/README.md) e o [Contrato OpenAPI de Gerenciamento de Tarefas](../../docs/04-contratos/openapi/gerenciamento-de-tarefas.openapi.yaml).

**Testes**: cada cenário de aceite do spec.md tem ao menos uma tarefa de teste automatizado. Os casos por cenário e por camada estão em [contracts/README.md](contracts/README.md), seção "Casos de teste por cenário". Quando o cenário não puder ser automatizado, a tarefa descreve a verificação manual, e o resultado vai na descrição do PR (princípio VI da constituição).

**Organização**: as tarefas são agrupadas por história de usuário, na ordem de entrega do plano: histórias 1, 2 e 4, depois a inativação, a transferência e a guarda (FR-016 a FR-018), e por fim a parte da história 3 que é desta spec (D9).

**Nível de detalhe**: para um dev júnior, por decisão do Tech Lead (plan.md, "Dev dono"). Cada tarefa diz os arquivos que cria ou altera, o que copiar de outro serviço e os testes que escreve. Em caso de dúvida, a resposta vem do plano: a dúvida que o plano não responde vai ao Tech Lead como proposta de ajuste do `plan.md`.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (US1, US2, US3 e US4, do spec.md)
- Os caminhos são relativos à raiz do repositório

## Convenções desta spec

- **Serviço novo**: `services/tasks-api/`, pacote `tasks_api`, porta interna 8050, banco `sura_tarefas`, identificador `gerenciamento-de-tarefas` (D1).
- **Serviço de referência**: o `chat-api` (`services/chat-api/`) é o modelo mais recente de serviço com clientes internos, reconciliação, catálogo e testes de cobertura do contrato. O `org-api` é o modelo da identidade e das permissões. Copie e adapte; não importe código de outro serviço.
- **Mensagens, comentários e logs** em português do Brasil. Identificadores de código em inglês, como no resto do repositório.
- **Testes de integração** usam o PostgreSQL do Compose pela variável `TASKS_TEST_POSTGRES_URL` e são pulados sem ela, como no `chat-api` (`services/chat-api/tests/support/chat_database.py`). Na entrega, eles rodam e não podem aparecer como pulados (quickstart.md, seção 1).
- **Commits**: um por tarefa ou grupo pequeno de tarefas, citando `SPEC-035` e o identificador da tarefa (ex.: `feat(tasks-api): T013 regras da tarefa no domínio (SPEC-035)`).

---

## Fase 1: Preparação (esqueleto do `tasks-api`)

**Objetivo**: o serviço novo existe, sobe e responde à verificação de saúde, sem regra de negócio.

- [X] T001 Criar `services/tasks-api/pyproject.toml` copiando o de `services/chat-api/pyproject.toml`: nome `tasks-api`, pacote `tasks_api` em `src/`, as mesmas dependências (FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, psycopg 3, httpx, uvicorn e `sura-common`) e a mesma configuração do ruff e do pytest. Nenhuma dependência nova (plan.md, "Contexto técnico"). Criar também `services/tasks-api/src/tasks_api/__init__.py` e as pastas `tests/unit`, `tests/contract`, `tests/integration` e `tests/support`, cada uma com `__init__.py` se o `chat-api` tiver
- [X] T002 [P] Criar `services/tasks-api/src/tasks_api/settings.py` no modelo de `services/chat-api/src/chat_api/settings.py`, com: `DATABASE_URL`, `TASKS_PURGE_DATABASE_URL`, `AUTH_API_BASE_URL`, `USERS_API_BASE_URL`, `ORG_API_BASE_URL`, `FILES_API_BASE_URL`, os tempos limite das chamadas, `SURA_ENVIRONMENT`, `TASKS_TIME_ZONE` (padrão `America/Sao_Paulo`, D7), `TASKS_RECONCILIATION_INTERVAL_SECONDS` (padrão 900, D10) e `TASKS_RETENTION_YEARS` (padrão 5, D14). Teste em `services/tasks-api/tests/unit/test_settings.py`: os padrões, a leitura do ambiente e a recusa de fuso inválido
- [X] T003 [P] Copiar de `services/chat-api/src/chat_api/infrastructure/` para `services/tasks-api/src/tasks_api/infrastructure/` os arquivos `json_logging.py`, `clients/circuit_breaker.py`, `clients/dependency_failure_log.py` e `clients/internal_http.py`, trocando os nomes do serviço. Copiar e adaptar os testes unitários correspondentes para `services/tasks-api/tests/unit/test_logging.py` e `services/tasks-api/tests/unit/test_circuit_breaker.py`
- [X] T004 [P] Criar `services/tasks-api/alembic.ini` e `services/tasks-api/alembic/env.py` no modelo do `chat-api`, lendo a URL de `DATABASE_URL`, e as pastas `services/tasks-api/src/tasks_api/infrastructure/database/` com `base.py` e `session.py` copiados do `chat-api`
- [X] T005 Criar `services/tasks-api/src/tasks_api/main.py` e `services/tasks-api/src/tasks_api/api/errors.py` no modelo do `chat-api`: fábrica da aplicação, prefixo `/api/v1`, propagação do `X-Correlation-ID`, envelope de erro do `sura-common`, `VALIDATION_ERROR` 400 do ADR-011 e a rota de saúde. Teste em `services/tasks-api/tests/contract/test_health_contract.py`, copiado do `chat-api` (depende de T001 a T004)
- [X] T006 [P] Criar `infra/docker/tasks-api.Dockerfile` copiando `infra/docker/chat-api.Dockerfile`, com a porta 8050 e o pacote `tasks_api`

**Ponto de verificação**: `python -m ruff check services/tasks-api/src services/tasks-api/tests` e `python -m pytest services/tasks-api` passam.

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: banco, domínio, identidade, permissões, auditoria e Compose prontos. Nenhuma operação do contrato ainda.

**⚠️ CRÍTICO**: nenhuma história de usuário começa antes de esta fase terminar.

### Banco de dados (D12)

- [X] T007 Acrescentar os papéis `sura_tarefas_app` e `sura_tarefas_expurgo` no init do PostgreSQL, em `infra/compose/postgres/init/02-papeis-de-tarefas.sh` (novo), com `LOGIN`, `CONNECT` só no banco `sura_tarefas` e as senhas `TAREFAS_APP_DB_PASSWORD` e `TAREFAS_EXPURGO_DB_PASSWORD`, sem permissão em tabela (as permissões vêm da migração, T010). Acrescentar as duas senhas a `infra/compose/.env.example`, ao lado de `TAREFAS_DB_PASSWORD`, com o comentário de que o init só roda com o volume vazio (`docker compose down -v`)
- [X] T008 [P] Criar os modelos SQLAlchemy em `services/tasks-api/src/tasks_api/infrastructure/database/models.py`: a tabela `tasks` com todas as colunas de `data-model.md` (`tasks.id`, `tasks.title`, `tasks.description`, `tasks.status`, `tasks.created_by`, `tasks.assignee_id`, `tasks.assignee_property_id`, `tasks.assignee_sector_id`, `tasks.created_by_property_id`, `tasks.created_by_sector_id`, `tasks.due_date`, `tasks.due_time`, `tasks.source_type`, `tasks.source_conversation_id`, `tasks.source_message_id`, `tasks.idempotency_key`, `tasks.created_at`, `tasks.updated_at`, `tasks.completed_at`, `tasks.deleted_at` e `tasks.deletion_reason`) e a tabela `task_history` com as de `data-model.md` (`task_history.id`, `task_history.task_id`, `task_history.action`, `task_history.actor_type`, `task_history.actor_id`, `task_history.occurred_at`, `task_history.changes`, `task_history.reason` e `task_history.correlation_id`), com os tipos, a nulidade, as restrições e os índices da seção "Restrições e índices" de `data-model.md`
- [X] T009 Criar a migração `services/tasks-api/alembic/versions/20261204_tar001a_create_tasks.py` com as duas tabelas, as restrições `unique (created_by, idempotency_key)` e os `check` de `data-model.md` (`tasks.status`, `tasks.source_type` com as duas colunas de origem, `tasks.due_time` só com `tasks.due_date` e `task_history.actor_id` obrigatório com `task_history.actor_type = user`), o índice parcial em `tasks.assignee_id`, o índice em `tasks.created_by` e o índice em `coalesce(completed_at, deleted_at)`. A chave estrangeira `task_history.task_id` é sem cascata (depende de T008)
- [X] T010 Na mesma migração de T009, dar as permissões da seção "Papéis de banco" de `data-model.md`: `sura_tarefas_app` com `SELECT`, `INSERT` e `UPDATE` em `tasks` e só `SELECT` e `INSERT` em `task_history`; `sura_tarefas_expurgo` com `SELECT` e `DELETE` nas duas tabelas. Os `GRANT` só rodam se o papel existir (`DO $$ ... IF EXISTS ...`), para a migração funcionar em bancos de teste sem os papéis
- [X] T011 [P] Teste unitário da migração em `services/tasks-api/tests/unit/test_alembic_migrations.py`, no modelo de `services/org-api/tests/unit/test_AlembicMigrations.py`: uma única cabeça e `downgrade` que apaga as tabelas (depende de T009)
- [X] T012 [P] Teste de integração das restrições em `services/tasks-api/tests/integration/test_database_constraints.py`: a chave de idempotência repetida pelo mesmo criador é recusada e por criadores diferentes é aceita; `status` fora de `todo`, `inProgress` e `done` é recusado; `source_type` sem as duas colunas de origem é recusado; `due_time` sem `due_date` é recusado; item de histórico com `actor_type = user` sem `actor_id` é recusado (depende de T009)

### Domínio (sem banco nem HTTP)

- [X] T013 [P] Criar `services/tasks-api/src/tasks_api/domain/permissions.py` com `TASKS_CREATE = "tasks.tasks.create"`, `TASKS_READ = "tasks.tasks.read"` e a lista do catálogo `tasks`, sem escopo (D3), no modelo de `services/chat-api/src/chat_api/domain/permissions.py`. Teste em `services/tasks-api/tests/unit/test_permissions.py`
- [X] T014 [P] Criar `services/tasks-api/src/tasks_api/domain/task.py` com a entidade `Task` e as regras puras:
  - `normalize_title`: retira os espaços das pontas, recusa vazio, só espaços ou com quebra de linha, e acima do limite de `data-model.md` (`tasks.title`) (FR-001 e FR-002);
  - `normalize_description`: vazia vira nula, limite de `data-model.md` (`tasks.description`);
  - `due_time` só com `due_date` (`data-model.md`, `tasks.due_time`);
  - `is_reminder(created_by, assignee_id)`: verdadeiro quando são iguais (D6);
  - `is_overdue(task, now, time_zone)`: regra de `overdue` da seção "Derivados" de `data-model.md` (D7);
  - toda tarefa nasce `todo` (FR-003).
- [X] T015 [P] Testes unitários de T014 em `services/tasks-api/tests/unit/test_task.py`: título com espaços nas pontas é aparado; vazio, só espaços e com quebra de linha são recusados (cenário 1.3 e caso de borda "Título com espaços só"); lembrete com responsável ausente ou igual a quem cria (cenários 2.5 e 2.6); `overdue` com prazo de ontem, hoje sem hora, hoje com hora passada e futura, no fuso `America/Sao_Paulo`, e tarefa `done` nunca atrasada (cenário 2.8)
- [X] T016 [P] Criar `services/tasks-api/src/tasks_api/domain/history.py`: as ações (`created`, `assignee_changed_by_system` e `deleted_by_system`), os tipos de autor (`user` e `system`), os motivos (`assignee_inactivated` e `assignee_transferred`) e as funções que montam `changes` como lista de `{ "field", "from", "to" }`, conforme `data-model.md` (`task_history.action`, `task_history.actor_type`, `task_history.changes` e `task_history.reason`). Na criação, a origem entra só com `type`, `conversationId` e `messageId` (cenário 4.4). Teste em `services/tasks-api/tests/unit/test_history.py`, conferindo que nenhum texto além dos campos da tarefa entra em `changes`
- [X] T017 [P] Criar `services/tasks-api/src/tasks_api/domain/audit.py` com as ações de auditoria `TaskCreated`, `TaskAssigneeChangedBySystem`, `ReminderDeletedBySystem` e `TasksPurged` (categoria `registration_changes`) e `TaskAccessDenied` (categoria `security`), no modelo de `services/chat-api/src/chat_api/domain/audit.py`. Os eventos levam identificadores, nunca título nem descrição (D12). Teste em `services/tasks-api/tests/unit/test_audit.py`

### Aplicação e infraestrutura comuns

- [X] T018 [P] Criar as portas em `services/tasks-api/src/tasks_api/application/ports/`: `repositories.py` (tarefas, histórico e unidade de trabalho), `permission_resolver.py`, `audit_trail.py`, `user_directory.py` (`lookup` e `list_by_property`), `job_titles.py`, `photo_urls.py` e `organizational_manager.py`, no modelo de `services/chat-api/src/chat_api/application/ports/`. Criar `services/tasks-api/src/tasks_api/application/errors.py` com os erros de aplicação (validação, não encontrada, sem permissão e dependência indisponível)
- [X] T019 [P] Copiar `services/org-api/src/org_api/infrastructure/clients/auth_api_permission_resolver.py` para `services/tasks-api/src/tasks_api/infrastructure/clients/auth_api_permission_resolver.py`: confere o token em `GET /auth/me/permissions`, lê o `sub` e as permissões, e falha fechado com 503 quando a Auth API não responde (D3). Copiar e adaptar o teste para `services/tasks-api/tests/unit/test_auth_api_permission_resolver.py`
- [X] T020 Criar em `services/tasks-api/src/tasks_api/api/dependencies.py` a dependência `require_permission(permission)` no modelo do `org-api`: sem token ou token inválido, 401; sem a permissão, 403 `FORBIDDEN` com `details.requiredPermission` (ADR-019); Auth API indisponível, 503. Registrar a leitura recusada no `access_audit`, como em `services/chat-api/src/chat_api/api/access_audit.py` (depende de T019)
- [X] T021 [P] Copiar `structured_log_audit_trail.py` e `in_memory_audit_trail.py` de `services/chat-api/src/chat_api/infrastructure/audit/` para `services/tasks-api/src/tasks_api/infrastructure/audit/`, usando as ações de T017. Teste em `services/tasks-api/tests/unit/test_structured_log_audit_trail.py`: o evento sai em JSON, com o identificador de correlação, sem título nem descrição
- [X] T022 Criar os repositórios PostgreSQL em `services/tasks-api/src/tasks_api/infrastructure/postgres_task_repository.py`, `services/tasks-api/src/tasks_api/infrastructure/postgres_history_repository.py` e `services/tasks-api/src/tasks_api/infrastructure/postgres_unit_of_work.py`, no modelo dos do `chat-api`. O repositório do histórico só tem `add` e leituras: nenhum método de alteração ou exclusão. Teste em `services/tasks-api/tests/integration/test_repositories.py`: grava e lê uma tarefa com o histórico na mesma transação, e um erro desfaz os dois (depende de T009 e T018)
- [X] T023 [P] Criar `services/tasks-api/src/tasks_api/register_permission_catalog.py` no modelo de `services/org-api/src/org_api/register_permission_catalog.py`: envia o catálogo `tasks` com as duas permissões, sem escopo, em `PUT /permission-catalogs/tasks` do Serviço de Usuários (D3). Teste em `services/tasks-api/tests/unit/test_register_permission_catalog.py`, no modelo do teste do `chat-api`
- [X] T024 Criar o apoio dos testes em `services/tasks-api/tests/support/`: `tasks_app.py` (aplicação com identidade e permissões falsas, no modelo de `services/chat-api/tests/support/chat_app.py`), `tasks_database.py` (banco de teste por `TASKS_TEST_POSTGRES_URL`, no modelo de `chat_database.py`) e `stubs.py` (diretório de Usuários, cargos, fotos e gestor em memória). Criar `services/tasks-api/tests/conftest.py` (depende de T020 e T022)
- [X] T025 Criar `services/tasks-api/tests/contract/test_contract_coverage.py` no modelo de `services/chat-api/tests/contract/test_contract_coverage.py`, apontando para `docs/04-contratos/openapi/gerenciamento-de-tarefas.openapi.yaml`: toda operação do contrato tem rota com o mesmo `operationId`, e nenhuma rota fora do contrato existe. Ele falha até as Fases 3 e 4 criarem as três rotas; marque os `operationId` ainda não implementados como esperados de falhar (`xfail`) e retire a marca em cada tarefa que criar a rota (depende de T005)

### Permissões para todos os perfis (D3, no `users-api`)

- [X] T026 Criar o comando `services/users-api/src/users_api/grant_permissions_to_all_roles.py` (`python -m users_api.grant_permissions_to_all_roles`): acrescenta `tasks.tasks.create` e `tasks.tasks.read` a todos os perfis existentes, sem retirar nenhuma permissão; não muda o perfil que já tem as duas; gera um evento de auditoria por perfil alterado, como a alteração de perfil em Vínculos → Perfis; e falha com mensagem clara se o catálogo `tasks` ainda não foi registrado. Reaproveite o serviço de perfis que a rota `PUT /roles/{code}/permissions` já usa em `services/users-api/src/users_api/`
- [X] T027 [P] Testes de T026: unitário em `services/users-api/tests/unit/test_GrantPermissionsToAllRoles.py` (acrescenta sem retirar, um evento por perfil alterado, nada muda na segunda execução, catálogo ausente) e de integração em `services/users-api/tests/integration/test_PostgresGrantPermissionsToAllRoles.py` (dois perfis no banco, duas execuções). Caso "Permissões (D3)" de contracts/README.md
- [X] T028 [P] Acrescentar `tasks.tasks.create` e `tasks.tasks.read` aos perfis locais em `services/users-api/src/users_api/seed_local.py` e ajustar `services/users-api/tests/unit/test_SeedLocal.py`

### Ambiente local (Compose)

- [X] T029 Acrescentar ao `infra/compose/docker-compose.yml`, no modelo dos serviços do Chat: `tasks-api-init` (migrações com `sura_tarefas`), `tasks-api` (porta 8050, `DATABASE_URL` com `sura_tarefas_app`, `TASKS_PURGE_DATABASE_URL` com `sura_tarefas_expurgo` e as URLs de Auth, Usuários, Estrutura e Arquivos) e `tasks-api-catalogo` (`python -m tasks_api.register_permission_catalog`). Acrescentar o `tasks-api-catalogo` ao `depends_on` da `users-api-carga`, para a carga local conceder as permissões depois do registro (depende de T006, T007 e T023)
- [X] T030 [P] Acrescentar a rota `/api/v1/tasks` em `infra/compose/gateway/nginx.conf`, no modelo da rota do Chat, apontando para `tasks-api:8050`
- [X] T031 [P] Acrescentar o simulador `mock-tarefas` (Prism) ao `infra/compose/docker-compose.yml`, com `/contratos/gerenciamento-de-tarefas.openapi.yaml`, no modelo do `mock-chat`, e o proxy `mock-tarefas` em `infra/compose/mocks/toxiproxy.json`, na porta 8671 (a 8670 é do `mock-chat`)

**Ponto de verificação**: `docker compose down -v` e `docker compose up` sobem o `tasks-api` saudável, o catálogo é registrado e os perfis locais têm as duas permissões. Os testes das Fases 1 e 2 passam.

---

## Fase 3: História de usuário 1 - Criar um lembrete para mim (Prioridade: P1) 🎯 MVP

**Objetivo**: o colaborador cria um lembrete só com título, ou com descrição e prazo, e só ele o vê.

**Teste independente**: criar um lembrete só com título e outro com descrição e prazo; o `getTask` por quem criou devolve 200, e por outra pessoa, 404 `TASK_NOT_FOUND` (quickstart.md, seção 2, passo 1).

### Testes da história de usuário 1 (ao menos um por cenário de aceite) ⚠️

> **Escreva estes testes PRIMEIRO e confirme que eles FALHAM antes da implementação.**

- [X] T032 [P] [US1] Teste de contrato de `createTask` para o lembrete em `services/tasks-api/tests/contract/test_create_reminder_contract.py`, validando a resposta contra o contrato oficial: só `title` dá 201, `status = todo`, `reminder = true`, `assigneeId = createdById` e sem `dueDate` (cenário 1.1); com `description`, `dueDate` e com e sem `dueTime` dá 201 com os mesmos valores (cenário 1.2); `title` ausente, vazio ou só com espaços dá 400 `VALIDATION_ERROR` com `details.field = title` (cenário 1.3); `dueTime` sem `dueDate` dá 400; sem `Idempotency-Key` dá 400
- [X] T033 [P] [US1] Teste de contrato de `getTask` em `services/tasks-api/tests/contract/test_get_task_contract.py`: quem criou o lembrete recebe 200; outra pessoa, inclusive o gestor organizacional de quem criou, recebe 404 `TASK_NOT_FOUND`, igual ao de uma tarefa inexistente (cenário 1.4); `taskId` com formato inválido dá 400
- [X] T034 [P] [US1] Teste de contrato das permissões em `services/tasks-api/tests/contract/test_permissions_contract.py`: sem `tasks.tasks.create`, `createTask` dá 403 `FORBIDDEN` com `details.requiredPermission = tasks.tasks.create` e nada é gravado; sem `tasks.tasks.read`, `getTask` dá 403; Auth API indisponível dá 503; sem token dá 401. Caso de borda "Perfil sem a permissão"
- [X] T035 [P] [US1] Teste de integração em `services/tasks-api/tests/integration/test_create_reminder.py`: o lembrete com prazo e hora é gravado com `due_date` e `due_time` corretos (cenário 1.2), e o `getTask` por outra pessoa grava o evento `TaskAccessDenied` (cenário 1.4)

### Implementação da história de usuário 1

- [X] T036 [US1] Implementar o caso de uso `CreateTask` em `services/tasks-api/src/tasks_api/application/create_task.py`, só com o caminho do lembrete: normaliza com o domínio (T014); responsável ausente ou igual a quem cria vira lembrete (D6), sem consultar Usuários (D5), com `assignee_property_id` e `assignee_sector_id` nulos, que a reconciliação preenche (Fase 6); grava a tarefa e o item `created` do histórico (T016) na mesma transação; emite `TaskCreated` depois do commit. A atribuição a colega entra na Fase 4 (depende de T014, T016, T018 e T022)
- [X] T037 [US1] Acrescentar a idempotência a `CreateTask` (D8): antes de gravar, procura a tarefa pela dupla (`created_by`, `idempotency_key`) e, se existir, devolve a tarefa com a indicação "repetida", sem novo histórico nem auditoria; se dois pedidos chegarem juntos e o `unique` recusar o segundo, lê e devolve a tarefa do primeiro (depende de T036)
- [X] T038 [US1] Implementar o caso de uso `GetTask` em `services/tasks-api/src/tasks_api/application/get_task.py` (D4): devolve a tarefa só para quem criou e para o responsável, com `deleted_at` nulo; para os demais e para a inexistente, erro "não encontrada"; quando a tarefa existe e quem pede não a vê, emite `TaskAccessDenied`
- [X] T039 [US1] Criar os schemas Pydantic de `TaskInput`, `Task` e `TaskEnvelope` em `services/tasks-api/src/tasks_api/api/schemas.py`, iguais aos do contrato (campos em `camelCase`, `additionalProperties: false` com `extra="forbid"`), e o apresentador que calcula `reminder` e `overdue` (T014) com `TASKS_TIME_ZONE`
- [X] T040 [US1] Criar as rotas `POST /tasks` (`createTask`, permissão `tasks.tasks.create`, cabeçalho `Idempotency-Key` obrigatório de 1 a 255 caracteres, 201 na criação e 200 na repetição) e `GET /tasks/{taskId}` (`getTask`, permissão `tasks.tasks.read`, 404 `TASK_NOT_FOUND`) em `services/tasks-api/src/tasks_api/api/routes/tasks.py`, e registrá-las em `main.py`. Retirar o `xfail` dessas operações em T025 (depende de T020, T036 a T039)

### Aplicativo — formulário (história 1)

- [X] T041 [P] [US1] Criar a fachada do serviço de Tarefas em `apps/mobile/src/services/tasks/tasks-service.js`, `apps/mobile/src/services/tasks/tasks-service.api.js` e `apps/mobile/src/services/tasks/tasks-service.mock.js`, no modelo de `apps/mobile/src/services/chat/`: `createTask(input, idempotencyKey)` e `getTask(id)`. O mock cria e guarda em memória, respeita a chave de idempotência e segue o contrato. Documentar o mock em `apps/mobile/docs/mocks.md`. Teste em `apps/mobile/src/services/__tests__/tasks-service.test.js`: a mesma chave devolve a mesma tarefa no mock, e a fachada real envia o cabeçalho `Idempotency-Key`
- [X] T042 [P] [US1] Criar o modelo do formulário em `apps/mobile/src/features/tasks/task-form-model.js`: estado inicial, título de uma linha (troca quebra de linha por espaço), validação do título vazio ou só com espaços, montagem do corpo do pedido (sem campos vazios) e a chave do pedido gerada (UUID v4) ao abrir o formulário e mantida nas novas tentativas (D8); a conversão do prazo digitado (`DD/MM/AAAA` e `HH:MM`) para `dueDate` e `dueTime`, recusando data ou hora inexistente e hora sem data (D15). Teste em `apps/mobile/src/features/tasks/__tests__/task-form-model.test.js`, com 31/02, 24:00 e hora sem data
- [X] T043 [US1] Criar a tela `apps/mobile/src/app/tasks/new.jsx` e o layout `apps/mobile/src/app/tasks/_layout.jsx`, com os componentes do Design System já existentes (`TextField`, `Button` e `InlineNotice`): título, descrição, responsável (nesta história, sempre "Eu (lembrete)") e prazo com hora opcional. O prazo é um `TextField` com máscara `DD/MM/AAAA` e outro, opcional, com `HH:MM`, com validação no campo (data ou hora inexistente, hora sem data) e conversão para `dueDate` e `dueTime` no modelo do formulário (D15). Estados da spec ("Estados das telas"), com os frames 35.01 a 35.09, 35.16, 35.20 e 35.21: inicial, erro de validação no título mantendo os outros campos, salvando com o botão indisponível, erro do servidor com "Tentar de novo", offline com salvar indisponível e o aviso, e sem permissão. Prazo no passado (frame 35.04): uma data anterior a hoje, ou uma hora que já passou no dia de hoje, mostra o aviso de que a tarefa vai nascer atrasada e não impede salvar; o aviso usa o relógio do aparelho só para avisar, e o `overdue` que vale é o da resposta do servidor (princípio VIII). No sucesso, o aviso flutuante, como o do Chat (`apps/mobile/src/features/chat/components/ChatParts/`), e a volta para a tela de origem (plan.md, "Pendências", UX/UI). Sem `tasks.tasks.create` (`useUserPermissions`), a rota mostra o aviso de acesso negado; o 403 do servidor mostra o mesmo aviso (depende de T041 e T042)
- [X] T044 [P] [US1] Testes da tela em `apps/mobile/src/features/tasks/__tests__/create-reminder.test.js`, com React Native Testing Library: só título salva, mostra o aviso flutuante e volta para a tela anterior (cenários 1.1 e 1.5, DEC-034 q2); com descrição e prazo, com e sem hora, envia os valores (cenário 1.2); título vazio mostra o aviso no campo e mantém descrição e prazo (cenário 1.3); data de ontem, ou de hoje com hora passada, mostra o aviso de prazo no passado e salva normalmente, e data de hoje sem hora não mostra o aviso (cenário 2.8, estado "Prazo no passado"); toque duplo em salvar chama `createTask` uma vez; erro do servidor e falta de conexão mantêm o que foi digitado e a nova tentativa usa a mesma chave; sem permissão mostra o aviso de acesso negado (casos de borda)
- [x] T095 [US1] Conferir as telas da história de usuário 1 com os frames das telas desta história, na tabela de telas do spec.md, pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

**Ponto de verificação**: a história 1 funciona sozinha, pelo aplicativo com o mock e pela API local.

---

## Fase 4: História de usuário 2 - Atribuir uma tarefa a um colega (Prioridade: P1)

**Objetivo**: o colaborador escolhe um colega ativo da mesma propriedade, com nome, foto e cargo, e só quem criou e o responsável veem a tarefa.

**Teste independente**: com A e B da mesma propriedade e C de outra, A atribui a B; B vê, C não; a atribuição a C direto na API é recusada (quickstart.md, seção 2, passos 2 a 4).

### Acréscimos nos serviços existentes (contratos já alterados nesta branch)

- [X] T045 [US2] No `users-api`, acrescentar o parâmetro opcional `propertyId` a `listUserDirectory` (`GET /users/directory`): só os ativos cujo vínculo oficial vigente é dessa propriedade, com a mesma ordem e a mesma busca; propriedade sem colaboradores ou inexistente devolve lista vazia. Alterar `services/users-api/src/users_api/api/routes.py`, `services/users-api/src/users_api/application/chat_directory_queries.py`, a porta `services/users-api/src/users_api/application/ports/chat_directory.py` e a consulta em `services/users-api/src/users_api/infrastructure/postgres_chat_directory.py`, conforme o [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml)
- [X] T046 [US2] No `users-api`, acrescentar o campo opcional `sectorId`, do vínculo oficial vigente, a cada item de `listUserDirectory` e `lookupUserDirectory` (`UserDirectoryEntry`), em `services/users-api/src/users_api/api/schemas.py` e na consulta de `postgres_chat_directory.py` (depende de T045, mesmo arquivo)
- [X] T047 [US2] No `users-api`, acrescentar `gerenciamento-de-tarefas` aos consumidores de `listUserDirectory` e `lookupUserDirectory` em `INTERNAL_OPERATION_CONSUMERS`, em `services/users-api/src/users_api/api/internal_auth.py`
- [X] T048 [P] [US2] Testes do `users-api`: em `services/users-api/tests/contract/test_chat_directory_contract.py`, o filtro `propertyId` (só os ativos da propriedade, lista vazia para propriedade inexistente, busca combinada com o filtro) e o `sectorId` na resposta, validados contra o contrato; em `services/users-api/tests/contract/test_internal_service_auth_contract.py`, o consumidor novo aceito e a lista conferida contra `x-sura-consumidor`; em `services/users-api/tests/integration/test_PostgresChatDirectory.py`, o filtro no banco (depende de T045 a T047)
- [X] T049 [P] [US2] No `org-api`, acrescentar `gerenciamento-de-tarefas` aos consumidores de `lookupJobTitlesByIds` em `services/org-api/src/org_api/api/internal_auth.py` e conferir no teste de contrato que lê `INTERNAL_OPERATION_CONSUMERS` (`services/org-api/tests/contract/test_structure_lookup_contract.py`)
- [X] T050 [P] [US2] No `files-api`, acrescentar `gerenciamento-de-tarefas` aos consumidores de `issueFileReadUrl` em `services/files-api/src/files_api/api/internal_auth.py` e conferir em `services/files-api/tests/contract/test_issue_read_url_contract.py`. O contrato também lista `chat`, da SPEC-022: se o código não o tiver, avise no PR, sem alterar o que é da SPEC-022

### Testes da história de usuário 2 (ao menos um por cenário de aceite) ⚠️

> **Escreva estes testes PRIMEIRO e confirme que eles FALHAM antes da implementação.**

- [X] T051 [P] [US2] Teste de contrato de `listAssigneeOptions` em `services/tasks-api/tests/contract/test_assignee_options_contract.py`, com Usuários, Estrutura e Arquivos dublados (T024): só os ativos da propriedade de quem pede, sem ele mesmo, com `name`, `jobTitleName` e `photoUrl`; `search` repassada; Arquivos indisponível tira só `photoUrl`; Estrutura indisponível tira só `jobTitleName`; Usuários indisponível dá 503; sem vínculo oficial, lista vazia (cenário 2.1); propriedade sem colegas, lista vazia (cenário 2.7); sem `tasks.tasks.create`, 403
- [X] T052 [P] [US2] Teste de contrato de `createTask` com responsável em `services/tasks-api/tests/contract/test_assign_task_contract.py`: colega ativo da mesma propriedade dá 201, `reminder = false` e `createdById` de quem criou (cenário 2.2); `assigneeId` de outra propriedade, inativo ou inexistente dá 400 `VALIDATION_ERROR` com `details.field = assigneeId` e `details.reason = assignee_not_eligible`, a mesma resposta nos três casos (cenário 2.4); `assigneeId` igual a quem cria dá lembrete (cenário 2.5); sem `assigneeId` dá lembrete (cenário 2.6); prazo de ontem, ou de hoje com hora passada, dá `overdue = true`, e hoje sem hora, `overdue = false` (cenário 2.8); Usuários indisponível dá 503 e nada é gravado
- [X] T053 [P] [US2] Teste de contrato de `getTask` da tarefa atribuída em `services/tasks-api/tests/contract/test_get_assigned_task_contract.py`: quem criou e o responsável recebem 200; um terceiro recebe 404 `TASK_NOT_FOUND` (cenário 2.3)
- [X] T054 [P] [US2] Teste de integração em `services/tasks-api/tests/integration/test_assign_task.py`: a atribuição recusada não grava linha em `tasks` nem em `task_history` (cenário 2.4); a tarefa atribuída guarda `assignee_property_id` e `assignee_sector_id` do responsável e `created_by_property_id` e `created_by_sector_id` de quem criou (data-model.md, `tasks.assignee_property_id`, `tasks.assignee_sector_id`, `tasks.created_by_property_id` e `tasks.created_by_sector_id`); dois pedidos simultâneos com a mesma `Idempotency-Key` geram uma linha, um item de histórico e um evento (FR-014)

### Implementação da história de usuário 2

- [X] T055 [P] [US2] Criar o cliente de Usuários em `services/tasks-api/src/tasks_api/infrastructure/clients/users_api_directory.py`, no modelo de `services/chat-api/src/chat_api/infrastructure/clients/users_api_directory.py`: `lookup(ids)` em `GET /users/directory/lookup` e `list_by_property(property_id, search, page, page_size)` em `GET /users/directory`, com o circuit breaker, o token de serviço quando o ambiente exigir (ADR-031) e o `X-Correlation-ID`. Falha vira "dependência indisponível". Teste em `services/tasks-api/tests/unit/test_users_api_directory.py` com `httpx.MockTransport`
- [X] T056 [P] [US2] Criar o cliente de cargos em `services/tasks-api/src/tasks_api/infrastructure/clients/org_api_job_titles.py` (`GET /job-titles/lookup`) e o de fotos em `services/tasks-api/src/tasks_api/infrastructure/clients/files_api_read_url.py` (`GET /files/{fileId}/read-url`), no modelo de `org_api_structure_lookup.py` e `files_api_read_url.py` do `chat-api`. Teste em `services/tasks-api/tests/unit/test_org_and_files_clients.py`
- [X] T057 [US2] Implementar o caso de uso `ListAssigneeOptions` em `services/tasks-api/src/tasks_api/application/list_assignee_options.py` (D5): busca a propriedade de quem pede em `lookup([sub])`; sem propriedade ou não ativo, lista vazia; senão, `list_by_property` com a `search` e a página; retira quem pede; busca os cargos em lote e as fotos; falha de cargos ou fotos tira só o campo. Teste unitário em `services/tasks-api/tests/unit/test_list_assignee_options.py` (depende de T018 e T024)
- [X] T058 [US2] Acrescentar a atribuição a `CreateTask` (`services/tasks-api/src/tasks_api/application/create_task.py`, D5): com `assigneeId` diferente de quem cria, uma chamada a `lookup([sub, assigneeId])`; o responsável precisa existir, estar `active` e ter o mesmo `propertyId` de quem cria; senão, erro de validação `assigneeId`/`assignee_not_eligible`, sem revelar o caso; grava a propriedade e o setor do responsável e os de quem cria, que vêm na mesma chamada (`tasks.created_by_property_id` e `tasks.created_by_sector_id`, DEC-035). A idempotência (T037) é conferida antes da chamada a Usuários. Teste unitário em `services/tasks-api/tests/unit/test_create_task.py`: os três casos recusados, o lembrete sem chamada a Usuários e a repetição sem chamada (depende de T036, T037 e T055)
- [X] T059 [US2] Criar a rota `GET /tasks/assignee-options` (`listAssigneeOptions`, permissão `tasks.tasks.create`, `search` de 2 a 100 caracteres, `page` e `pageSize` do contrato, página padrão de 50) e os schemas `AssigneeOption` e `AssigneeOptionPage` em `services/tasks-api/src/tasks_api/api/routes/tasks.py` e `services/tasks-api/src/tasks_api/api/schemas.py`. Atenção: a rota `/tasks/assignee-options` precisa ser registrada antes de `/tasks/{taskId}`. Retirar o último `xfail` de T025 (depende de T057)
- [X] T060 [US2] Ligar os clientes reais em `services/tasks-api/src/tasks_api/api/dependencies.py` e conferir os clientes contra os simuladores dos contratos em `services/tasks-api/tests/integration/test_clients_against_mocks.py`, no modelo do `chat-api` (depende de T055, T056 e T059)

### Aplicativo — escolha do responsável (história 2)

- [X] T061 [P] [US2] Acrescentar `listAssigneeOptions({ search, page })` à fachada de `apps/mobile/src/services/tasks/` (real e mock). O mock devolve colegas fictícios da mesma propriedade, com e sem foto e cargo, e uma variação vazia. Ajustar `apps/mobile/src/services/__tests__/tasks-service.test.js`
- [X] T062 [US2] Criar o componente `apps/mobile/src/features/tasks/components/AssigneePicker/index.jsx`, no modelo de `apps/mobile/src/features/chat/components/ColleaguePicker/` e com `OptionSheet`, `SearchField`, `PersonRow` e `StateCard`: "Eu (lembrete)" no topo; os colegas com nome, foto e cargo; busca pelo nome com o atraso de `useDebouncedValue`; estados carregamento, vazio ("Nenhum colega ativo na propriedade", com a opção do lembrete) e erro com "Tentar de novo" (spec.md, "Estados das telas", frames 35.10 a 35.14) (depende de T061)
- [X] T063 [US2] Ligar o `AssigneePicker` ao campo responsável de `apps/mobile/src/app/tasks/new.jsx` e tratar o 400 `assignee_not_eligible`: mantém o resto do formulário, mostra o aviso no campo responsável e reabre a escolha (caso de borda "Colega inativado ou transferido enquanto o formulário está aberto") (depende de T043 e T062)
- [X] T064 [P] [US2] Testes em `apps/mobile/src/features/tasks/__tests__/assign-task.test.js`: a escolha mostra os colegas com nome, foto e cargo e "Eu (lembrete)" no topo (cenário 2.1); escolher um colega e salvar envia `assigneeId` (cenário 2.2); escolher "Eu" não envia `assigneeId` (cenário 2.5); lista vazia mostra o estado vazio com a opção do lembrete (cenário 2.7); erro ao carregar mostra "Tentar de novo"; 400 `assignee_not_eligible` mantém o formulário e reabre a escolha; prazo no passado é aceito pelo formulário (cenário 2.8)
- [x] T096 [US2] Conferir as telas da história de usuário 2 com os frames das telas desta história, na tabela de telas do spec.md, pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

**Ponto de verificação**: as histórias 1 e 2 funcionam de ponta a ponta no ambiente local.

---

## Fase 5: História de usuário 4 - Histórico da tarefa (Prioridade: P2)

**Objetivo**: comprovar que toda criação tem o item no histórico e o evento na auditoria, e que ninguém altera nem apaga o histórico.

**Teste independente**: criar uma tarefa e conferir o item `created` e o evento `TaskCreated`; tentar `UPDATE` e `DELETE` no histórico com o papel do serviço (quickstart.md, seção 2, passos 5 e 6).

> O item `created` e o evento `TaskCreated` já são gravados por `CreateTask` (T036). Esta fase escreve os testes que comprovam a história e fecha o que falta.

### Testes da história de usuário 4 (ao menos um por cenário de aceite) ⚠️

- [X] T065 [P] [US4] Teste de integração em `services/tasks-api/tests/integration/test_history_and_audit.py`: a criação grava um item `created`, com `actor_type = user`, `actor_id`, `occurred_at`, `correlation_id` e, em `changes`, os valores iniciais de título, descrição, responsável, prazo, status e origem, com `from` nulo, na mesma transação da tarefa; o evento `TaskCreated` sai na auditoria, sem título nem descrição (cenário 4.1, SC-005)
- [X] T066 [P] [US4] Teste de integração em `services/tasks-api/tests/integration/test_history_is_immutable.py`: conectado como `sura_tarefas_app`, `UPDATE` e `DELETE` em `task_history` falham com erro de permissão; conectado como `sura_tarefas_expurgo`, `DELETE` funciona (cenário 4.2, D12). O teste cria os dois papéis no banco de teste quando eles não existirem, com senhas de teste, e roda as permissões da migração (T010)
- [X] T067 [P] [US4] Teste de contrato em `services/tasks-api/tests/contract/test_no_history_route_contract.py`: nenhuma rota de `app.openapi()` nem do contrato oficial trata do histórico, e nenhum método `PUT`, `PATCH` ou `DELETE` existe (cenário 4.2)
- [X] T068 [P] [US4] Teste unitário em `services/tasks-api/tests/unit/test_create_task_history.py`: a criação com `source` grava em `changes` só `type`, `conversationId` e `messageId` (cenário 4.4); e teste de contrato em `services/tasks-api/tests/contract/test_no_conversation_content_contract.py`: nenhum campo de `Task` traz conteúdo de conversa (SC-004)

### Implementação da história de usuário 4

- [X] T069 [US4] Corrigir o que os testes T065 a T068 mostrarem em `services/tasks-api/src/tasks_api/application/create_task.py`, `services/tasks-api/src/tasks_api/domain/history.py` e na migração de T009. Se a migração mudar, crie uma nova revisão em vez de alterar a de T009 depois de ela ter sido usada por alguém do time

**Ponto de verificação**: as histórias 1, 2 e 4 estão completas. É o menor fluxo de ponta a ponta que gera valor (plan.md, "Ordem de entrega", item 2).

---

## Fase 6: Inativação, transferência e guarda (FR-016 a FR-018, cenário 4.3)

**Objetivo**: as tarefas do responsável inativado ou transferido mudam de mãos sozinhas, com histórico e auditoria, e o que passou de 5 anos é apagado (D10, D11 e D14, ADR-046).

**Teste independente**: inativar e transferir um responsável e rodar a reconciliação uma vez; marcar uma tarefa concluída há mais de 5 anos e rodar a guarda (quickstart.md, seção 2, passos 7, 8 e 10).

### Gestor organizacional no `org-api` (D11)

- [x] T070 [P] Teste de contrato de `resolveOrganizationalManager` em `services/org-api/tests/contract/test_organizational_manager_contract.py`, validado contra o [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml): propriedade ativa com responsável devolve `managerId` e `source = property`; propriedade inativa ou inexistente devolve os dois nulos, com 200; com a SPEC-009 na `dev`, setor com principal devolve `source = sector`, e setor sem principal devolve o gestor da propriedade; sem ela, `sectorId` informado não muda a resposta; `propertyId` ausente dá 400; consumidor fora da lista é recusado quando o token de serviço é exigido
- [x] T071 Antes de começar, traga a `dev` para a branch. Criar a consulta em `services/org-api/src/org_api/application/organizational_manager_queries.py` (plan.md, "Conflitos com PRs abertos"):
  - gestor da propriedade (`RN-ORG-115`): com a SPEC-013 na `dev`, o principal em `property_managers`; sem ela, `properties.manager_id`. Resposta com `source = property`;
  - gestor do setor (`RN-ORG-114`): com a SPEC-009 na `dev` e `sectorId` informado, reaproveitar a regra da `reference` dela; com principal do setor, `source = sector`; sem principal, o gestor da propriedade;
  - SPEC-009 ainda fora da `dev`: só a fonte `property`, com aviso no PR #145 de que a SPEC-009 acrescenta a fonte `sector`, como prevê o contrato;
  - propriedade inativa ou inexistente: `managerId` e `source` nulos.

  Teste unitário em `services/org-api/tests/unit/test_OrganizationalManagerQueries.py`, com os casos da fonte disponível
- [x] T072 Criar a rota `GET /organizational-managers/resolve` em `services/org-api/src/org_api/api/routes/organizational_managers.py`, com o schema de resposta em `services/org-api/src/org_api/api/schemas/organizational_manager.py`, registrar em `services/org-api/src/org_api/main.py` e acrescentar `"resolveOrganizationalManager": frozenset({"gerenciamento-de-tarefas"})` a `INTERNAL_OPERATION_CONSUMERS` em `services/org-api/src/org_api/api/internal_auth.py`. Mudar o `x-sura-status` da operação para `IMPLEMENTADO` no contrato (depende de T071)
- [x] T073 [P] Acrescentar `/api/v1/organizational-managers` à lista de rotas internas bloqueadas no gateway, em `infra/compose/gateway/nginx.conf`, como as demais rotas `Interno` (ADR-031)

### Reconciliação no `tasks-api` (D10)

- [x] T074 [P] Criar a regra pura em `services/tasks-api/src/tasks_api/domain/reassignment.py`: dada a tarefa, a situação e o vínculo atuais do responsável e de quem criou, o gestor resolvido do responsável e o de quem criou, decide entre: excluir o lembrete (inativado), passar ao gestor ativo do responsável, devolver a quem criou, passar ao gestor ativo de quem criou (responsável e quem criou inativos, DEC-035), só atualizar a propriedade e o setor guardados, ou não mudar nada (os dois inativos e sem gestor ativo de quem criou, com o aviso `task_without_active_owner`). Segue as linhas de "Transições" de `data-model.md` e a D10
- [x] T075 [P] Testes unitários de T074 em `services/tasks-api/tests/unit/test_reassignment.py`: inativado com gestor ativo, sem gestor, com o gestor sendo o próprio inativado, com o gestor inativo; com quem criou também inativo e com gestor ativo, sem gestor e com o gestor dele sendo o próprio responsável inativado (FR-017 e DEC-035); transferido com tarefa de outra pessoa e com lembrete (FR-018); ativo na mesma propriedade com setor novo; lembrete com propriedade guardada nula (criado em T036) recebe a propriedade sem ser tratado como transferência
- [x] T076 [P] Criar o cliente do gestor em `services/tasks-api/src/tasks_api/infrastructure/clients/org_api_manager.py` (`GET /organizational-managers/resolve`), no modelo de T056. Teste em `services/tasks-api/tests/unit/test_org_api_manager.py`
- [x] T077 Implementar o caso de uso em `services/tasks-api/src/tasks_api/application/reconcile_assignees.py`: percorre os responsáveis distintos das tarefas abertas e não excluídas e, nas que não são lembrete, também quem criou, de 100 em 100, em `lookup`; atualiza a propriedade e o setor guardados de quem criou enquanto ele está ativo; resolve o gestor de quem criou só quando o responsável e quem criou estão inativos (DEC-035); para cada tarefa que muda, abre uma transação com `SELECT ... FOR UPDATE`, aplica a regra de T074, grava o item de histórico com `actor_type = system`, o motivo e o responsável anterior e o novo, e emite `TaskAssigneeChangedBySystem` ou `ReminderDeletedBySystem`. Falha de Usuários ou de Estrutura encerra a passagem sem mudar mais nada, com código de saída 1 (depende de T074, T076 e T055)
- [x] T078 Criar o comando `services/tasks-api/src/tasks_api/jobs/reconcile_assignees.py` (`python -m tasks_api.jobs.reconcile_assignees`, uma passagem, com o resumo em JSON), no modelo de `services/chat-api/src/chat_api/jobs/reconcile_members.py`, e o contêiner `tasks-assignee-reconciliation` no `infra/compose/docker-compose.yml`, em laço a cada `TASKS_RECONCILIATION_INTERVAL_SECONDS`, no modelo do `chat-member-reconciliation` (depende de T077)
- [x] T079 [P] Testes em `services/tasks-api/tests/unit/test_reconcile_assignees.py` (Usuários ou Estrutura indisponível: nada muda, código de saída 1) e em `services/tasks-api/tests/integration/test_reconcile_assignees.py`: inativação passa a tarefa ao gestor ou a quem criou e exclui o lembrete; com quem criou também inativo, passa ao gestor de quem criou e, sem ele, não muda nada e registra `task_without_active_owner` (DEC-035); que sai do `getTask` e mantém o histórico (FR-017); transferência devolve a tarefa a quem criou e mantém o lembrete (FR-018); cada troca grava `assignee_changed_by_system` ou `deleted_by_system` com o motivo, o anterior e o novo (cenário 4.3); a segunda passagem não muda nada

### Guarda de 5 anos (D14)

- [x] T080 Criar a rotina `services/tasks-api/src/tasks_api/jobs/purge_expired.py` (`python -m tasks_api.jobs.purge_expired`), no modelo de `services/files-api/src/files_api/jobs/remove_orphan_files.py`, com a conexão de `TASKS_PURGE_DATABASE_URL` (papel `sura_tarefas_expurgo`): seleciona as tarefas com `coalesce(completed_at, deleted_at)` anterior a `TASKS_RETENTION_YEARS` anos, em lotes de 500; em cada lote, numa transação, apaga primeiro o histórico e depois as tarefas; emite um `TasksPurged` por lote, só com a quantidade; imprime o resumo em JSON. Nunca toca a tarefa aberta (data-model.md, `tasks.completed_at` e `tasks.deleted_at`)
- [x] T081 [P] Teste de integração em `services/tasks-api/tests/integration/test_purge_expired.py`: apaga a tarefa concluída há mais de 5 anos e o histórico dela; mantém a aberta e a concluída há menos; usa `deleted_at` para o lembrete excluído; o resumo traz a quantidade (FR-016)

**Ponto de verificação**: os passos 7, 8 e 10 do quickstart.md funcionam no ambiente local.

---

## Fase 7: História de usuário 3 - Criar uma tarefa a partir do Chat (Prioridade: P2), só a parte desta spec

**Objetivo**: a tarefa aceita e guarda a origem no Chat, e o formulário abre com o texto e a origem preenchidos (D9, escopo decidido pelo Tech Lead em 2026-12-04).

**Teste independente**: abrir a rota do formulário com o texto de uma mensagem longa e a origem; conferir o título cortado, a descrição inteira e a origem gravada (quickstart.md, seção 3, passo 6).

### Testes da história de usuário 3 ⚠️

- [x] T082 [P] [US3] Teste de contrato em `services/tasks-api/tests/contract/test_create_task_with_source_contract.py`: `createTask` com `source` (`type = chatMessage`, `conversationId` e `messageId`) dá 201 e devolve a origem; origem sem um dos identificadores, com tipo desconhecido ou com identificador acima de 64 caracteres dá 400 (FR-009, D9)
- [x] T083 [P] [US3] Teste unitário em `apps/mobile/src/features/tasks/__tests__/task-form-model.test.js` (o mesmo arquivo de T042): texto maior que o limite de `data-model.md` (`tasks.title`) vai cortado ao título, sem quebra de linha, e inteiro à descrição (cenário 3.3); texto curto vai inteiro aos dois
- [x] T084 [P] [US3] Testes em `apps/mobile/src/features/tasks/__tests__/create-from-chat.test.js`: a rota com o texto e a origem abre o formulário com título e descrição preenchidos e a origem visível, e a pessoa pode editar o texto antes de salvar (cenário 3.1); salvar envia `source`; cancelar não chama `createTask` (cenário 3.8); salvar com origem mostra o aviso flutuante e volta para a tela anterior, a conversa (cenário 3.4)

### Implementação da história de usuário 3

- [x] T085 [US3] Aceitar e gravar `source` em `CreateTask` e nos schemas (`services/tasks-api/src/tasks_api/application/create_task.py` e `services/tasks-api/src/tasks_api/api/schemas.py`), conforme `data-model.md` (`tasks.source_type`, `tasks.source_conversation_id` e `tasks.source_message_id`), sem consultar o Chat (D9)
- [x] T086 [US3] Acrescentar ao modelo do formulário (`apps/mobile/src/features/tasks/task-form-model.js`) a função que recebe o texto da mensagem e monta o título cortado e a descrição inteira, e à tela `apps/mobile/src/app/tasks/new.jsx` os parâmetros opcionais de rota `text`, `conversationId` e `messageId`
- [x] T087 [US3] Criar o componente `apps/mobile/src/features/tasks/components/TaskSourceLink/index.jsx`, que mostra "Mensagem do Chat" no formulário quando há origem (frame 35.15). Nesta spec ele não abre a conversa: o link para a mensagem e os estados "Sem acesso" e "Mensagem apagada" passaram para a história 5 da SPEC-030 (DEC-034). Teste em `apps/mobile/src/features/tasks/__tests__/task-source-link.test.js`
- [x] T097 [US3] Conferir as telas da história de usuário 3 com os frames das telas desta história, na tabela de telas do spec.md, pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

### Cenários que passaram para a SPEC-030 (DEC-034)

Pela DEC-034, decidida em 2026-12-04, os cenários 3.2, 3.5, 3.6 e 3.7 e o aviso "Fulano criou a tarefa X" do 3.4 saíram desta spec, com o FR-010, o FR-011 e o SC-003, e estão na história 5 da SPEC-030. A recomendação da D9 de que o Chat publique o aviso vale para o plano da SPEC-030.

**Ponto de verificação**: os cenários 3.1, 3.3, 3.4 e 3.8 passam.

---

## Fase 8: Acabamento e assuntos transversais

**Objetivo**: documentação, verificação completa e a descrição do PR.

- [x] T088 [P] Escrever `services/tasks-api/README.md`: como rodar, as variáveis de `settings.py`, os comandos (`register_permission_catalog`, `jobs.reconcile_assignees` e `jobs.purge_expired`) e os testes, citando a spec e o contrato pelo link, sem copiar regras (AGENTS.md, "Código")
- [x] T089 [P] Atualizar o `README.md` da raiz (serviços, portas 8050 e 8671, contêineres novos e o aviso do `docker compose down -v`) e `apps/mobile/docs/mocks.md`, se T041 e T061 não tiverem feito
- [x] T090 [P] Mudar o `x-sura-status` das operações implementadas para `IMPLEMENTADO` nos contratos: `createTask`, `getTask` e `listAssigneeOptions` no [Contrato OpenAPI de Gerenciamento de Tarefas](../../docs/04-contratos/openapi/gerenciamento-de-tarefas.openapi.yaml), e `listUserDirectory` e `lookupUserDirectory` no de Usuários, com a linha "Origem da alteração" de cada arquivo atualizada. Rodar `npx @redocly/cli lint`
- [x] T091 Teste de desempenho manual do SC-006: `listAssigneeOptions` com 300 ativos dublados no ambiente local responde em até 2 segundos. Anotar o tempo na descrição do PR
- [x] T092 Rodar todas as verificações da seção 1 do quickstart.md (`ruff`, `pytest` do `tasks-api` com os testes de integração, de `users-api`, `org-api` e `files-api`, o lint do Redocly e `npm test`, `npm run lint` e `npx tsc --noEmit` em `apps/mobile`) e corrigir o que falhar
- [x] T093 Percorrer as seções 2 e 3 do quickstart.md no ambiente local e no aplicativo (verificação manual): anotar na descrição do PR os tempos do SC-001, SC-002 e SC-006 e o resultado de cada passo. O SC-003 passou para a SPEC-030 (DEC-034)
- [x] T094 Preparar a descrição do PR: cenários cobertos e onde está o teste de cada um; cenários e requisitos que passaram para a SPEC-030 pela DEC-034; o aviso ao time sobre `docker compose down -v`; os passos de implantação (registrar o catálogo `tasks` e rodar `python -m users_api.grant_permissions_to_all_roles` uma vez em cada ambiente); as pendências não bloqueantes de plan.md; e a lista de documentos que citam os contratos alterados (AGENTS.md, "Documentos", item 6)


## Fase 9: Revisão do PR #177 (Gui, 2026-12-10)

- [x] T098 Bloqueio 1: `listAssigneeOptions` devolve o `totalPages` do Serviço de Usuários, para o último colega não sumir quando quem pede sai da primeira página (`list_assignee_options.py`, teste com quem pede e mais 50 colegas); a descrição da operação no contrato de Gerenciamento de Tarefas explica a paginação
- [x] T099 Bloqueio 2: `gerenciamento-de-tarefas` em `ServiceIdentifier` do contrato de Autenticação e Acessos, em `REGISTERED_SERVICES` da Auth API e nos consumidores de `registerPermissionCatalog` do `users-api`, com os testes que conferem; sai o PENDENTE de `service_token.py`
- [x] T100 Bloqueio 3: `resolveOrganizationalManager` declara `security: serviceToken`, com 401 `ServiceTokenFailed` e 403 `ServiceNotAllowed`, como o `org-api` já exige; sai o `x-sura-pendencias` da credencial. Com a SPEC-013 na `dev`, a fonte `property` usa o responsável principal da lista `managers` (`RN-ORG-115` e `RN-ORG-116`)
- [x] T101 Textos e estado dos frames apontados na revisão: 35.01 (exemplos de título e descrição; hora acinzentada até haver data, com `disabled` no `TextField`), 35.09 (faixa sem internet), 35.14 (erro da escolha do responsável) e 35.21 (sem permissão)
- [x] T102 Teste de log dependente da ordem: o teste de `json_stdout_logger` usa um logger só dele, e a criação do logger fica sob trava, porque os clientes podem criá-lo nas threads das fotos
- [ ] T103 PENDENTE (Tech Lead): P1 da revisão (foto da escolha contra o ADR-049) e P2 (transferência com quem criou inativo, no data-model.md ou no research.md)
---

## Dependências e ordem de execução

### Dependências entre fases

- **Preparação (Fase 1)**: sem dependências.
- **Base (Fase 2)**: depende da Fase 1 e bloqueia todas as histórias.
- **História 1 (Fase 3)**: depende da Base. Não usa Usuários, Estrutura nem Arquivos.
- **História 2 (Fase 4)**: depende da Base e de `CreateTask` (T036 e T037) e da tela (T043), da história 1.
- **História 4 (Fase 5)**: depende da história 1 (T036). Pode correr em paralelo com a história 2.
- **Inativação, transferência e guarda (Fase 6)**: depende das histórias 1 e 2 (tarefas atribuídas e o cliente de Usuários, T055).
- **História 3 (Fase 7)**: depende da história 1 (T036, T042 e T043). Pode correr em paralelo com as Fases 4 a 6.
- **Acabamento (Fase 8)**: depende de todas as anteriores.
- **Fora desta lista**: o merge da SPEC-022, base desta branch (D13), e o valor `gerenciamento-de-tarefas` em `ServiceIdentifier`, que entra com a SPEC-004. Até lá, `local` e `test` dispensam o token de serviço.

### Dentro de cada história

- Os testes são escritos antes e falham antes da implementação.
- Domínio antes dos casos de uso; casos de uso antes das rotas; backend antes da tela, mas a tela pode começar com o mock do aplicativo.
- Cada tarefa só termina com os seus testes passando.

### Oportunidades de paralelismo

- Fase 1: T002, T003, T004 e T006.
- Fase 2: os testes e o domínio (T011 a T017), T019, T021 e T023; o `users-api` (T026 a T028) em paralelo com o `tasks-api`; T030 e T031.
- Fase 4: os acréscimos em `users-api`, `org-api` e `files-api` (T045 a T050) em paralelo com os testes do `tasks-api` (T051 a T054) e com o aplicativo (T061 e T062).
- Fase 6: o `org-api` (T070 a T073) em paralelo com a regra pura (T074 e T075).
- Fase 7 em paralelo com as Fases 5 e 6.

---

## Exemplo de paralelismo: história de usuário 2

```bash
# Os testes do tasks-api da história 2, juntos:
Tarefa: "T051 Teste de contrato de listAssigneeOptions em services/tasks-api/tests/contract/test_assignee_options_contract.py"
Tarefa: "T052 Teste de contrato de createTask com responsável em services/tasks-api/tests/contract/test_assign_task_contract.py"
Tarefa: "T053 Teste de contrato de getTask da tarefa atribuída em services/tasks-api/tests/contract/test_get_assigned_task_contract.py"

# Os serviços existentes, juntos (arquivos diferentes):
Tarefa: "T049 Consumidor novo em lookupJobTitlesByIds em services/org-api/src/org_api/api/internal_auth.py"
Tarefa: "T050 Consumidor novo em issueFileReadUrl em services/files-api/src/files_api/api/internal_auth.py"
```

---

## Estratégia de implementação

### MVP primeiro (só a história de usuário 1)

1. Concluir a Fase 1 e a Fase 2.
2. Concluir a Fase 3: o lembrete, da API ao aplicativo.
3. **Parar e validar**: quickstart.md, seção 2, passo 1, e seção 3, passo 1.

### Entrega incremental

1. Preparação e Base: o serviço sobe, sem operações.
2. História 1: lembrete (MVP).
3. História 2: atribuição a colega. Com a história 4, é o menor fluxo de ponta a ponta que gera valor (plan.md, "Ordem de entrega").
4. História 4: comprovação do histórico e da auditoria.
5. Fase 6: inativação, transferência e guarda.
6. História 3: a parte desta spec.
7. Acabamento e PR pronto para revisão, quando a implementação termina (AGENTS.md, Spec-Driven Development, regra 3). O merge só depois do merge da SPEC-022 (D13).

## Observações

- Tarefas [P] mexem em arquivos diferentes e não dependem de tarefa incompleta.
- O rótulo [História] liga a tarefa à história do spec.md. As Fases 1, 2, 6 e 8 não têm rótulo, porque servem a mais de uma história ou a requisitos sem cenário próprio (FR-016 a FR-018).
- Uma dúvida que o plano não responde vai ao Tech Lead como proposta de ajuste do `plan.md`, na mesma branch (constituição, I).
- Uma mudança de comportamento durante a implementação altera o `spec.md` e o `plan.md` antes do merge.
