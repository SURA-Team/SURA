---

description: "Lista de tarefas para implementar a SPEC-036 — Minhas tarefas"
---

# Tarefas: Minhas tarefas

**Entrada**: documentos de desenho em `specs/036-minhas-tarefas/`

**Tarefa no Suricato**: SPEC-036. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md) (D1 a D15; as D16 a D21 estão no plan.md), [data-model.md](data-model.md), [contracts/README.md](contracts/README.md), o [Contrato OpenAPI de Gerenciamento de Tarefas](../../docs/04-contratos/openapi/gerenciamento-de-tarefas.openapi.yaml) 0.2.0 e a SPEC-035 implementada, já na `dev` e nesta branch.

**Testes**: cada cenário de aceite do spec.md tem ao menos uma tarefa de teste automatizado. Os casos por cenário e por camada estão em [contracts/README.md](contracts/README.md), seção "Casos de teste por cenário". Quando o cenário não puder ser automatizado, a tarefa descreve a verificação manual, e o resultado vai na descrição do PR (princípio VI da constituição).

**Organização**: as tarefas são agrupadas por história de usuário, na ordem de entrega do plano: fundação, histórias 1 e 2 (P1), 3 e 4 (P2) e 5 (P3).

**Nível de detalhe**: o mesmo da SPEC-035, para um dev júnior. Cada tarefa diz os arquivos que cria ou altera, o que copiar e os testes que escreve. A dúvida que o plano não responde vai ao Tech Lead como proposta de ajuste do `plan.md`.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (US1 a US5, do spec.md)
- Os caminhos são relativos à raiz do repositório

## Convenções desta spec

- **Serviço**: o `tasks-api` da SPEC-035 (`services/tasks-api/`, pacote `tasks_api`). Os arquivos citados como "da SPEC-035" já existem no código.
- **Bloco e aba**: o `box` do contrato é um bloco no servidor e uma aba na tela (DEC-052 q1).
- **Modelos a copiar**: o `org-api` para `ETag` e `If-Match` (`services/org-api/src/org_api/api/etag.py` e `services/org-api/src/org_api/api/routes/properties.py`); o Chat para os estados do aplicativo (`apps/mobile/src/features/chat/components/ChatLoadStates/` e `ChatParts/`); a tela de vínculos de setores para o 412 no aplicativo (`apps/mobile/src/app/links/properties/[type].jsx`).
- **Mensagens, comentários e logs** em português do Brasil. Identificadores de código em inglês.
- **Testes de integração** usam `TASKS_TEST_POSTGRES_URL`, como na SPEC-035, e não podem aparecer como pulados na entrega.
- **Commits**: um por tarefa ou grupo pequeno, citando `SPEC-036` e a tarefa (ex.: `feat(tasks-api): T012 papéis e transições da tarefa (SPEC-036)`).

---

## Fase 1: Preparação (base e testes herdados)

**Objetivo**: a branch tem a `dev` atual, e os testes da SPEC-035 aceitam as operações novas desta spec.

- [x] T001 Trazer a `dev` com `git merge origin/dev` (nunca rebase) e rodar `python -m pytest services/tasks-api`, com `TASKS_TEST_POSTGRES_URL`. A SPEC-035 já está nesta branch. Como o contrato 0.2.0 está à frente do código, falham só os testes que o comparam com a 0.1.0: `test_contract_coverage.py` (T002), `test_no_history_route_contract.py` (T003), `test_no_conversation_content_contract.py` e os de contrato de `createTask` e `getTask` (T021). Outra falha: pare e avise o Tech Lead
- [x] T002 Em `services/tasks-api/tests/contract/test_contract_coverage.py` (T025 da SPEC-035), acrescentar a `EXPECTED` os `operationId` novos do contrato 0.2.0, com o método, o caminho e os códigos de resposta, e a `NOT_IMPLEMENTED`, que os marca como esperados de falhar (`xfail`): `listMyTasks`, `updateTask`, `changeTaskStatus`, `returnTask` e `deleteTask`. Cada tarefa que criar a rota retira a marca dela
- [x] T003 Em `services/tasks-api/tests/contract/test_no_history_route_contract.py` (T067 da SPEC-035), trocar a regra "nenhum `PUT`, `PATCH` ou `DELETE` existe" por "nenhuma rota tem `history` no caminho e nenhum `PUT`, `PATCH` ou `DELETE` existe fora das operações do contrato" (`updateTask`, `deleteTask` e `changeTaskStatus`). O cenário 4.2 da SPEC-035 continua coberto, porque o histórico segue sem rota

**Ponto de verificação**: em `python -m pytest services/tasks-api`, as cinco operações novas são `xfail`, e só falham os testes que a T021 atualiza.

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: banco, domínio, permissão, concorrência, erros, pessoas e a fachada do aplicativo prontos. Nenhuma rota nova ainda.

**⚠️ CRÍTICO**: nenhuma história de usuário começa antes de esta fase terminar.

### Banco de dados

- [x] T004 Atualizar os modelos SQLAlchemy em `services/tasks-api/src/tasks_api/infrastructure/database/models.py` conforme `data-model.md`: `tasks.assignee_id` passa a aceitar nulo; colunas novas `tasks.version`, `tasks.returned_by`, `tasks.returned_at` e `tasks.return_reason`; valor novo em `tasks.deletion_reason`; as restrições e os dois índices da seção "Tabela `tasks`: o que muda", com os nomes de lá
- [x] T005 Criar a migração `services/tasks-api/alembic/versions/20261208_tar002a_my_tasks.py`, com `revision = "20261208_tar002a"` e `down_revision = "20261204_tar001a"`: `drop not null` em `tasks.assignee_id`; `tasks.version` com `server_default 1`; `tasks.returned_by`, `tasks.returned_at` e `tasks.return_reason`; os quatro `check` e os dois índices parciais de `data-model.md`; Usa `op.batch_alter_table`, no modelo de `services/files-api/alembic/versions/20261012_arq001b_create_file_links.py`, e apaga e recria `ix_tasks_retention` em volta do `batch`, no `upgrade` e no `downgrade`, porque o teste de migrações roda em SQLite (D20). Nenhum `GRANT` novo: os papéis da SPEC-035 já valem para a tabela. O `downgrade` desfaz tudo e, antes do `not null`, devolve a quem criou a tarefa sem responsável (depende de T004). O índice recriado usa `coalesce(deleted_at, completed_at)`, aqui e em `models.py`, e o `downgrade` volta à expressão da SPEC-035 (D24)
- [x] T006 [P] Ajustar `services/tasks-api/tests/unit/test_alembic_migrations.py` (da SPEC-035): continua uma única cabeça, agora `20261208_tar002a`, e o `downgrade` da revisão nova remove as colunas e restrições dela (depende de T005)
- [x] T007 [P] Teste de integração em `services/tasks-api/tests/integration/test_my_tasks_constraints.py`: a devolução incompleta (só `tasks.returned_at`) é recusada; `tasks.assignee_id` nulo sem devolução é recusado; responsável preenchido com devolução é recusado; `tasks.deletion_reason` fora da lista é recusado; `tasks.version` 0 é recusado; a tarefa criada sem `version` recebe 1 (caso "Restrições do banco" de contracts/README.md) (depende de T005)

### Domínio (sem banco nem HTTP)

- [x] T008 [P] Em `services/tasks-api/src/tasks_api/domain/permissions.py`, acrescentar `TASKS_UPDATE = "tasks.tasks.update"` à lista do catálogo `tasks`, sem escopo (D2), com a descrição em `PERMISSION_DESCRIPTIONS`, e ajustar `services/tasks-api/tests/unit/test_permissions.py` e `ALL_PERMISSIONS`, em `services/tasks-api/tests/support/tasks_app.py`, para três permissões
- [x] T009 [P] Em `services/tasks-api/src/tasks_api/domain/task.py`, acrescentar as regras puras de leitura:
  - `is_returned(task)`: verdadeiro quando `tasks.assignee_id` é nulo (`data-model.md`, "Derivados");
  - `due_group(task, now, time_zone)`: `overdue`, `today`, `upcoming` ou `noDueDate`, pela regra da D11, reaproveitando `is_overdue` da SPEC-035; só para a tarefa aberta;
  - `due_sort_key(task)`: o prazo com a hora, e o fim do dia quando não há hora (FR-003), com o empate pela criação (D11);
  - `normalize_return_reason(text)`: retira os espaços das pontas e recusa vazio ou só espaços, com o limite de `data-model.md` (`tasks.return_reason`);
  - na entidade `Task`, `assignee_id` passa a aceitar nulo, e entram `version` (padrão 1), `returned_by`, `returned_at` e `return_reason`.
- [x] T010 [P] Testes unitários de T009 em `services/tasks-api/tests/unit/test_task_my_tasks.py`, no fuso `America/Sao_Paulo`: ontem é `overdue`; hoje sem hora é `today` o dia todo e vira `overdue` amanhã (caso de borda "Prazo só com data"); hoje com hora passada é `overdue` e com hora futura é `today`; amanhã é `upcoming`; sem prazo é `noDueDate`; a ordem de cinco tarefas no mesmo grupo segue o prazo, com o sem hora depois do com hora no mesmo dia (cenários 1.2 e 1.3); motivo vazio e só com espaços recusados
- [x] T011 [P] Criar `services/tasks-api/src/tasks_api/domain/task_actions.py` com o papel de quem pede (`creator`, `assignee`, os dois no lembrete, ou nenhum) e as regras de D5 a D9, cada uma devolvendo "permitido" ou "não permitido":
  - `can_edit(task, actor)`: só quem criou (FR-007);
  - `can_change_status(task, actor, target)`: a tabela de transições da D7, com o mesmo status tratado como "sem mudança";
  - `can_return(task, actor)`: só o responsável, não lembrete, não concluída (FR-009);
  - `can_delete(task, actor)`: só o lembrete, por quem criou (FR-010).
- [x] T012 [P] Testes unitários de T011 em `services/tasks-api/tests/unit/test_task_actions.py`, uma linha por caso da tabela de transições da D7 e por regra de D5, D6 e D9: o responsável não edita (cenário 3.3); quem criou não muda para `inProgress` (cenário 2.3); `done` → `inProgress` não é permitido (cenário 2.4); a devolvida é concluída e reaberta por quem criou (cenário 4.5); devolver o lembrete ou a concluída não é permitido (cenário 4.7); excluir a tarefa atribuída ou a devolvida não é permitido (cenário 5.3)
- [x] T013 [P] Em `services/tasks-api/src/tasks_api/domain/history.py`, acrescentar as ações `updated`, `status_changed`, `returned` e `deleted`, o motivo `creator_inactivated`, `assignee_changes` com o anterior ou o novo nulo, e as funções que montam `changes` para cada uma, com os campos da D12 (`data-model.md`, `task_history.action`, `task_history.reason` e `task_history.changes`). Em `services/tasks-api/src/tasks_api/domain/audit.py`, acrescentar `TaskUpdated`, `TaskStatusChanged`, `TaskReturned` e `ReminderDeleted`, na categoria `registration_changes`, e `returnReason` em `FORBIDDEN_METADATA_KEYS`. Ajustar `services/tasks-api/tests/unit/test_history.py` e `services/tasks-api/tests/unit/test_audit.py`: só os campos que mudaram entram em `changes`; o motivo da devolução entra em `changes` e nunca no evento de auditoria

### Concorrência, erros e repositório

- [x] T014 [P] Copiar `services/org-api/src/org_api/api/etag.py` para `services/tasks-api/src/tasks_api/api/etag.py` (`format_etag` e `parse_if_match`, formato `"v<versão>"`, D4) e o teste `services/org-api/tests/unit/test_Etag.py` para `services/tasks-api/tests/unit/test_etag.py`
- [x] T015 [P] Acrescentar os erros de aplicação em `services/tasks-api/src/tasks_api/application/errors.py` ("ação não permitida", "versão divergente" e "versão ausente") e a tradução em `services/tasks-api/src/tasks_api/api/errors.py`: 409 `TASK_ACTION_NOT_ALLOWED`, 412 `PRECONDITION_FAILED` e 428 `PRECONDITION_REQUIRED`, com as mensagens do contrato (`TaskActionNotAllowed`, `PreconditionFailed` e `PreconditionRequired`). Teste em `services/tasks-api/tests/unit/test_errors.py` (da SPEC-035)
- [x] T016 No repositório `services/tasks-api/src/tasks_api/infrastructure/postgres_task_repository.py` e na porta `services/tasks-api/src/tasks_api/application/ports/repositories.py`, acrescentar `save_if_version(task, expected_version)`: `UPDATE ... WHERE id = :id AND version = :esperada`, gravando `version + 1` (`data-model.md`, `tasks.version`); zero linhas com a tarefa existente vira "versão divergente". Grava todas as colunas que a pessoa pode mudar, e `_to_row` e `_to_task` passam a levar as colunas novas. Ajustar `services/tasks-api/tests/support/memory_uow.py`. Na reconciliação da SPEC-035 (`services/tasks-api/src/tasks_api/application/reconcile_assignees.py` e o `update` do repositório), somar 1 a `version` em cada troca automática e na exclusão do lembrete, e não na atualização só da propriedade e do setor guardados (D19). Teste em `services/tasks-api/tests/integration/test_save_if_version.py`: com a versão certa grava e soma 1; com a antiga não grava; dois pedidos simultâneos com a mesma versão, só um grava; a troca da reconciliação soma 1, e a atualização só da propriedade e do setor não soma (depende de T005 e T009)
- [x] T076 Extrair de `services/tasks-api/src/tasks_api/application/get_task.py` para `services/tasks-api/src/tasks_api/application/visible_task.py` a leitura com a regra de quem vê (D21): a inexistente e a excluída viram "não encontrada"; a que existe e quem pede não vê, também, com o `TaskAccessDenied`. `GetTask` passa a usá-la, sem mudar comportamento, e as T036, T047, T056 e T065 a usam. Teste em `services/tasks-api/tests/unit/test_visible_task.py`, incluindo a devolvida, que só quem criou vê (depende de T009)

### Permissão `tasks.tasks.update` (D2)

- [x] T017 [P] `services/tasks-api/src/tasks_api/register_permission_catalog.py` (da SPEC-035) já envia `PERMISSION_CATALOG` inteiro: atualizar só o texto que fala em duas permissões e ajustar `services/tasks-api/tests/unit/test_register_permission_catalog.py` (depende de T008)
- [x] T018 [P] Em `services/users-api/src/users_api/grant_permissions_to_all_roles.py` (T026 da SPEC-035), acrescentar `tasks.tasks.update` a `PERMISSIONS_TO_GRANT`. Ajustar `services/users-api/tests/unit/test_GrantPermissionsToAllRoles.py` e `services/users-api/tests/integration/test_PostgresGrantPermissionsToAllRoles.py`: o perfil que já tem as duas primeiras recebe só a terceira, com um evento; a segunda execução não muda nada (caso "Permissões (D2)" de contracts/README.md)
- [x] T019 [P] Em `services/users-api/src/users_api/seed_local.py`, acrescentar `tasks.tasks.update` a `TASKS_PERMISSIONS`, e ajustar `services/users-api/tests/unit/test_SeedLocal.py`

### Pessoas, schemas e permissão das rotas

- [x] T020 [P] Criar `services/tasks-api/src/tasks_api/application/task_people.py` (D10): recebe identificadores de pessoas, faz uma chamada a `lookup` do diretório (porta `user_directory.py` da SPEC-035), emite, só quando quem chama pede (o detalhe, não a lista; D17), a foto de cada pessoa distinta com `photoFileId` pela porta `photo_urls.py`, com o access token de quem pede e em paralelo, como em `list_assignee_options.py`, e devolve `{ id: { id, name, photoUrl? } }`. Usuários indisponível devolve vazio; Arquivos indisponível tira só a foto; nenhum dos dois gera erro. Teste em `services/tasks-api/tests/unit/test_task_people.py`, com os dublês de `services/tasks-api/tests/support/stubs.py`, incluindo quem está inativo e a chamada sem foto, que não toca em Arquivos (caso "Pessoas (D10)")
- [x] T021 Em `services/tasks-api/src/tasks_api/api/schemas.py`, atualizar `Task` ao contrato 0.2.0 (`returned`, `returnInfo`, `createdBy`, `assignee`, `version`, `assigneeId` opcional) e criar `TaskPerson` e `TaskReturnInfo`. Atualizar o apresentador da SPEC-035 para preencher `returned`, `returnInfo` e `version` (`data-model.md`, `tasks.version`, `tasks.returned_by`, `tasks.returned_at` e `tasks.return_reason`). A rota `GET /tasks/{taskId}` passa a devolver o cabeçalho `ETag` (`format_etag`, T014) já nesta tarefa, porque o contrato 0.2.0 o exige. Rodar os testes de contrato da SPEC-035 (`createTask` e `getTask`), que ficam verdes com os campos novos e o `ETag`, e atualizar `TASK_FIELDS` em `services/tasks-api/tests/contract/test_no_conversation_content_contract.py` (depende de T009, T014 e T016)
- [x] T077 Acrescentar `returnedBy` (`TaskPerson`, opcional, só em `sent`) a `TaskListItem` no [Contrato OpenAPI de Gerenciamento de Tarefas](../../docs/04-contratos/openapi/gerenciamento-de-tarefas.openapi.yaml), com a linha "Origem da alteração", e rodar `npx @redocly/cli lint gerenciamento-de-tarefas`. As T024, T027, T028 e T030 passam a devolver, testar e mostrar "Devolvida por <pessoa>" (DEC-052 q3). (D22)
- [x] T080 Acrescentar `jobTitleName` (opcional, só em `getTask`) a `TaskPerson` no mesmo contrato, com a linha "Origem da alteração" e o lint do Redocly. As T043, T046, T049 e os testes delas passam a devolver, testar e mostrar o cargo, com o cliente de cargos da SPEC-035; com Estrutura Organizacional fora do ar, o campo não vem e o detalhe abre (D23)
- [x] T081 Em `services/tasks-api/src/tasks_api/jobs/purge_expired.py`, contar a guarda por `coalesce(deleted_at, completed_at)`, com os testes unitário e de integração do lembrete concluído e depois excluído: com a conclusão vencida e a exclusão recente, ele fica; com a exclusão vencida, sai (ADR-046, D24) (depende de T005)
- [x] T022 Em `services/tasks-api/src/tasks_api/api/dependencies.py`, conferir que `require_permission(TASKS_UPDATE)` funciona como as outras duas, com 403 e `requiredPermission = tasks.tasks.update`, e criar `IfMatchDep`, um cabeçalho opcional lido com `parse_if_match`, para a ausência virar 428 e não 400, no modelo de `services/org-api/src/org_api/api/routes/properties.py` (depende de T008 e T014)

### Aplicativo — fachada e mock

- [x] T023 Acrescentar à fachada `apps/mobile/src/services/tasks/` (real e mock, da SPEC-035): `listMyTasks({ box, section, page })`, `updateTask(id, changes, version)`, `changeTaskStatus(id, status, version)`, `returnTask(id, reason, version)` e `deleteTask(id, version)`, todas com o `context` por último, como as da SPEC-035. A real envia `If-Match: "v<version>"`, com a `version` do corpo da resposta anterior. Acrescentar `TASKS_UPDATE` a `apps/mobile/src/services/permissions/permissions-service.js`, a permissão aos perfis de `apps/mobile/src/services/mocks/fixtures/permissions-fixtures.js` e os códigos novos a `tasks-types.js`. O mock guarda as tarefas em memória com `version`, calcula blocos, grupos e contagens com a ordem da D11, aplica as regras de D5 a D9 com 409, devolve 412 com versão antiga e 404 a quem deixou de ver a tarefa. Documentar em `apps/mobile/docs/mocks.md`. Teste em `apps/mobile/src/services/__tests__/tasks-service.test.js`: o `If-Match` enviado, o 412 do mock com versão antiga e o 409 do mock para o responsável que edita

**Ponto de verificação**: `python -m pytest services/tasks-api services/users-api` e `npm --prefix apps/mobile test` passam; a migração sobe e desce; os testes da SPEC-035 estão todos verdes.

---

## Fase 3: História de usuário 1 - Ver o que é meu numa tela só (Prioridade: P1) 🎯 MVP

**Objetivo**: o colaborador abre Minhas tarefas e vê Lembretes, Recebidas e Enviadas, cada um agrupado por prazo, com as concluídas recentes recolhidas.

**Teste independente**: com lembretes, recebidas e enviadas, com e sem prazo, cada item aparece no bloco e no grupo certos (quickstart.md, seção 2, passo 1, e seção 3, passo 1).

### Testes da história de usuário 1 (ao menos um por cenário de aceite) ⚠️

> **Escreva estes testes PRIMEIRO e confirme que eles FALHAM antes da implementação.**

- [x] T024 [P] [US1] Teste de contrato de `listMyTasks` em `services/tasks-api/tests/contract/test_list_my_tasks_contract.py`, validando a resposta contra o contrato oficial, com Usuários dublado:
  - cada `box` devolve só os seus itens, sem repetir entre blocos (cenário 1.1);
  - `dueGroup` e `overdue` do item atrasado (cenário 1.3);
  - `createdBy` em `received`, `assignee` em `sent`, nenhum em `reminders`, sem `photoUrl` nem chamada a Arquivos (D17), e a lista volta 200 sem a pessoa com Usuários indisponível (cenário 1.4);
  - `section = completed` com as concluídas há 1 e há 29 dias, da mais recente para a mais antiga, e sem a de 31 dias, que o `getTask` ainda devolve (cenários 1.5 e 1.6);
  - a tarefa entre duas outras pessoas não aparece para um terceiro (cenário 1.8);
  - `box` ausente ou desconhecido dá 400; sem `tasks.tasks.read`, 403.
- [x] T025 [P] [US1] Teste de integração em `services/tasks-api/tests/integration/test_list_my_tasks.py`:
  - a ordem dos grupos e dos prazos dentro deles, com prazo ontem, hoje sem hora, hoje com hora futura, amanhã e sem prazo (cenário 1.2), e, com dois atrasados, o que venceu há mais tempo primeiro (DEC-051 q2);
  - `counts` iguais à soma das páginas;
  - 120 itens abertos em páginas de 50, sem repetir nem pular (caso "Muitos itens"), e a página acima da última devolve a última;
  - a tarefa passada ao gestor pela inativação aparece em `received` dele e em `sent` de quem criou;
  - o lembrete excluído não aparece.

### Implementação da história de usuário 1

- [x] T026 [US1] No repositório `services/tasks-api/src/tasks_api/infrastructure/postgres_task_repository.py`, criar `list_by_box(actor_id, box, section, today, now_time, page, page_size)` e `count_by_box(actor_id, box, today, now_time, thirty_days_ago)`: os filtros de bloco de `data-model.md` ("Derivados", linha "Bloco"); o grupo e a ordem da D11 numa expressão SQL com a data e a hora locais como parâmetros, para a página e as contagens concordarem; a seção `completed` filtrada por `tasks.completed_at >= agora − 30 dias` (instante, não dia do calendário; D3), da mais recente para a mais antiga, e `counts.completed` com o mesmo filtro; sempre `deleted_at` nulo; a página acima da última devolve a última, com o número dela. Usar os índices de T005 (depende de T005 e T009)
- [x] T027 [US1] Implementar o caso de uso `ListMyTasks` em `services/tasks-api/src/tasks_api/application/list_my_tasks.py` (D3): calcula "hoje" e "agora" no fuso `TASKS_TIME_ZONE`; chama `list_by_box` e `count_by_box`; resolve as pessoas da página com `task_people` (T020), só a que o bloco mostra e sem foto (D10 e D17). Teste unitário em `services/tasks-api/tests/unit/test_list_my_tasks.py`, com o repositório e as pessoas dublados (depende de T020 e T026)
- [x] T028 [US1] Criar os schemas `TaskBox`, `TaskDueGroup`, `TaskListItem`, `TaskListCounts` e `TaskListPage` em `services/tasks-api/src/tasks_api/api/schemas.py` e a rota `GET /tasks` (`listMyTasks`, permissão `tasks.tasks.read`, `box` obrigatório, `section` com padrão `open`, `page` e `pageSize` do contrato, por `validate_query`) em `services/tasks-api/src/tasks_api/api/routes/tasks.py`. A rota `GET /tasks` não colide com `POST /tasks` nem com `/tasks/assignee-options`. Retirar o `xfail` de `listMyTasks` (T002) (depende de T027)

### Aplicativo — Minhas tarefas (história 1)

- [x] T029 [P] [US1] Criar o modelo da tela em `apps/mobile/src/features/tasks/my-tasks-model.js`: o estado de cada aba (itens, página, `counts`, carregando, erro, fim da lista), carregada ao ser aberta pela primeira vez (D16), a junção de páginas sem repetir item, a divisão dos itens pelo `dueGroup` que o servidor mandou, na ordem dos grupos, e o grupo Concluídas, recolhido, carregado só ao abrir; e o texto do prazo e da conclusão como nos frames ("Hoje, 11:00", "Seg, 08/12", "Concluída ontem, 17:20"). Sem regra de negócio: nada de calcular atraso ou grupo no aparelho (princípio VIII). Teste em `apps/mobile/src/features/tasks/__tests__/my-tasks-model.test.js`
- [x] T030 [P] [US1] Criar os componentes `apps/mobile/src/features/tasks/components/TaskListItem/index.jsx` (círculo, título, prazo, sinal de atrasada, selo e a pessoa da aba, "De <nome>" em Recebidas e "Para <nome>" em Enviadas, ou o selo "Devolvida", inclusive na concluída, frames 36.01, 36.03 e 36.04) e `apps/mobile/src/features/tasks/components/TaskStatusBadge/index.jsx` (selo de status, sobre `StatusBadge`). O item não mostra foto nem avatar (D17). Com a T077, a devolvida mostra "Devolvida por <nome>" (DEC-052 q3). O círculo ainda não conclui: a ação entra na história 2. Teste em `apps/mobile/src/features/tasks/__tests__/task-list-item.test.js`
- [x] T031 [US1] Criar a tela `apps/mobile/src/app/tasks/index.jsx` e registrá-la em `apps/mobile/src/app/tasks/_layout.jsx`: as abas Lembretes, Recebidas e Enviadas (DEC-052 q1), com `SegmentedControl`, aberta em Recebidas, a aba do TAR 36.01 (plan.md, pendências da UX/UI); em cada aba, os títulos dos grupos com as contagens, o grupo Concluídas recolhido, a página seguinte ao rolar e o toque no item abrindo `/tasks/{id}`. Sem o campo "Buscar tarefas", que é da SPEC-039 (DEC-052 q2). O botão "Nova tarefa" abre `/tasks/new` e não aparece sem `tasks.tasks.create` (TAR 35.20 da SPEC-035); na volta, a aba é recarregada e mostra o item novo (DEC-034 q2). Estados da spec ("Telas e frames do Figma"): carregamento (36.05), vazio por aba com a opção de criar, que abre `/tasks/new` (36.06 e 36.07), erro com "Tentar de novo" (36.08) e offline com os itens visíveis e o aviso (36.09), no modelo de `ChatLoadStates`, com `useConnection` da SPEC-035. Sem `tasks.tasks.read` (`usePermissionsState`), o aviso de acesso negado (depende de T023, T029 e T030)
- [x] T032 [P] [US1] Testes da tela em `apps/mobile/src/features/tasks/__tests__/my-tasks-screen.test.js`, com o mock: as três abas com os itens certos, cada uma pedida só ao abrir (cenário 1.1, D16); os grupos na ordem do servidor (cenário 1.2); o sinal de atrasada (cenário 1.3); quem criou em Recebidas e o responsável em Enviadas (cenário 1.4); Concluídas recolhido, que abre ao toque e só então pede a seção (cenário 1.5); aba vazia com a opção de criar (cenário 1.7); sem `tasks.tasks.create`, nenhuma opção de criar; a volta da criação recarrega a aba; sem o campo de busca; erro e offline; a página seguinte ao rolar
- [ ] T033 [US1] Conferir, a partir da tabela "Telas e frames do Figma" de `specs/036-minhas-tarefas/spec.md`, as telas da história de usuário 1 (Minhas tarefas e item da lista, frames 36.01 a 36.09) pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. O campo "Buscar tarefas" dos frames fica de fora (DEC-052 q2), e a aba inicial vai à UX/UI para confirmar. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

**Ponto de verificação**: a história 1 funciona sozinha, pela API local e pelo aplicativo com o mock.

---

## Fase 4: História de usuário 2 - Concluir e mudar o status (Prioridade: P1)

**Objetivo**: o responsável muda o andamento e conclui pelo círculo; quem criou também conclui; os dois reabrem.

**Teste independente**: concluir uma recebida pelo círculo, conferir a data de conclusão e o histórico, e reabri-la (quickstart.md, seção 2, passos 2 e 3).

### Testes da história de usuário 2 (ao menos um por cenário de aceite) ⚠️

- [x] T034 [P] [US2] Teste de contrato de `changeTaskStatus` em `services/tasks-api/tests/contract/test_change_task_status_contract.py`:
  - o responsável conclui: 200, `completedAt`, novo `ETag` e `version + 1` (cenário 2.1);
  - quem criou conclui a enviada: 200 (cenário 2.2);
  - o responsável vai a `inProgress` e volta a `todo`; quem criou tenta `inProgress`: 409 (cenário 2.3);
  - reabrir pelos dois limpa `completedAt`; `done` → `inProgress`: 409 (cenário 2.4);
  - um terceiro: 404, e nada muda; sem `tasks.tasks.update`: 403 (cenário 2.5);
  - `If-Match` antigo: 412; ausente: 428; o mesmo status com `If-Match` antigo: 200 sem nova versão (casos "Concorrência" e "Toque duplo").
- [x] T035 [P] [US2] Teste de integração em `services/tasks-api/tests/integration/test_change_task_status.py`: a conclusão grava `tasks.completed_at` e um item `status_changed` com `status` e `completedAt`, e a reabertura grava o item com `from = done` (cenário 2.4, SC-005); dois pedidos simultâneos de conclusão com a mesma versão recebem os dois 200 e geram uma conclusão, um item de histórico e um evento (caso "Toque duplo"); o responsável muda o status e quem criou conclui com a versão antiga: 412; quem criou troca o responsável e o antigo conclui com a versão antiga: 404, e nada muda (caso "Concorrência", D4)

### Implementação da história de usuário 2

- [x] T036 [US2] Implementar o caso de uso `ChangeTaskStatus` em `services/tasks-api/src/tasks_api/application/change_task_status.py` (D7): lê a tarefa com `visible_task` (T076); o mesmo status devolve a tarefa sem gravar, antes de conferir a versão (D4); senão, sem versão vira "versão ausente"; `can_change_status` (T011); preenche ou limpa `tasks.completed_at`; grava com `save_if_version` (T016) e o item `status_changed` (T013) na mesma transação; emite `TaskStatusChanged` depois do commit. Se a gravação falhar por versão, lê a tarefa de novo, noutra unidade de trabalho e com a regra de quem vê: com o status já igual ao pedido, devolve 200 com ela (toque duplo simultâneo, D4); senão, "versão divergente". Teste unitário em `services/tasks-api/tests/unit/test_change_task_status.py` (depende de T011, T013, T016 e T076)
- [x] T037 [US2] Criar o schema `TaskStatusInput` e a rota `PUT /tasks/{taskId}/status` (`changeTaskStatus`, permissão `tasks.tasks.update`, `If-Match`, 200 com `ETag`, sem as pessoas; D18) em `services/tasks-api/src/tasks_api/api/schemas.py` e `services/tasks-api/src/tasks_api/api/routes/tasks.py`. Retirar o `xfail` de `changeTaskStatus` (T002) (depende de T022 e T036)

### Aplicativo — concluir e status (história 2)

- [ ] T038 [P] [US2] Criar `apps/mobile/src/features/tasks/task-actions-model.js`: as ações que a tela mostra a partir da resposta (`createdById` e `assigneeId` comparados ao próprio `id`, `reminder`, `returned` e `status`), espelhando a tabela da D7 e as regras de D5 a D9 só para esconder o que não cabe; o servidor continua decidindo (princípio VIII). Na concluída, inclusive a devolvida, só Reabrir (frames 36.12 e 36.15, DEC-052 q3); no lembrete concluído, também Excluir, porque a FR-010 não o limita ao não concluído. Também a classificação das falhas novas, ao lado de `taskFailureOf`: 404 (não está mais disponível), 409 e 412 ou 428 (a tarefa mudou). Teste em `apps/mobile/src/features/tasks/__tests__/task-actions-model.test.js`
- [ ] T078 [US2] Acrescentar uma ação opcional ao aviso flutuante: `FloatingNotice` em `apps/mobile/src/features/chat/components/ChatParts/index.jsx` (hoje com `pointerEvents="none"`), `showTaskNotice` em `apps/mobile/src/features/tasks/task-notice.js` e `apps/mobile/src/features/tasks/components/TaskNoticeHost.jsx`. Sem ação, o aviso do Chat e o da criação continuam iguais. Teste em `apps/mobile/src/features/tasks/__tests__/task-notice.test.js`: a ação aparece, é chamada uma vez e fecha o aviso
- [ ] T039 [US2] Ligar o círculo de `TaskListItem` (T030) a `changeTaskStatus` com o `version` do item: o botão fica indisponível até a resposta; no sucesso, aparece o aviso flutuante com "Desfazer" (T078), o item fica riscado no lugar, como "Concluída agora", enquanto o aviso está na tela (frame 36.10), e depois vai para Concluídas. "Desfazer" chama `changeTaskStatus` com `todo` e a `version` devolvida pela conclusão, com o mesmo efeito da reabertura (spec, "Telas e frames do Figma"). O círculo da concluída não faz nada: reabrir é pelo detalhe. No 412 e no 404, recarrega a aba e mostra o aviso; offline, o círculo fica indisponível com o aviso. Atualizar `apps/mobile/src/app/tasks/index.jsx` (depende de T031, T038 e T078)
- [ ] T040 [US2] Criar o componente `apps/mobile/src/features/tasks/components/TaskStatusControl/index.jsx`, usado pelo detalhe na história 3: o seletor "A fazer" e "Em andamento" (`SegmentedControl`), só para o responsável da não concluída (frames 36.11 e 36.14), e as ações Concluir e Reabrir, conforme `task-actions-model`, com `changeTaskStatus` e o tratamento de 404, 409 e 412 (depende de T038)
- [ ] T041 [P] [US2] Testes em `apps/mobile/src/features/tasks/__tests__/complete-task.test.js`: o responsável conclui pelo círculo, e o item vai para Concluídas com o aviso (cenário 2.1); quem criou conclui pelo círculo em Enviadas (cenário 2.2); o toque duplo chama `changeTaskStatus` uma vez (caso "Toque duplo"); "Desfazer" devolve o item a A fazer, com a versão nova; offline, o círculo fica indisponível; e, no `TaskStatusControl`, o responsável vê Em andamento e quem criou não (cenário 2.3), e os dois veem Reabrir na concluída (cenário 2.4). SC-002: concluir pela lista é um toque, sem abrir o detalhe
- [ ] T042 [US2] Conferir, a partir da tabela "Telas e frames do Figma" de `specs/036-minhas-tarefas/spec.md`, as telas da história de usuário 2 (item da lista com o aviso de conclusão, frame 36.10) pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição, e registrar o resultado na descrição do PR, inclusive o "Desfazer" do aviso. O seletor de status e o Reabrir (frames 36.11 e 36.12) são conferidos na T052, com o detalhe

> Os avisos a quem criou, na conclusão e na devolução, são da SPEC-037 (spec, Premissas). Não há tarefa nesta lista; T035 e T054 conferem que o histórico de que ela vai precisar é gravado.

**Ponto de verificação**: as histórias 1 e 2 funcionam de ponta a ponta: a lista e a conclusão pelo círculo.

---

## Fase 5: História de usuário 3 - Ver o detalhe e editar (Prioridade: P2)

**Objetivo**: o detalhe mostra todos os dados e as ações de quem vê; quem criou edita título, descrição, prazo e responsável.

**Teste independente**: quem criou muda o prazo e o responsável de uma enviada; o responsável tenta mudar o prazo e não consegue; conferir o histórico (quickstart.md, seção 2, passos 4 a 6).

### Testes da história de usuário 3 (ao menos um por cenário de aceite) ⚠️

- [x] T043 [P] [US3] Teste de contrato de `getTask` ampliado em `services/tasks-api/tests/contract/test_get_task_detail_contract.py`: `ETag` igual a `"v<version>"`, `createdBy` e `assignee` com nome, a origem no Chat, e a resposta 200 sem as pessoas com Usuários indisponível e sem a foto com Arquivos indisponível; quem criou já inativado aparece com o nome (cenário 3.1, caso "Pessoas (D10)")
- [x] T044 [P] [US3] Teste de contrato de `updateTask` em `services/tasks-api/tests/contract/test_update_task_contract.py`:
  - quem criou edita título, descrição e prazo: 200 e `version + 1` (cenário 3.2);
  - o responsável: 409 (cenário 3.3);
  - a troca por colega da mesma propriedade, e 400 `assignee_not_eligible` para outra propriedade ou inativo (cenário 3.4);
  - o lembrete com um colega vira tarefa (cenário 3.5), e a enviada com quem criou vira lembrete (cenário 3.6);
  - título vazio ou só com espaços: 400 `title`/`required` (cenário 3.7);
  - prazo de ontem: 200, `overdue = true` e `dueGroup` de atrasada na lista (cenário 3.8);
  - corpo vazio: 400 `empty_update`; `status` no corpo: 400; `dueTime` sem prazo gravado nem enviado: 400; `If-Match` antigo: 412; ausente: 428; os mesmos valores: 200 sem nova versão;
  - sem `tasks.tasks.update`: 403 com `requiredPermission` (SC-003, caso "Permissões (D2)").
- [x] T045 [P] [US3] Teste de integração em `services/tasks-api/tests/integration/test_update_task.py`: um item `updated` por pedido, com o anterior e o novo de cada campo alterado (cenário 3.2, SC-004); depois da troca, o antigo responsável recebe 404 no `getTask` e não vê a tarefa em `received`, e o novo a vê (cenários 3.4 e 3.6); a troca grava a propriedade e o setor do novo responsável e os de quem criou ([modelo de dados da SPEC-035](../035-criar-e-atribuir-tarefa/data-model.md), `tasks.assignee_property_id`, `tasks.assignee_sector_id`, `tasks.created_by_property_id` e `tasks.created_by_sector_id`); a escolha de si mesmo deixa a propriedade e o setor do responsável nulos

### Implementação da história de usuário 3

- [x] T046 [US3] Ampliar `GetTask` (`services/tasks-api/src/tasks_api/application/get_task.py`, da SPEC-035) para resolver quem criou, o responsável e quem devolveu com `task_people` (T020), com foto; a rota passa a entregar o access token de quem pede (`get_access_token`). O `ETag` da rota já vem de T021 (depende de T020 e T021)
- [x] T047 [US3] Implementar o caso de uso `UpdateTask` em `services/tasks-api/src/tasks_api/application/update_task.py` (D6):
  - lê com `visible_task` (T076); `can_edit` (T011); sem versão vira "versão ausente";
  - normaliza título, descrição e prazo com as regras da SPEC-035 (`domain/task.py`); `dueDate` nulo limpa também `dueTime`;
  - responsável: igual ao atual, nada a conferir; igual a quem criou, vira lembrete; um colega, uma chamada a `lookup([quem criou, colega])`, fora da transação, com a mesma conferência de `CreateTask`, extraída de `create_task.py` para `services/tasks-api/src/tasks_api/application/assignee_eligibility.py` (D21), sem revelar o caso. Nos dois últimos, limpa `tasks.returned_by`, `tasks.returned_at` e `tasks.return_reason`;
  - nada mudou: devolve a tarefa sem gravar;
  - grava com `save_if_version` e o item `updated` na mesma transação; emite `TaskUpdated`.

  Teste unitário em `services/tasks-api/tests/unit/test_update_task.py`: os casos de T044 sem HTTP e a ausência de chamada a Usuários quando o responsável não muda (depende de T011, T013, T016 e T076)
- [x] T048 [US3] Criar o schema `TaskUpdateInput` (com `minProperties`, `extra="forbid"` e os campos que aceitam `null`, distinguindo "ausente" de "nulo" por `model_fields_set`; o corpo vazio dá a razão `empty_update`, que `_reason` em `api/errors.py` ainda não conhece, e `title` e `assigneeId` não aceitam `null`) e a rota `PATCH /tasks/{taskId}` (`updateTask`, permissão `tasks.tasks.update`, `If-Match`, 200 com `ETag`, sem as pessoas; D18) em `services/tasks-api/src/tasks_api/api/schemas.py` e `services/tasks-api/src/tasks_api/api/routes/tasks.py`. Retirar o `xfail` de `updateTask` (T002) (depende de T022 e T047)

### Aplicativo — detalhe e edição (história 3)

- [ ] T049 [US3] Criar a tela de detalhe `apps/mobile/src/app/tasks/[id]/index.jsx` e registrá-la em `apps/mobile/src/app/tasks/_layout.jsx`: título, descrição, prazo, status (com `TaskStatusControl`, T040), quem criou e responsável, com nome e foto (o cargo e a propriedade dos frames estão em plan.md, P2), origem (`TaskSourceLink`, da SPEC-035, que nesta spec não abre a conversa; DEC-034) e datas; as ações que `task-actions-model` permite (Editar, Devolver e Excluir entram nas histórias 4 e 5). Estados: preenchido (36.12 a 36.14), sem permissão para editar, na visão do responsável (36.11), erro de alteração recusada com a tarefa atualizada no 412 (36.15; o aviso sai sem dizer quem mudou, que a API não devolve) e offline com as ações indisponíveis (36.16). No 404, o aviso de que a tarefa não está mais disponível e a volta para a lista (depende de T023 e T040)
- [ ] T079 [US3] Extrair os campos do formulário de `apps/mobile/src/app/tasks/new.jsx` para `apps/mobile/src/features/tasks/components/TaskFormFields/index.jsx` (título, descrição, origem, responsável e prazo, com as mensagens de erro), sem mudar textos nem comportamento (D21). Os testes de criação da SPEC-035 continuam verdes sem alteração
- [ ] T050 [US3] Criar a tela de edição `apps/mobile/src/app/tasks/[id]/edit.jsx`, registrada em `apps/mobile/src/app/tasks/_layout.jsx`, com `TaskFormFields` (T079), o modelo do formulário da SPEC-035 (`apps/mobile/src/features/tasks/task-form-model.js`) e o `AssigneePicker`: título, descrição, prazo e responsável, enviando só o que mudou com o `version` lido. Estados: preenchido, erro de validação do título mantendo o resto, salvando com o botão indisponível (36.17 a 36.19); o aviso "sai de Lembretes e vai para Enviadas" ao escolher um colega num lembrete (36.20); no 400 `assignee_not_eligible`, o aviso no campo e a escolha reaberta; no 412, a volta ao detalhe atualizado, com o aviso do frame 36.15 (D4); depois de salvar, o detalhe consulta `getTask` de novo (D18); offline, salvar indisponível com o texto mantido. Acrescentar ao modelo do formulário o estado inicial a partir da tarefa e a montagem do corpo do `PATCH` só com os campos alterados: "Eu (lembrete)" manda o `id` de quem criou em `assigneeId`, e a devolvida sem escolha nova não manda `assigneeId`, para não virar lembrete sem querer, com teste em `apps/mobile/src/features/tasks/__tests__/task-form-model.test.js` (depende de T049 e T079)
- [ ] T051 [P] [US3] Testes em `apps/mobile/src/features/tasks/__tests__/task-detail-and-edit.test.js`: o toque no item abre o detalhe com os dados e a origem (cenário 3.1); quem criou edita e salva, e o detalhe mostra os valores novos (cenário 3.2); o responsável não vê Editar (cenário 3.3); escolher um colega num lembrete mostra o aviso e, ao salvar, o item sai de Lembretes (cenário 3.5); título vazio mostra o aviso no campo (cenário 3.7); o 412 na edição volta ao detalhe atualizado com o aviso (caso "Concorrência"); o 404 avisa e volta para a lista; offline mantém o texto
- [ ] T052 [US3] Conferir, a partir da tabela "Telas e frames do Figma" de `specs/036-minhas-tarefas/spec.md`, as telas da história de usuário 3 (detalhe e edição, frames 36.11 a 36.20) pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição, e registrar o resultado na descrição do PR

**Ponto de verificação**: a história 3 funciona sozinha: detalhe, edição e troca de responsável, pela API e pelo aplicativo.

---

## Fase 6: História de usuário 4 - Devolver uma tarefa recebida (Prioridade: P2)

**Objetivo**: o responsável devolve com motivo; a tarefa fica Devolvida em Enviadas para quem criou, que a atribui de novo ou a conclui.

**Teste independente**: o responsável devolve com motivo; ela some para ele e aparece Devolvida para quem criou; quem criou a atribui a outro colega (quickstart.md, seção 2, passos 7 e 10).

### Testes da história de usuário 4 (ao menos um por cenário de aceite) ⚠️

- [x] T053 [P] [US4] Teste de contrato de `returnTask` em `services/tasks-api/tests/contract/test_return_task_contract.py`:
  - o responsável devolve com motivo: 204; em `sent` de quem criou, `returned = true`, `status = todo` e sem `assignee`; o `getTask` de quem criou traz `returnInfo`; quem devolveu recebe 404 e não a vê em `received` (cenário 4.1);
  - motivo vazio ou só com espaços: 400 `reason`/`required` (cenário 4.2);
  - quem criou escolhe outro colega na devolvida: `returned = false`, sem `returnInfo` (cenário 4.3);
  - quem criou escolhe a si mesmo: vira lembrete (cenário 4.4);
  - quem criou conclui a devolvida: 200 `done`, ainda com `returned = true` e `returnInfo`, e o item aparece em `sent`, na seção `completed` (cenário 4.5, DEC-051 q1);
  - no lembrete, na concluída e pedido por quem criou: 409 (cenário 4.7);
  - `If-Match` antigo: 412; ausente: 428;
  - sem `tasks.tasks.update`: 403 com `requiredPermission` (SC-003, caso "Permissões (D2)").
- [x] T054 [P] [US4] Teste de integração em `services/tasks-api/tests/integration/test_return_task.py`: a devolução grava `tasks.returned_by`, `tasks.returned_at` e `tasks.return_reason`, deixa `tasks.assignee_id` nulo e grava o item `returned` com quem devolveu, o motivo em `changes`, `occurred_at` e `assigneeId` com `to` nulo; o `TaskReturned` sai sem o motivo (cenário 4.6)
- [x] T055 [P] [US4] Testes da reconciliação com a devolvida, em `services/tasks-api/tests/unit/test_reassignment.py`, `services/tasks-api/tests/unit/test_reconcile_assignees_job.py` e `services/tasks-api/tests/integration/test_reconcile_assignees.py` (da SPEC-035): a devolvida fica fora do passo do responsável; com quem criou inativo e gestor ativo, passa ao gestor, limpa a devolução e grava `assignee_changed_by_system` com o motivo `creator_inactivated`; sem gestor, nada muda e o log registra `task_without_active_owner`; quem criou transferido não muda a devolvida, só a propriedade e o setor guardados dele, sem histórico nem versão nova (D19) (caso "Devolvida com quem criou inativado", D13, ADR-046)

### Implementação da história de usuário 4

- [x] T056 [US4] Implementar o caso de uso `ReturnTask` em `services/tasks-api/src/tasks_api/application/return_task.py` (D5): lê com `visible_task` (T076); `can_return` (T011); `normalize_return_reason` (T009); sem versão vira "versão ausente"; deixa nulos `tasks.assignee_id`, `tasks.assignee_property_id` e `tasks.assignee_sector_id`, preenche os dados da devolução e volta `status` para `todo`; grava com `save_if_version` e o item `returned` na mesma transação; emite `TaskReturned`. Teste unitário em `services/tasks-api/tests/unit/test_return_task.py` (depende de T009, T011, T013, T016 e T076)
- [x] T057 [US4] Criar o schema `TaskReturnInput`, sem tamanho mínimo, para o motivo vazio chegar ao domínio e dar `required`, como o título, e a rota `POST /tasks/{taskId}/return` (`returnTask`, permissão `tasks.tasks.update`, `If-Match`, 204) em `services/tasks-api/src/tasks_api/api/schemas.py` e `services/tasks-api/src/tasks_api/api/routes/tasks.py`. Retirar o `xfail` de `returnTask` (T002) (depende de T022 e T056)
- [x] T058 [US4] Na reconciliação da SPEC-035, acrescentar o passo da devolvida (D13): em `services/tasks-api/src/tasks_api/domain/reassignment.py`, a decisão "quem criou inativado, tarefa devolvida aberta" (passar ao gestor ativo de quem criou e limpar a devolução, ou não mudar e avisar `task_without_active_owner`); em `services/tasks-api/src/tasks_api/application/reconcile_assignees.py`, pular as tarefas sem responsável no passo do responsável (`_people_of`, `_resolve_managers`, `_decide` e `_history_entry` hoje supõem `assignee_id` preenchido, e a passagem inteira falharia; por isso esta tarefa é entregue junto com a T057), consultar quem criou das devolvidas abertas no lote de `lookup` e resolver o gestor com `tasks.created_by_property_id` e `tasks.created_by_sector_id` ([modelo de dados da SPEC-035](../035-criar-e-atribuir-tarefa/data-model.md); a transição está em `data-model.md`, "Transições"). Com quem criou ativo, só atualizar a propriedade e o setor guardados dele (D19) (depende de T013 e T016)

### Aplicativo — devolução (história 4)

- [ ] T059 [US4] Criar o componente `apps/mobile/src/features/tasks/components/ReturnTaskSheet/index.jsx`: o motivo obrigatório e a confirmação (frame 36.21), o aviso no campo sem motivo (36.22), salvar indisponível enquanto envia; no sucesso, o aviso flutuante e a volta para a lista, de onde a tarefa saiu (36.23); no 412, o aviso e a tarefa recarregada; offline, indisponível com o aviso. Ligar ao detalhe (`apps/mobile/src/app/tasks/[id]/index.jsx`) pela ação Devolver, que só aparece ao responsável de tarefa não concluída que não é lembrete (`task-actions-model`) (depende de T049)
- [ ] T060 [US4] No detalhe (`apps/mobile/src/app/tasks/[id]/index.jsx`), a visão de quem criou da devolvida (frame 36.24): a marca "Devolvida", o motivo, quem devolveu e quando, sem responsável, com as ações de atribuir a outra pessoa (abre a edição já na escolha do responsável) e concluir. Depois de concluída, o selo Concluída e só Reabrir no lugar das duas, com o motivo ainda à vista (DEC-052 q3). No item da lista, a marca "Devolvida" (T030) (depende de T049 e T050)
- [ ] T061 [P] [US4] Testes em `apps/mobile/src/features/tasks/__tests__/return-task.test.js`: devolver com motivo mostra o aviso, volta para a lista e a tarefa sai de Recebidas (cenário 4.1); sem motivo, o aviso no campo, sem chamada (cenário 4.2); na conta de quem criou, a devolvida aparece em Enviadas com a marca e o motivo, e atribuir a outro colega tira a marca (cenários 4.1 e 4.3); concluída sem atribuir, continua marcada em Concluídas, e o detalhe só mostra Reabrir (cenário 4.5, DEC-051 q1 e DEC-052 q3); no lembrete não há Devolver (cenário 4.7)
- [ ] T062 [US4] Conferir, a partir da tabela "Telas e frames do Figma" de `specs/036-minhas-tarefas/spec.md`, as telas da história de usuário 4 (devolver e detalhe da devolvida, frames 36.21 a 36.24) pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição, e registrar o resultado na descrição do PR

**Ponto de verificação**: a história 4 funciona sozinha, inclusive a devolvida com quem criou inativado (quickstart.md, seção 2, passo 10).

---

## Fase 7: História de usuário 5 - Excluir um lembrete (Prioridade: P3)

**Objetivo**: quem criou exclui o lembrete depois de confirmar; a tarefa atribuída não se exclui.

**Teste independente**: excluir um lembrete e conferir que ele some e que o histórico fica; tentar excluir uma tarefa atribuída e conferir a recusa (quickstart.md, seção 2, passo 8).

### Testes da história de usuário 5 (ao menos um por cenário de aceite) ⚠️

- [ ] T063 [P] [US5] Teste de contrato de `deleteTask` em `services/tasks-api/tests/contract/test_delete_task_contract.py`: quem criou exclui o lembrete com `If-Match`: 204, e depois o `getTask` dá 404 e o lembrete sai de `reminders` (cenário 5.1); a tarefa atribuída, por quem criou ou pelo responsável, e a devolvida: 409 (cenário 5.3); `If-Match` antigo: 412; ausente: 428; sem `tasks.tasks.update`: 403
- [ ] T064 [P] [US5] Teste de integração em `services/tasks-api/tests/integration/test_delete_reminder.py`: a linha fica com `tasks.deleted_at` e `tasks.deletion_reason = deleted_by_creator`, o histórico ganha `deleted`, com `deletedAt` em `changes` (SC-004), e mantém os itens anteriores, e o `ReminderDeleted` sai; a guarda da SPEC-035 (`jobs/purge_expired.py`) conta o prazo de `tasks.deleted_at` no lembrete não concluído (cenário 5.1, ADR-046; o concluído e depois excluído está em plan.md, P3)

### Implementação da história de usuário 5

- [ ] T065 [US5] Implementar o caso de uso `DeleteTask` em `services/tasks-api/src/tasks_api/application/delete_task.py` (D9): lê com `visible_task` (T076); `can_delete` (T011); sem versão vira "versão ausente"; preenche `tasks.deleted_at` e `tasks.deletion_reason`; grava com `save_if_version` e o item `deleted` na mesma transação; emite `ReminderDeleted`. Teste unitário em `services/tasks-api/tests/unit/test_delete_task.py` (depende de T011, T013, T016 e T076)
- [ ] T066 [US5] Criar a rota `DELETE /tasks/{taskId}` (`deleteTask`, permissão `tasks.tasks.update`, `If-Match`, 204) em `services/tasks-api/src/tasks_api/api/routes/tasks.py`. Retirar o último `xfail` (T002) (depende de T022 e T065)
- [ ] T067 [US5] No detalhe (`apps/mobile/src/app/tasks/[id]/index.jsx`), a ação Excluir, só no lembrete, concluído ou não (`task-actions-model`, FR-010), com a confirmação em `AppModal` (frame 36.25); no sucesso, o aviso flutuante e a volta para a lista, sem o lembrete (36.26); cancelar não chama nada; offline, indisponível com o aviso (depende de T049)
- [ ] T068 [P] [US5] Testes em `apps/mobile/src/features/tasks/__tests__/delete-reminder.test.js`: confirmar exclui, mostra o aviso e o lembrete sai de Lembretes (cenário 5.1); cancelar não chama `deleteTask` (cenário 5.2); na tarefa atribuída e na devolvida não há Excluir (cenário 5.3)
- [ ] T069 [US5] Conferir, a partir da tabela "Telas e frames do Figma" de `specs/036-minhas-tarefas/spec.md`, as telas da história de usuário 5 (excluir lembrete, frames 36.25 e 36.26) pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição, e registrar o resultado na descrição do PR

**Ponto de verificação**: todas as histórias funcionam de forma independente.

---

## Fase 8: Acabamento e assuntos transversais

**Objetivo**: documentação, verificação completa e a descrição do PR.

- [ ] T070 [P] Atualizar `services/tasks-api/README.md`: as operações novas, o `If-Match` e a terceira permissão no comando de concessão, citando a spec e o contrato pelo link, sem copiar regras (AGENTS.md, "Código")
- [ ] T071 [P] Mudar o `x-sura-status` das operações implementadas para `IMPLEMENTADO` no [Contrato OpenAPI de Gerenciamento de Tarefas](../../docs/04-contratos/openapi/gerenciamento-de-tarefas.openapi.yaml) (`listMyTasks`, `updateTask`, `changeTaskStatus`, `returnTask` e `deleteTask`), com a linha "Origem da alteração" atualizada e a frase da versão 0.2.0 que diz que nenhuma operação estava implementada corrigida (D1). Rodar `npx @redocly/cli lint gerenciamento-de-tarefas`
- [ ] T072 Teste de desempenho manual do SC-001 (`specs/036-minhas-tarefas/spec.md`): `listMyTasks` com 200 itens abertos na aba e Usuários dublado com 100 ms de latência; a tela abre em até 2 segundos no ambiente local. Anotar o tempo na descrição do PR
- [ ] T073 Rodar todas as verificações da seção 1 do quickstart.md (`ruff`, `pytest` do `tasks-api` com os testes de integração e do `users-api`, o lint do Redocly e `npm test` e `npm run lint` em `apps/mobile`) e corrigir o que falhar
- [ ] T074 Percorrer as seções 2 e 3 de `specs/036-minhas-tarefas/quickstart.md` no ambiente local e no aplicativo (verificação manual) e anotar o resultado de cada passo na descrição do PR
- [ ] T075 Preparar a descrição do PR a partir de `specs/036-minhas-tarefas/plan.md` e `specs/036-minhas-tarefas/contracts/README.md`:
  - os cenários cobertos e onde está o teste de cada um; os avisos a quem criou, que são da SPEC-037;
  - as decisões do Tech Lead de 2026-12-08 no formato Decisão / Motivo / Como desfazer (D2, D5 e D13), com as revisões do ADR-047, do ADR-046 e do ADR-019, e as de 2026-12-14 (D16 a D25);
  - os passos de implantação: registrar o catálogo `tasks` com as três permissões e rodar `python -m users_api.grant_permissions_to_all_roles` em cada ambiente;
  - o resultado da conferência com o Figma, tela por tela (T033, T042, T052, T062 e T069);
  - as pendências não bloqueantes do plan.md;
  - os documentos que citam os arquivos alterados (AGENTS.md, "Documentos", item 6): o contrato de Tarefas, o ADR-047, o ADR-046 e o ADR-019, citados pelas SPEC-035, SPEC-037, SPEC-038 e SPEC-039, e o pedido às duas últimas para trocar ADR-045 por ADR-047

---

## Dependências e ordem de execução

### Dependências entre fases

- **Preparação (Fase 1)**: sem espera; a SPEC-035 já está nesta branch.
- **Base (Fase 2)**: depende da Fase 1 e bloqueia todas as histórias.
- **História 1 (Fase 3)**: depende da Base.
- **História 2 (Fase 4)**: depende da Base. O círculo (T039) depende da tela da história 1 (T031); a API e o `TaskStatusControl` não.
- **História 3 (Fase 5)**: depende da Base e do `TaskStatusControl` (T040), da história 2. A API pode correr em paralelo com as histórias 1 e 2.
- **História 4 (Fase 6)**: depende da Base; a tela depende do detalhe e da edição (T049 e T050). A reconciliação (T055 e T058) pode correr em paralelo com tudo depois da Base, mas entra antes ou junto da rota de devolução (T057).
- **História 5 (Fase 7)**: depende da Base; a tela depende do detalhe (T049).
- **Acabamento (Fase 8)**: depende de todas as anteriores.
- **Fora desta lista**: os avisos da SPEC-037.

### Dentro de cada história

- Os testes são escritos antes e falham antes da implementação.
- Domínio antes dos casos de uso; casos de uso antes das rotas; backend antes da tela, mas a tela pode começar com o mock do aplicativo (T023).
- Cada tarefa só termina com os seus testes passando.

### Oportunidades de paralelismo

- Fase 2: o domínio (T008 a T013), T014, T015, T020 e o `users-api` (T017 a T019) em paralelo; o aplicativo (T023) em paralelo com o backend.
- Depois da Base, as rotas das histórias 1 a 5 podem ser divididas entre duas pessoas: uma na lista e no status (T024 a T028, T034 a T037), outra na edição, na devolução e na exclusão (T043 a T048, T053 a T058, T063 a T066).
- O aplicativo de cada história começa com o mock enquanto a API correspondente é feita.

---

## Exemplo de paralelismo: história de usuário 1

```bash
# Os testes da história 1, juntos:
Tarefa: "T024 Teste de contrato de listMyTasks em services/tasks-api/tests/contract/test_list_my_tasks_contract.py"
Tarefa: "T025 Teste de integração em services/tasks-api/tests/integration/test_list_my_tasks.py"

# O aplicativo, em paralelo com o backend (arquivos diferentes):
Tarefa: "T029 Modelo da tela em apps/mobile/src/features/tasks/my-tasks-model.js"
Tarefa: "T030 TaskListItem e TaskStatusBadge em apps/mobile/src/features/tasks/components/"
```

---

## Estratégia de implementação

### MVP primeiro (histórias 1 e 2, as duas P1)

1. Concluir as Fases 1 e 2.
2. Concluir a Fase 3: Minhas tarefas, da API ao aplicativo.
3. Concluir a Fase 4: concluir pelo círculo. A lista sem o círculo não fecha a demanda, que é o que mede o tempo de ciclo (spec, história 2).
4. **Parar e validar**: quickstart.md, seção 2, passos 1 a 3, e seção 3, passos 1 e 2.

### Entrega incremental

1. Preparação e Base: migração, permissão e concorrência, sem rotas novas.
2. Histórias 1 e 2: lista e conclusão (MVP, plan.md, "Ordem de entrega").
3. História 3: detalhe e edição.
4. História 4: devolução e o passo da reconciliação.
5. História 5: exclusão do lembrete.
6. Acabamento e PR pronto para revisão quando a implementação termina (AGENTS.md, Spec-Driven Development, regra 3). O merge vem depois da aprovação do QA.

## Observações

- Tarefas [P] mexem em arquivos diferentes e não dependem de tarefa incompleta.
- O rótulo [História] liga a tarefa à história do spec.md. As Fases 1, 2 e 8 não têm rótulo, porque servem a mais de uma história.
- Uma dúvida que o plano não responde vai ao Tech Lead como proposta de ajuste do `plan.md`, na mesma branch (constituição, I).
- Uma mudança de comportamento durante a implementação altera o `spec.md` e o `plan.md` antes do merge.
