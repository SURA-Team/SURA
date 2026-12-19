---
description: "Lista de tarefas da SPEC-037 — Prazos e avisos de tarefa"
---

# Tarefas: Prazos e avisos de tarefa

**Entrada**: documentos de desenho em `specs/037-prazos-e-avisos/`

**Tarefa no Suricato**: SPEC-037. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/README.md](contracts/README.md) e o contrato de Notificações, já alterado nesta branch. O `/speckit-implement` só começa depois do merge do PR #216.

**Testes**: cada cenário de aceite tem ao menos uma tarefa de teste, citada pelo número do cenário (`1.1` é o cenário 1 da história 1).

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependência)
- **[História]**: US1 a US3, como no `spec.md`
- Campos: `data-model.md` seguido de `Tabela.coluna` aponta a definição canônica.
- `TA` = `services/tasks-api`; `NA` = `services/notifications-api`; `APP` = `apps/mobile/src`.

---

## Fase 1: Preparação

- [x] T001 Conferir `alembic heads` do `tasks-api` e confirmar `20261208_tar002a` como `down_revision` da migração nova; se a SPEC-039 entrar antes, refazer em `services/tasks-api/alembic/versions/20261218_tar003a_deadline_notices.py`
- [x] T002 [P] Regenerar o mock do contrato de Notificações em `infra/compose/mocks/` (ADR-021)
- [x] T039 Criar o job `python-tasks-api` em `.github/workflows/ci.yml` (filtro de mudanças, PostgreSQL 16, `TASKS_TEST_POSTGRES_URL`, `ruff` e `pytest`), no padrão do `python-chat-api`: o CI ainda não roda o `tasks-api`, e a constituição (VI) exige testes e CI verdes. Se a SPEC-037, a 038 ou a 039 já o tiver criado, só conferir. Commit à parte, porque o gancho do Spec Kit não leva `.github/`

---

## Fase 2: Base (bloqueia todas as histórias)

**⚠️ CRÍTICO**: nenhuma história começa antes desta fase.

- [x] T003 Criar a migração com `data-model.md` `tasks.notice_anchor_at` (preenchida com o instante da migração nas tarefas existentes), `tasks.deadline_notice_stage`, a restrição `ck_tasks_deadline_notice_stage`, o índice `ix_tasks_deadline_notice` e a tabela `notification_outbox` (`data-model.md` `notification_outbox.event_key`, `notification_outbox.event_type`, `notification_outbox.event`, `notification_outbox.attempts`, `notification_outbox.next_attempt_at`, `notification_outbox.last_error`, `notification_outbox.created_at`) em `services/tasks-api/alembic/versions/20261218_tar003a_deadline_notices.py`
- [x] T004 Teste de migração (subida, descida, restrição e preenchimento das tarefas antigas) em `services/tasks-api/tests/unit/test_alembic_migrations.py`
- [x] T005 Modelos das colunas novas e `NotificationOutboxModel` em `services/tasks-api/src/tasks_api/infrastructure/database/models.py`
- [x] T006 [P] Porta do outbox em `services/tasks-api/src/tasks_api/application/ports/notification_outbox.py` e o repositório no `postgres_unit_of_work.py`, com o dublê em `services/tasks-api/tests/support/memory_uow.py`
- [x] T007 [P] Cliente `send` do `sura_common.notifications`, com token de serviço, em `services/tasks-api/src/tasks_api/infrastructure/clients/notifications_api_publisher.py`, e as variáveis em `services/tasks-api/src/tasks_api/settings.py` e no `.env.example`
- [x] T008 Publicação, repetição, reserva de 60 s e expurgo de 30 dias em `services/tasks-api/src/tasks_api/application/notification_outbox.py`, como no `files-api`, e a rotina em `services/tasks-api/src/tasks_api/jobs/publish_notifications.py`
- [x] T009 Testes do outbox (publica e apaga; `duplicate` apaga; serviço fora guarda e repete; mais de 30 dias apaga sem publicar) em `services/tasks-api/tests/integration/test_notification_outbox.py`
- [x] T010 [P] Oito entradas `tasks.*`, sem `params`, com os textos provisórios de D11 e o destino `taskDetail`, em `services/notifications-api/src/notifications_api/domain/catalog.py`, e o valor novo de `NotificationScreen` em `services/notifications-api/src/notifications_api/api/schemas.py`
- [x] T011 [P] Teste do catálogo e do contrato (tipos aceitos, `params` recusado, push sem título nem descrição; SC-003 e FR-009) em `services/notifications-api/tests/contract/test_catalog_contract.py`
- [x] T012 [P] Logs JSON das publicações com contagens e correlação, sem título, descrição nem nome (D17), em `services/tasks-api/src/tasks_api/infrastructure/json_logging.py`, com teste em `services/tasks-api/tests/unit/test_logging.py`

**Ponto de verificação**: o outbox publica um evento de teste e o catálogo o aceita.

---

## Fase 3: História 2 — Avisos do que muda na tarefa (P1) 🎯 MVP

**Objetivo**: atribuir, concluir, devolver, trocar e mudar prazo avisam a pessoa certa.

**Teste independente**: fazer as cinco ações e conferir o destinatário e o tipo de cada aviso.

### Testes

- [x] T013 [P] [US2] Teste unitário de tipo, destinatário e ator de cada mudança, inclusive autor igual ao destinatário (2.6) e reabertura ou edição de título e descrição sem aviso (2.7), em `services/tasks-api/tests/unit/test_task_notices.py`
- [x] T014 [US2] Testes de integração de 2.1 (criação, troca e reconciliação sem `actorId`), 2.2, 2.3 (sem o motivo no evento), 2.4 (antigo avisado e `getTask` 404), 2.5 e de SC-002 (publica logo após o commit) em `services/tasks-api/tests/integration/test_change_notices.py`
- [x] T015 [P] [US2] Teste de contrato do evento publicado contra `docs/04-contratos/openapi/notificacoes.openapi.yaml` em `services/tasks-api/tests/contract/test_notification_events_contract.py`

### Implementação

- [x] T016 [US2] Regras puras de tipo, destinatário, ator e `eventKey` (`{tarefa}:{tipo}:{versão}`, D8 e D9) em `services/tasks-api/src/tasks_api/domain/task_notices.py`
- [x] T017 [US2] Montagem dos eventos e gravação no outbox na transação do fato, publicando após o commit, em `services/tasks-api/src/tasks_api/application/notice_publisher.py`
- [x] T018 [US2] Enfileirar os avisos em `create_task.py`, `update_task.py`, `change_task_status.py` e `return_task.py` de `services/tasks-api/src/tasks_api/application/`
- [x] T019 [US2] Enfileirar `tasks.taskAssigned` na transferência de `services/tasks-api/src/tasks_api/application/reconcile_assignees.py` (cenário 2.1, SPEC-035)

**Ponto de verificação**: a história 2 funciona sozinha, sem a rotina de prazo.

---

## Fase 4: História 1 — Avisos de prazo (P1)

**Objetivo**: véspera, dia e atraso, uma vez cada, sobre o prazo vigente.

**Teste independente**: tarefa com prazo amanhã sem hora e outra às 15h, com o relógio injetado.

### Testes

- [x] T020 [P] [US1] Testes unitários do domínio: 1.2, 1.3, 1.7, horário já passado na criação, prazo no passado, devolvida e tolerância de 2 horas, em `services/tasks-api/tests/unit/test_deadline_notices.py`
- [x] T021 [US1] Testes de integração de 1.1, 1.4 (segunda passagem não repete), 1.5 (lembrete), 1.6, 1.7, 1.8, 1.9, SC-001 e o caso de borda do responsável transferido (os avisos passam a quem criou), com relógio injetado, em `services/tasks-api/tests/integration/test_publish_deadline_notices.py`

### Implementação

- [x] T022 [US1] Função pura das etapas (entrada `due_date`, `due_time`, âncora, etapa, instante e fuso `TASKS_TIME_ZONE`; horários e tolerância de D6 e D7) em `services/tasks-api/src/tasks_api/domain/deadline_notices.py`
- [x] T023 [US1] Armar e rearmar `data-model.md` `tasks.notice_anchor_at` e `tasks.deadline_notice_stage` (tabela "Quando a âncora e a etapa mudam") em `create_task.py`, `update_task.py`, `change_task_status.py`, `return_task.py` e `reconcile_assignees.py`, sem somar `version`, com os testes em `services/tasks-api/tests/unit/test_notice_anchor.py`
- [x] T024 [US1] Consulta das candidatas com reserva de linha em `services/tasks-api/src/tasks_api/infrastructure/postgres_task_repository.py`
- [x] T025 [US1] Passagem da rotina (envia a etapa devida, grava a etapa, `occurredAt` previsto, `groupKey` `{tipo}:{horário}`, D4, D8 e D10) em `services/tasks-api/src/tasks_api/application/publish_deadline_notices.py`
- [x] T026 [US1] Rotina de 60 s em `services/tasks-api/src/tasks_api/jobs/publish_deadline_notices.py`, e as duas rotinas novas em `infra/` e no `services/tasks-api/README.md`

**Ponto de verificação**: os três avisos saem nos horários; nada sai para concluída, devolvida ou sem prazo (SC-004).

---

## Fase 5: História 3 — Onde os avisos aparecem (P2)

**Objetivo**: toque abre o detalhe; contador e marca de novo na entrada e no item.

**Teste independente**: com o app fechado, receber uma atribuição e tocar no push.

### Testes

- [x] T027 [P] [US3] Testes do push dos oito tipos sem título nem descrição (3.1), sem silêncio de conversa (3.5) em `services/notifications-api/tests/unit/test_task_push.py`, e um push só para avisos de prazo do mesmo tipo e horário (TAR 37.03, D10), e sem push a inativado ou sessão encerrada (3.6) em `services/notifications-api/tests/integration/test_dispatch_recipients.py`
- [x] T028 [P] [US3] Testes do destino `taskDetail`: abre o detalhe, "indisponível" em 403 ou 404, últimos dados sem internet (3.2) e o push agrupado abrindo a central com o `groupId` em `apps/mobile/src/services/notifications/__tests__/task-targets.test.js`
- [x] T029 [P] [US3] Testes do contador na entrada e da marca de novo (3.3) e do lido ao abrir o detalhe (3.4) em `apps/mobile/src/features/tasks/__tests__/task-news.test.js`

### Implementação

- [x] T030 [US3] Tipos `tasks.*` e `TASK_DETAIL` em `apps/mobile/src/services/notifications/notification-types.js`, com o mock em `notifications-service.mock.js`
- [x] T031 [US3] Destino `taskDetail` com `getTask` em `apps/mobile/src/services/notifications/notification-targets.js` e a rota em `notification-routes.js`, reaproveitando o indisponível de Notificações (pendência UX/UI)
- [x] T032 [US3] Contador `unreadItemCount` e itens novos do módulo `tasks` (D13) em `apps/mobile/src/features/tasks/useTasksNews.js`
- [x] T033 [US3] Marca de novo em `apps/mobile/src/features/tasks/components/TaskListItem/` e o contador na entrada de Minhas tarefas (`apps/mobile/src/app/tasks/index.jsx` e a entrada do menu que já existir)
- [x] T034 [US3] `useOpenNotificationItem("tasks", [id])` em `apps/mobile/src/app/tasks/[id]/index.jsx`
- [x] T035 [US3] **Conferência com o Figma**: TAR 37.01 a 37.10 pelo MCP, tela por tela, com o resultado no PR; conferir os textos do catálogo com o TAR 37.10 e registrar o que o frame não cobrir como pedido à UX/UI

**Ponto de verificação**: as três histórias funcionam.

---

## Fase 6: Acabamento

- [x] T036 [P] Atualizar `services/tasks-api/README.md`, `services/notifications-api/README.md` e `apps/mobile/docs/architecture.md`
- [x] T037 Rodar `ruff` e `pytest` de `tasks-api` e `notifications-api`, as verificações do app e o lint do contrato
- [x] T038 Validar o `quickstart.md`, com push real quando houver credencial (ADR do push, DEC-006 q2), e registrar o resultado no PR

### Correções da revisão de código (2026-12-19)

- [x] T040 Conferir o aviso de prazo com o estado vigente da tarefa antes de cada tentativa de envio (FR-002, FR-003 e SC-004; ajuste de D3) em `services/tasks-api/src/tasks_api/application/stale_deadline_notices.py`, com os testes em `services/tasks-api/tests/integration/test_publish_deadline_notices.py`
- [x] T041 Publicar o aviso depois da resposta em `services/tasks-api/src/tasks_api/api/deferred_notifications.py` e juntar os avisos da reconciliação num envio só, com os testes em `services/tasks-api/tests/integration/test_change_notices.py`
- [x] T042 Detalhe: ler a tarefa de novo no push dela e na volta do app, manter a faixa e tentar sozinho até uma leitura dar certo, e só marcar os avisos como lidos com a tarefa na tela, em `apps/mobile/src/app/tasks/[id]/index.jsx`, com os testes em `task-detail-and-edit.test.js` e `task-news.test.js`
- [x] T043 Marcar como lidos os avisos da tarefa indisponível, ler as marcas de novo quando o "lido" termina e descartar os últimos dados no logout, em `apps/mobile/src/app/tasks/unavailable.jsx`, `useTasksNews.js` e `AuthProvider.jsx`, com os testes em `task-news.test.js`, `task-targets.test.js` e `home-navigation.test.js`

### Correções da segunda revisão (2026-12-19)

- [x] T044 `tasks-api`: descartar o aviso de prazo à espera quando a rotina já gravou uma etapa mais avançada (D7), calcular o "1 hora antes" em UTC, não pular na reconciliação a tarefa cuja etapa a rotina avançou e testar que a alteração lida antes da rotina não volta a etapa, em `domain/deadline_notices.py` e `application/reconcile_assignees.py`, com os testes em `test_deadline_notices.py`, `test_reconcile_assignees_job.py`, `test_publish_deadline_notices.py` e `test_notification_events_contract.py` (os oito tipos)
- [x] T045 App: no detalhe, a releitura do push e da volta do app não troca a tarefa pelo erro quando o servidor falha, o tempo esgotado da leitura vale como falta de conexão (TAR 37.06), a tarefa devolvida ou excluída sai dos últimos dados e a resposta que chega depois de a tela sair é descartada; em Minhas tarefas, o resumo segue o limite de 30 s (D13 da SPEC-040), em `useTask.js`, `app/tasks/[id]/index.jsx` e `useTasksNews.js`, com os testes em `task-news.test.js`, `task-detail-and-edit.test.js` e `return-task.test.js`
- [x] T046 Contrato de Notificações e documentos da spec: o título do push com autor e a frase do aviso de prazo armado de novo em `notificacoes.openapi.yaml`, e os textos do TAR 37.10 em D11 (`research.md`) e no `data-model.md`

---

## Dependências e ordem

- Fase 1 → Fase 2 → US2 → US1 → US3 → Acabamento (ordem do `plan.md`).
- T016 antes de T017, que precede T018 e T019. T022 antes de T025. T023 altera os mesmos arquivos de T018 e T019: fazer depois delas.
- US3 só depende do catálogo (T010) para testar com mock; o caminho completo precisa da US2.

## Paralelismo

- Fase 2: T006, T007, T010, T011 e T012.
- US2: T013 e T015. US3: T027, T028 e T029.

## Estratégia

MVP: Fases 1 a 3 (avisos do que muda). Depois US1 e US3, cada uma testável sozinha.
