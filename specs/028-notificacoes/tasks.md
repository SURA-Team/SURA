---

description: "Lista de tarefas da SPEC-028 — Notificações e silenciar conversa"
---

# Tarefas: Notificações e silenciar conversa

**Entrada**: documentos de desenho em `specs/028-notificacoes/` (plano de 2026-12-18; a numeração recomeçou, porque nenhuma tarefa do plano anterior foi feita)

**Tarefa no Suricato**: SPEC-028. Esta lista é o checklist interno dessa tarefa (ADR-039, item 5).

**Testes**: cada cenário de aceite desta spec tem ao menos uma tarefa de teste, entre parênteses. Os testes são escritos antes e falham antes da implementação. Os cenários 2.5 e 2.6 passaram à SPEC-040.

**Organização**: dois blocos. O **bloco A** não depende de outra spec. O **bloco B** só começa com a branch empilhada na da SPEC-040 (T028).

## Formato: `[ID] [P?] [História] Descrição`

Caminhos: `services/chat-api/src/chat_api/`, `services/chat-api/tests/{unit,contract,integration}/` e `apps/mobile/src/`.

---

# Bloco A: contadores e silêncio (começa já)

## Fase 1: Preparação

- [ ] T001 Trazer a `dev` (`git merge`) e conferir que `python -m pytest services/chat-api` e `npm --prefix apps/mobile test` passam
- [ ] T002 [P] Acrescentar `getChatUnreadSummary`, `muteConversation`, `unmuteConversation`, `unreadCount` e `mute` ao mock e ao cliente em `apps/mobile/src/services/chat/`, com os dados do CHAT 28.01 (ADR-021)

## Fase 2: Base

- [ ] T003 Migração `chat_s028_silencio` (`data-model.md` `conversation_mutes.participant_id`, `conversation_mutes.duration`, `conversation_mutes.muted_until`, `conversation_mutes.muted_at`) e o modelo em `infrastructure/database/models.py`, com teste das restrições em `tests/integration/test_mute_schema.py`
- [ ] T004 [P] Domínio do silêncio em `domain/mute.py` (prazo pelo relógio do servidor e vigência), com `tests/unit/test_mute.py`
- [ ] T005 Repositório do silêncio em `infrastructure/postgres_mute_repository.py`, ligado ao `UnitOfWork`
- [ ] T006 [P] Acrescentar as três operações a `tests/contract/test_contract_coverage.py`

## Fase 3: História de usuário 1 - Saber que chegou mensagem (P1) 🎯 MVP

**Teste independente**: três mensagens numa conversa fechada dão 3 nela e no total; abrir zera.

- [ ] T007 [P] [US1] Contrato de `unreadCount`, `mute`, `getChatUnreadSummary` e `notificationState.updated` em `tests/contract/test_unread_contract.py`
- [ ] T008 [P] [US1] Integração: contador e total; a própria mensagem não conta; leitura zera e avisa só os aparelhos de quem leu, inclusive em outra instância (cenários 1.1 e 1.2) em `tests/integration/test_unread_counters.py`
- [ ] T009 [P] [US1] Integração: silenciada conta na linha e não no total; solicitação pendente ou arquivada não soma (cenários 1.3 e 1.4) no mesmo arquivo
- [ ] T010 [P] [US1] Aplicativo: contador na linha, número na aba sem as silenciadas, soma local, `notificationState.updated`, reconexão e sem conexão (cenários 1.1 a 1.4; CHAT 28.01 e 28.09) em `features/chat/__tests__/unread-counters.test.js`
- [ ] T011 [US1] `unreadCount` e `mute` na lista e no detalhe (`conversation_queries.py`, repositório de mensagens e esquemas)
- [ ] T012 [US1] Total em `application/notification_state_service.py` e rota `GET /chat/unread-summary` em `api/routes/notifications.py`
- [ ] T013 [US1] `pg_notify` `notificationState` em `markConversationRead` e entrega em `application/notification_state_fanout.py`, ligada em `api/realtime_runtime.py`
- [ ] T014 [US1] Aplicativo: conferir os CHAT 28.01 e 28.09 no Figma e criar `features/chat/useUnreadCounters.js`, o contador na linha e o total na aba
- [ ] T015 [US1] Conferir as telas prontas contra os frames; resultado no PR

## Fase 4: História de usuário 3 - Silenciar uma conversa (P2)

**Teste independente**: silenciar por 8 horas, ver a conversa fora do total e voltar ao prazo ou por "Ativar avisos".

- [ ] T016 [P] [US3] Contrato de `muteConversation` e `unmuteConversation` (200, 204, 400, 401, 403, 404) em `tests/contract/test_mute_contract.py`
- [ ] T017 [P] [US3] Integração: os três períodos, substituição, vencimento e retirada; volta à conversa sem silêncio (cenários 3.1, 3.5 e 3.6) em `tests/integration/test_mute.py`
- [ ] T018 [P] [US3] Integração: silenciar avisa todos os aparelhos da pessoa (cenário 3.7) em `tests/integration/test_notification_state_fanout.py`
- [ ] T019 [P] [US3] Aplicativo: folha, sucesso, faixa e mudança vinda do evento (cenários 3.1, 3.6 e 3.7) em `features/chat/__tests__/conversation-mute.test.js`
- [ ] T020 [US3] Rotas `PUT` e `DELETE …/mute`, com os esquemas e os casos de uso, e o `pg_notify` na mesma transação
- [ ] T021 [US3] Aplicativo: conferir os CHAT 28.05 a 28.07 no Figma e criar `features/chat/useConversationMute.js`, a folha, o sucesso, a faixa e a entrada no menu da conversa
- [ ] T022 [US3] Conferir as telas prontas contra os frames; resultado no PR

## Fase 5: Fechamento do bloco A

- [ ] T023 [P] Atualizar `services/chat-api/README.md` e os documentos de `apps/mobile/docs/` tocados
- [ ] T024 Medir o p95 de `getChatUnreadSummary` e da lista (meta: 200 ms)
- [ ] T025 Rodar ruff, pytest, testes e lint do aplicativo, Redocly e AsyncAPI
- [ ] T026 Seguir os cenários 1 a 3 do [guia de validação](quickstart.md)
- [ ] T027 Passar as três operações, a lista e o evento para `IMPLEMENTADO` nos contratos

---

# Bloco B: avisos do Chat pela SPEC-040

**Só começa** quando o bloco A terminar e a SPEC-040 estiver com o planejamento concluído.

## Fase 6: Base

- [ ] T028 Empilhar na SPEC-040 (`git merge origin/feat/SPEC-040-notificacoes-do-sura`; um nível, ADR-039, item 3) ou trazer a `dev`, se ela já tiver entrado
- [ ] T029 Acrescentar os quatro tipos e a tela `conversation` ao contrato de Notificações, conforme [contracts/README.md](contracts/README.md), antes do código
- [ ] T030 Fazer o texto agrupado do catálogo receber os `params` do push (`GroupContext`), em `services/notifications-api/.../domain/catalog.py`, `push.py` e `application/dispatch_notifications.py`, com teste (D8)
- [ ] T031 [P] Os quatro tipos no catálogo do `notifications-api`, com teste dos textos de [R5](research.md) e sem nenhum texto de mensagem (cenários 2.1, 2.2, 3.3, 3.4 e 4.1; SC-002)
- [ ] T032 Migração `chat_s028_avisos` (`data-model.md` `notification_outbox.id`, `notification_outbox.event_key`, `notification_outbox.event`, `notification_outbox.attempts`, `notification_outbox.next_attempt_at`, `notification_outbox.last_error`, `notification_outbox.created_at`) e repositório, com teste de integração

## Fase 7: Histórias 2, 3 e 4 - quem recebe e publicação

- [ ] T033 [P] [US2] Unitário da decisão: cada linha da tabela de [R5](research.md), com menção, @todos e solicitação por dados de teste (cenários 2.1, 2.2, 3.2 a 3.4, 4.1 e 4.2) em `tests/unit/test_notification_rules.py`
- [ ] T034 [P] [US2] Integração: a mensagem grava o evento na transação e publica depois do commit; falha não desfaz a mensagem e a rotina repete; mais de 500 destinatários dividem; o autor não recebe; silenciada não publica até vencer; o evento gravado não tem o texto nem nome de anexo (cenários 2.1, 3.2 e 3.5; SC-002 e SC-003) em `tests/integration/test_notification_publisher.py`
- [ ] T035 [P] [US4] Integração: três mensagens numa solicitação nova publicam um aviso só, e a arquivada nenhum (cenários 4.1 e 4.2) em `tests/integration/test_request_notification.py`
- [ ] T036 [US2] Domínio em `domain/notification_rules.py`
- [ ] T037 [US2] `application/notification_publisher.py`, ligado a `message_service.py`, com o `request_effect` da SPEC-023
- [ ] T038 [US2] `jobs/publish_notifications.py`, `CHAT_NOTIFICATIONS_API_URL` em `settings.py`, `.env.example` e Compose

## Fase 8: Aplicativo com os avisos

- [ ] T039 [P] [US2] Toque abre a conversa, depois do login quando preciso (cenário 2.3) em `services/notifications/__tests__/`
- [ ] T040 [P] [US2] Conversa aberta esconde o push e marca o aviso como lido (cenários 2.4 e 2.9)
- [ ] T041 [P] [US2] Aviso no topo em outra tela, sem o texto, e o toque; nada quando o servidor não manda push (cenários 2.7 e 2.8) em `features/chat/__tests__/in-app-notice.test.js`
- [ ] T042 [US2] Tela `conversation` em `services/notifications/notification-targets.js` e `useOpenNotificationItem` na tela da conversa
- [ ] T043 [US2] Conferir o CHAT 28.02 no Figma e criar o aviso no topo, ligado a `notification-handler.js`
- [ ] T044 [US2] Conferir o 28.02, o 28.03 e o 28.04 contra a tela e os textos prontos; resultado no PR

## Fase 9: Acabamento

- [ ] T045 Rodar as verificações do bloco A e as do `notifications-api`
- [ ] T046 Cenários 4 e 5 do [guia de validação](quickstart.md); medir o tempo do commit à chamada do emissor simulado (SC-001, p95 abaixo de 10 segundos); push em aparelho real quando houver as contas (`PENDENTE`)
- [ ] T047 Atualizar os README de `chat-api` e do aplicativo

---

## Dependências e ordem de execução

- Fase 1 → Fase 2 → Fases 3 e 4 (em paralelo) → Fase 5.
- Fase 6 depende do bloco A e da SPEC-040. Fases 7 e 8 dependem da Fase 6 e andam em paralelo.
- O merge do bloco B espera a SPEC-040 e o PR #216.

## Cobertura dos cenários de aceite

| Cenário | Tarefas |
| --- | --- |
| 1.1, 1.2 | T008, T010 |
| 1.3, 1.4 | T009, T010 |
| 2.1 | T031, T033, T034 |
| 2.2 | T031, T033 |
| 2.3 | T039 |
| 2.4, 2.9 | T040 |
| 2.5, 2.6 | SPEC-040 |
| 2.7, 2.8 | T041 |
| 3.1 | T017, T019 |
| 3.2 | T033, T034 |
| 3.3, 3.4 | T031, T033 (dados de teste; ponta a ponta na SPEC-030) |
| 3.5 | T017, T034 |
| 3.6 | T017, T019 |
| 3.7 | T018, T019 |
| 4.1, 4.2 | T033, T035 |
| SC-001 | T046 |
| SC-002, SC-003 | T031, T034 |
| Borda: agrupamento sem som a cada mensagem | T031 |
| Borda: mensagem própria e canal geral | T034 |
| Borda: mensagem apagada antes do push | Sem tarefa: a exclusão é da SPEC-031, e o push enviado não é recolhido |
