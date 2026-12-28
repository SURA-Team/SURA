# tasks-api — Serviço de Gerenciamento de Tarefas

Serviço de Gerenciamento de Tarefas do SURA, criado pela [SPEC-035 — Criar e atribuir tarefa](../../specs/035-criar-e-atribuir-tarefa/spec.md) e ampliado pela [SPEC-036 — Minhas tarefas](../../specs/036-minhas-tarefas/spec.md), pela [SPEC-038 — Painel da equipe](../../specs/038-painel-da-equipe/spec.md) e pela [SPEC-039 — Busca e filtros de tarefas](../../specs/039-busca-de-tarefas/spec.md). Guarda as tarefas e o histórico de cada uma e expõe o [Contrato OpenAPI de Gerenciamento de Tarefas](../../docs/04-contratos/openapi/gerenciamento-de-tarefas.openapi.yaml). As decisões técnicas estão no [plano da SPEC-035](../../specs/035-criar-e-atribuir-tarefa/plan.md), na [pesquisa](../../specs/035-criar-e-atribuir-tarefa/research.md) e no [modelo de dados](../../specs/035-criar-e-atribuir-tarefa/data-model.md), e no [plano](../../specs/036-minhas-tarefas/plan.md), na [pesquisa](../../specs/036-minhas-tarefas/research.md) e no [modelo de dados](../../specs/036-minhas-tarefas/data-model.md) da SPEC-036; as regras de negócio, no [ADR-046 — Guarda e troca automática de responsável das tarefas](../../docs/02-arquitetura/adrs/ADR-046-guarda-e-troca-automatica-de-responsavel-das-tarefas.md), no [ADR-047 — Quem atribui e quem vê tarefas](../../docs/02-arquitetura/adrs/ADR-047-quem-atribui-e-quem-ve-tarefas.md) e nas decisões citadas na spec.

Este README descreve só como o código funciona e como trabalhar nele.

## Situação

Da SPEC-035, entregues as histórias 1 a 4 (Fases 1 a 7 do [`tasks.md`](../../specs/035-criar-e-atribuir-tarefa/tasks.md)): `createTask`, `getTask` e `listAssigneeOptions`, a troca automática do responsável inativado ou transferido e a guarda de 5 anos. A tarefa aceita a origem no Chat; a ação "Criar tarefa" na mensagem é da história 5 da SPEC-030 (DEC-034).

Da [SPEC-036](../../specs/036-minhas-tarefas/spec.md), as cinco operações do contrato 0.2.0:

| Operação | Rota | Para |
| --- | --- | --- |
| `listMyTasks` | `GET /tasks` | Uma página de uma aba de Minhas tarefas, com as contagens por grupo |
| `updateTask` | `PATCH /tasks/{taskId}` | Editar os campos enviados, inclusive o responsável |
| `changeTaskStatus` | `PUT /tasks/{taskId}/status` | Mudar o andamento, concluir e reabrir |
| `returnTask` | `POST /tasks/{taskId}/return` | Devolver a tarefa a quem criou |
| `deleteTask` | `DELETE /tasks/{taskId}` | Excluir o lembrete |

Da [SPEC-038](../../specs/038-painel-da-equipe/spec.md), as três operações do Painel da equipe, com as decisões no [plano](../../specs/038-painel-da-equipe/plan.md) e no [ADR-061 — Avisos de tarefa e Painel da equipe](../../docs/02-arquitetura/adrs/ADR-061-avisos-de-tarefa-e-painel-da-equipe.md):

| Operação | Rota | Para |
| --- | --- | --- |
| `getTeamAccess` | `GET /tasks/team/access` | Saber se quem pede é gestor de alguma unidade |
| `getTeamPanel` | `GET /tasks/team` | Indicadores, unidades e pessoas da equipe, com o filtro por unidade |
| `listTeamMemberTasks` | `GET /tasks/team/members/{userId}/tasks` | As tarefas atribuídas a uma pessoa da equipe, só para leitura |

A equipe não é guardada: `application/team_scope.py` a deriva a cada pedido, das unidades de que a pessoa é gestor (`getOrganizationalManagerUnits`, em Estrutura) e de quem está ativo nelas (`listUserDirectory` com `sectorId`, em Usuários), sem o próprio gestor. O principal de um setor responde ao principal da propriedade (DEC-093) e entra sozinho na equipe dele, sem os demais colaboradores do setor. Com qualquer um dos dois fora do ar, a resposta é 503. Os indicadores e os números de cada pessoa saem de uma consulta agregada por responsável, sobre as tarefas atribuídas à equipe por outra pessoa, sem lembretes, devolvidas nem excluídas; o percentual no prazo, de `domain/team_indicators.py`. `getTask` ganhou a terceira via de leitura, a do gestor do responsável (`application/visible_task.py`): ele lê, e qualquer alteração que não seja dele responde 409. O log `tasks_team_panel` leva só contagens e latências, sem nomes nem títulos.

Da [SPEC-039](../../specs/039-busca-de-tarefas/spec.md), as duas operações da busca (contrato 0.5.0):

| Operação | Rota | Para |
| --- | --- | --- |
| `searchTasks` | `GET /tasks/search` | Buscar por texto (título e descrição) e filtros, no que a pessoa vê, inclusive as concluídas há mais de 30 dias |
| `listSearchAssignees` | `GET /tasks/search/assignees` | As pessoas do filtro de responsável |

O texto buscável fica na coluna `tasks.search_text`, gravada junto com o título e a descrição em `add` e `save_if_version` (`infrastructure/postgres_task_repository.py`), com a normalização de `domain/search_text.py`. O índice de texto (`ix_tasks_search_text`) só existe no PostgreSQL. Com `scope=team`, o alcance são as tarefas atribuídas à equipe por outra pessoa, com a equipe derivada por `application/team_scope.py` a cada pedido: quem não é gestor recebe 403 `TASK_TEAM_NOT_MANAGER`, e com Estrutura ou Usuários fora do ar a resposta é 503. Com `scope=mine`, nenhum outro serviço é consultado para o alcance. Cada busca escreve uma linha JSON (`eventType` `tasks_search`) com o alcance, os nomes dos filtros, o total e a latência, sem o texto buscado.

As quatro alterações exigem o cabeçalho `If-Match` com a versão lida: a do `ETag` de `getTask`, no formato `"v3"`, ou o `version` do item da lista. O formato está em `api/etag.py`; a gravação por versão, em `save_if_version`; e as respostas 412 e 428, no [Contrato OpenAPI de Gerenciamento de Tarefas](../../docs/04-contratos/openapi/gerenciamento-de-tarefas.openapi.yaml).

## Camadas

```text
src/tasks_api/
|-- api/             dependências (autenticação, correlação), erros, validação estrita e rotas
|-- application/     casos de uso e portas (Usuários, Estrutura, Arquivos, auditoria, repositórios)
|-- domain/          tarefa, histórico, troca do responsável, auditoria e permissões, sem banco nem HTTP
|-- infrastructure/  modelos SQLAlchemy, repositórios PostgreSQL, clientes HTTP e auditoria em log
|-- jobs/            reconciliação do responsável, expurgo e preenchimento do texto buscável
|-- register_permission_catalog.py
`-- main.py
```

- O banco é o `sura_tarefas`, com migrações em `alembic/`. A migração cria `tasks` e `task_history` e dá as permissões de cada papel: o serviço (`sura_tarefas_app`) só lê e inclui no histórico; só o expurgo (`sura_tarefas_expurgo`) apaga. O dono (`sura_tarefas`) roda as migrações.
- O serviço não guarda nome, foto nem cargo dos colaboradores: busca-os em Usuários (`lookupUserDirectory` e `listUserDirectory`), Estrutura Organizacional (`lookupJobTitlesByIds`, `resolveOrganizationalManager` e `getOrganizationalManagerUnits`) e Arquivos (`issueFileReadUrl`).
- Os clientes HTTP (`infrastructure/clients/`) têm timeout, retentativa só de leitura, circuit breaker por serviço e propagam `X-Correlation-ID`. Com `SERVICE_CLIENT_SECRET`, enviam o token de serviço (ADR-031), um por destino; sem ele, as chamadas saem sem o token, o que só `local` e `test` aceitam.
- O access token é validado pela Auth API, em `getCurrentUserPermissions`, como no `org-api` e no `chat-api`.
- A auditoria sai em log estruturado (`StructuredLogAuditTrail`, ADR-008) e nunca leva título, descrição nem motivo da devolução da tarefa.

## Avisos de tarefa

Da [SPEC-037 — Prazos e avisos](../../specs/037-prazos-e-avisos/spec.md), com as decisões no [plano](../../specs/037-prazos-e-avisos/plan.md) e no [modelo de dados](../../specs/037-prazos-e-avisos/data-model.md). O tasks-api só publica eventos em `publishNotifications`, do [Contrato OpenAPI de Notificações](../../docs/04-contratos/openapi/notificacoes.openapi.yaml); a central, o push e o agrupamento são do `notifications-api`.

- **Avisos de mudança** (`tasks.taskAssigned`, `taskCompleted`, `taskReturned`, `taskReassigned` e `dueDateChanged`): as regras de quem recebe estão em `domain/task_notices.py`. Os casos de uso gravam o pedido em `notification_outbox`, na mesma transação da alteração, e o publicam logo depois da resposta, em segundo plano (`application/notice_publisher.py`, `api/deferred_notifications.py` e `infrastructure/immediate_notification_publisher.py`). A ação nunca depende do Serviço de Notificações nem espera por ele: o que falhar fica no pedido. A reconciliação do responsável avisa o novo responsável sem `actorId` e publica os avisos da passagem juntos, no fim.
- **Avisos de prazo** (`tasks.dueEve`, `dueToday` e `taskOverdue`): a rotina `publish_deadline_notices` lê o estado vigente das tarefas abertas com responsável e prazo, sem fila de agendamento. Os horários e a etapa devida estão em `domain/deadline_notices.py`, no fuso `TASKS_TIME_ZONE`. As colunas `tasks.notice_anchor_at` e `tasks.deadline_notice_stage` guardam desde quando os avisos valem e a última etapa tratada; voltam ao começo quando o prazo muda, quando a tarefa é reaberta e quando muda o responsável, sem mudar a `version`. O aviso de horário anterior à âncora ou passado há mais de 2 horas não sai.
- **Pedido de envio**: a rotina `publish_notifications` repete o que não foi aceito, com espera de 5 segundos a 5 minutos (uma hora quando o Serviço de Notificações recusou com 400 ou 403), e apaga o pedido aceito ou com mais de 30 dias (`application/notification_outbox.py`). Antes de cada tentativa, o aviso de prazo é conferido com o estado vigente da tarefa (`application/stale_deadline_notices.py`): o de tarefa concluída, devolvida, excluída, passada a outra pessoa ou com outro prazo, e o de horário passado há mais de 2 horas, é apagado sem sair.
- O evento leva só identificadores: o tipo, a tarefa (`itemId`), quem recebe, quem agiu e a hora, sem `params`, título, descrição nem motivo da devolução. A chave é `{tarefa}:{tipo}:{versão}` nos avisos de mudança e `{tarefa}:{tipo}:{âncora}` nos de prazo; o `groupKey` dos avisos de prazo junta os do mesmo tipo e horário num push só.
- Os logs das duas rotinas (`infrastructure/notice_log.py`) levam só contagens, chaves, tipos, códigos de erro e a correlação.

## Como rodar

Com o Compose da raiz, o serviço sobe com o banco, as migrações (`tasks-api-init`), o registro do catálogo (`tasks-api-catalogo`) e as rotinas `tasks-assignee-reconciliation`, `tasks-notifications` (pedido de envio, a cada 30 segundos) e `tasks-deadline-notices` (avisos de prazo, a cada 60 segundos); o acesso é pelo gateway, em `/api/v1/tasks`. Veja o [README da raiz](../../README.md).

Fora do Docker:

```bash
cd services/tasks-api
python -m pip install -e "../../packages/python/sura-common[dev]" -e ".[dev]"
alembic upgrade head
uvicorn tasks_api.main:app --port 8050
```

### Variáveis

Lidas em `src/tasks_api/settings.py`.

| Variável | Padrão | Para |
| --- | --- | --- |
| `DATABASE_URL` | — | Banco do serviço (papel `sura_tarefas_app`; nas migrações, o dono) |
| `TASKS_PURGE_DATABASE_URL` | — | Banco do expurgo, com o papel `sura_tarefas_expurgo` |
| `SURA_ENV` | `local` | Ambiente. Fora de `local` e `test`, `SERVICE_CLIENT_SECRET` é obrigatório |
| `SERVICE_CLIENT_SECRET` | — | Segredo do cliente de serviço `gerenciamento-de-tarefas` na Auth API |
| `AUTH_API_BASE_URL`, `USERS_API_BASE_URL`, `ORG_API_BASE_URL`, `FILES_API_BASE_URL` | `http://localhost:<porta>/api/v1` | URLs-base das dependências, já com `/api/v1` |
| `<DEPENDÊNCIA>_TIMEOUT_SECONDS`, `_MAX_RETRIES`, `_CIRCUIT_FAILURE_THRESHOLD`, `_CIRCUIT_RESET_SECONDS` | `2`, `1`, `5`, `30` | Limites de cada dependência (prefixos `AUTH_API`, `USERS_API`, `ORG_API` e `FILES_API`) |
| `NOTIFICATIONS_API_BASE_URL` | `http://localhost:8060/api/v1` | URL-base do Serviço de Notificações, já com `/api/v1` |
| `NOTIFICATIONS_API_TIMEOUT_SECONDS` | `3` | Timeout da publicação dos avisos |
| `TASKS_TIME_ZONE` | `America/Sao_Paulo` | Fuso do cálculo de atraso (`overdue`) e dos horários dos avisos de prazo |
| `TASKS_RECONCILIATION_INTERVAL_SECONDS` | `900` | Intervalo da reconciliação no Compose |
| `TASKS_NOTIFICATIONS_INTERVAL_SECONDS` | `30` | Intervalo do pedido de envio no Compose |
| `TASKS_DEADLINE_NOTICES_INTERVAL_SECONDS` | `60` | Intervalo dos avisos de prazo no Compose |
| `TASKS_RETENTION_YEARS` | `5` | Anos de guarda depois da conclusão ou da exclusão |

### Comandos

```bash
# Registra o catálogo de permissões `tasks` no Serviço de Usuários (uma vez por subida).
python -m tasks_api.register_permission_catalog

# No users-api, depois do catálogo, uma vez em cada ambiente: concede as três permissões
# (`tasks.tasks.create`, `tasks.tasks.read` e `tasks.tasks.update`) a todos os perfis.
# Repetir não muda nada; onde a SPEC-035 já rodou, só acrescenta a terceira.
python -m users_api.grant_permissions_to_all_roles

# Uma passagem da troca automática do responsável inativado ou transferido.
# Sai com 1 quando Usuários ou Estrutura não respondem; nada muda nesse caso.
python -m tasks_api.jobs.reconcile_assignees

# Uma passagem do pedido de envio: publica os avisos que não foram aceitos logo depois
# da alteração e apaga os aceitos ou com mais de 30 dias. Sai com 0 mesmo com falha.
python -m tasks_api.jobs.publish_notifications

# Uma passagem dos avisos de prazo: grava e publica a etapa devida de cada tarefa aberta.
python -m tasks_api.jobs.publish_deadline_notices

# Apaga as tarefas concluídas ou excluídas há mais de TASKS_RETENTION_YEARS anos,
# com o histórico. Usa TASKS_PURGE_DATABASE_URL. No ambiente local, roda à mão.
python -m tasks_api.jobs.purge_expired

# Uma vez, depois da migração 20261218_tar004a: preenche o texto buscável das tarefas
# gravadas antes dela. Até terminar, elas não aparecem na busca por texto. Repetir não
# muda nada.
python -m tasks_api.jobs.backfill_search_text
```

Cada rotina imprime uma linha JSON com o resumo da passagem.

## Testes

```bash
python -m ruff check services/tasks-api/src services/tasks-api/tests services/tasks-api/alembic
python -m pytest services/tasks-api
```

- `tests/unit`: domínio, casos de uso com repositórios em memória, clientes HTTP com `httpx.MockTransport` e rotinas.
- `tests/contract`: respostas conferidas contra o contrato de Gerenciamento de Tarefas.
- `tests/integration`: banco, permissões dos papéis e clientes contra os mocks. Rodam só com as variáveis abaixo; sem elas, ficam pulados.

| Variável | Para |
| --- | --- |
| `TASKS_TEST_POSTGRES_URL` | PostgreSQL vazio e descartável, com o usuário dono do banco e sem ser superusuário (ex.: `postgresql+psycopg://sura_tarefas:SENHA@127.0.0.1:5432/tasks_test`). O esquema `public` é recriado a cada sessão. |
| `TASKS_TEST_ADMIN_POSTGRES_URL` | Usuário que cria papéis no mesmo banco, para os testes que rodam como `sura_tarefas_app` e `sura_tarefas_expurgo` (`SET ROLE`). Sem ele, esses testes ficam pulados, a menos que o usuário de `TASKS_TEST_POSTGRES_URL` já possa assumir os dois papéis. |
| `TASKS_TEST_TOXIPROXY_URL` | API de controle do Toxiproxy (`http://127.0.0.1:8474`), com os mocks de Estrutura, Usuários e Arquivos nas portas 8666, 8667 e 8668, como no Compose (`up -d toxiproxy`). |

No CI, o job `python-tasks-api` de `.github/workflows/ci.yml` roda o lint e os testes com PostgreSQL 16, os papéis do serviço, os mocks e o Toxiproxy, sem nenhum teste pulado.
