---

description: "Lista de tarefas da SPEC-028 — Notificações e silenciar conversa"
---

# Tarefas: Notificações e silenciar conversa

**Entrada**: documentos de desenho em `specs/028-notificacoes/`

**Tarefa no Suricato**: SPEC-028. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/README.md](contracts/README.md), o [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml), o [Contrato WebSocket do Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml) e o ADR-060 — Push do aplicativo por FCM e APNs (PR #206).

**Testes**: cada cenário de aceite do spec.md tem ao menos uma tarefa de teste automatizado, indicada entre parênteses (por exemplo, "cenário 2.3"); os casos de borda também. Quando o cenário depende do celular de verdade, a tarefa descreve também a verificação manual, e o resultado vai na descrição do PR. O SC-001 tem medição manual (T095).

**Organização**: as tarefas são agrupadas por história de usuário. A operação interna de envio (ADR-060, item 3), que não é história do spec.md mas é entregue por esta spec para a SPEC-037, tem fase própria (Fase 7).

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (US1 a US4)

## Marcas de espera

- **espera o merge do #206**: a tarefa implementa o ADR-060 (registro do aparelho, emissores, envio, operação interna) e só começa depois do merge do PR #206.
- **espera o merge do #160**: a tarefa liga o dado real da SPEC-023 (`request_status`, `request_effect`); até lá, a regra é testada com dados de teste.
- **espera a DEC-087**: a tarefa só existe se a PO responder "sim" na DEC-087.
- **FCM/APNs `PENDENTE`**: a verificação no celular de verdade precisa das contas do fornecedor; o teste automatizado usa o emissor simulado.

## Convenções de caminho

- **Chat**: código em `services/chat-api/src/chat_api/`; testes em `services/chat-api/tests/{unit,contract,integration}/`. A estrutura é a da SPEC-022 e da SPEC-024.
- **Aplicativo**: `apps/mobile/src/` (e `apps/mobile/app.json`).
- Rode tudo a partir da raiz do repositório.

---

## Fase 1: Preparação (infraestrutura compartilhada)

**Objetivo**: a branch tem a ponta da SPEC-024 e da `dev`, o ambiente local conhece o emissor simulado, e o aplicativo tem o mock das rotas novas.

- [ ] T001 Trazer de novo a ponta da `feat/SPEC-024-mensagens-em-tempo-real` e da `dev` (`git merge`), se tiverem mudado, e conferir que `python -m pytest services/chat-api` passa antes de começar
- [ ] T002 [P] Acrescentar ao `.env.example` as variáveis `CHAT_PUSH_PROVIDER`, `CHAT_PUSH_CONCURRENCY`, `CHAT_PUSH_TIMEOUT_SECONDS`, `CHAT_PUSH_FCM_PROJECT_ID`, `CHAT_PUSH_FCM_CREDENTIALS`, `CHAT_PUSH_APNS_KEY`, `CHAT_PUSH_APNS_KEY_ID`, `CHAT_PUSH_APNS_TEAM_ID`, `CHAT_PUSH_APNS_TOPIC` e `CHAT_PUSH_APNS_ENVIRONMENT`, sem valores de credencial ([pesquisa, R5](research.md#r5-emissores-fcm-e-apns))
- [ ] T003 [P] Definir `CHAT_PUSH_PROVIDER=fake` no serviço `chat-api` de `infra/compose/docker-compose.yml`
- [ ] T004 [P] Responder 404 em `^/api/v1/chat/push-notifications(/|$)` no gateway local, antes da regra geral do Chat, em `infra/compose/gateway/nginx.conf`, como já é feito para `/chat/members` (ADR-031)
- [ ] T005 [P] Acrescentar ao mock de cliente as operações `getChatUnreadSummary`, `muteConversation`, `unmuteConversation`, `registerPushDevice` e `removePushDevice` e os campos `unreadCount` e `mute` das conversas, com dados que reproduzem o CHAT 28.01, em `apps/mobile/src/services/chat/chat-service.mock.js` (ADR-021)
- [ ] T006 [P] Acrescentar as mesmas operações ao cliente real em `apps/mobile/src/services/chat/chat-service.api.js` e as assinaturas em `apps/mobile/src/services/chat/chat-service.js` e `apps/mobile/src/services/chat/chat-types.js`

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: tabelas, modelos, configuração, domínio do silêncio e repositórios que todas as histórias usam.

**⚠️ CRÍTICO**: nenhuma história de usuário começa antes de esta fase terminar.

- [ ] T007 Criar a migração `services/chat-api/alembic/versions/20261210_chat_s028_notificacoes.py`, com `revision = "chat_s028_notificacoes"` e `down_revision = "20261202_chat002"` (T3 do mapa), criando as tabelas `push_devices` (`data-model.md` `push_devices.id`, `push_devices.device_key`, `push_devices.user_id`, `push_devices.platform`, `push_devices.push_token`, `push_devices.push_token_hash`, `push_devices.registered_at`, `push_devices.renewed_at`, `push_devices.expires_at`, com o índice em `(user_id, expires_at)`), `conversation_mutes` (`conversation_mutes.participant_id` com `ON DELETE CASCADE`, `conversation_mutes.duration`, `conversation_mutes.muted_until`, `conversation_mutes.muted_at`, com os dois `CHECK`) e `push_notification_requests` (`push_notification_requests.caller`, `push_notification_requests.notification_id`, `push_notification_requests.recipient_user_id`, `push_notification_requests.outcome`, `push_notification_requests.devices_count`, `push_notification_requests.created_at`), e a descida que apaga as três
- [ ] T008 Acrescentar `PushDeviceModel`, `ConversationMuteModel` e `PushNotificationRequestModel` em `services/chat-api/src/chat_api/infrastructure/database/models.py`, sem alterar os modelos existentes
- [ ] T009 [P] Acrescentar a configuração `CHAT_PUSH_*` a `services/chat-api/src/chat_api/settings.py` (emissor `fake` obrigatório em `local` e `test`; concorrência padrão 20; timeout padrão 5 s; credenciais com `repr=False`), com teste em `services/chat-api/tests/unit/test_push_settings.py`
- [ ] T010 [P] Criar o domínio do silêncio em `services/chat-api/src/chat_api/domain/mute.py`: `MuteDuration` (`data-model.md` `conversation_mutes.duration`), o cálculo de `muted_until` pelo relógio do servidor (`conversation_mutes.muted_until`) e a vigência num instante, com testes em `services/chat-api/tests/unit/test_mute.py`
- [ ] T011 [P] Criar as portas `MuteRepository`, `PushDeviceRepository`, `PushRequestRepository` e `PushSender` em `services/chat-api/src/chat_api/application/ports/notifications.py` e exportá-las em `services/chat-api/src/chat_api/application/ports/__init__.py`
- [ ] T012 Implementar o `MuteRepository` em `services/chat-api/src/chat_api/infrastructure/postgres_mute_repository.py` (gravar por `participant_id` do período vigente com `ON CONFLICT DO UPDATE`, apagar, ler o silêncio vigente de uma ou de várias conversas) e ligá-lo ao `UnitOfWork` em `services/chat-api/src/chat_api/infrastructure/postgres_unit_of_work.py`
- [ ] T013 [P] Teste de integração da migração e das restrições (`CHECK` de `duration` e `muted_until`, `ON DELETE CASCADE`, unicidade de `device_key` e `push_token_hash`, token de 4.096 caracteres aceito, PK de `push_notification_requests`) em `services/chat-api/tests/integration/test_notifications_schema.py`
- [ ] T014 [P] Acrescentar as seis operações novas ao teste de cobertura do contrato em `services/chat-api/tests/contract/test_contract_coverage.py`

**Ponto de verificação**: base pronta; as histórias já podem começar.

---

## Fase 3: História de usuário 1 - Saber que chegou mensagem com o aplicativo aberto (Prioridade: P1) 🎯 MVP

**Objetivo**: contador de não lidas por conversa e total do Chat, iguais em todos os aparelhos da pessoa (FR-001, FR-008).

**Teste independente**: receber três mensagens numa conversa fechada e conferir o contador 3 nela e no total; abrir a conversa e conferir que zera.

### Testes da história de usuário 1 (ao menos um por cenário de aceite) ⚠️

> **OBSERVAÇÃO: escreva estes testes PRIMEIRO e confirme que eles FALHAM antes da implementação**

- [ ] T015 [P] [US1] Teste de contrato de `unreadCount` e `mute` em `listConversations` e `getConversation` e de `getChatUnreadSummary` (200, 401, 403) contra o contrato oficial em `services/chat-api/tests/contract/test_unread_contract.py`
- [ ] T016 [P] [US1] Teste de contrato do evento `notificationState.updated` contra o Contrato WebSocket do Chat, validado com JSON Schema, em `services/chat-api/tests/contract/test_notification_state_event_contract.py`
- [ ] T017 [P] [US1] Teste de integração: três mensagens de B numa conversa fechada dão `unreadCount: 3` nela e `unreadTotal: 3` para A; a própria mensagem de A não conta (cenário 1.1) em `services/chat-api/tests/integration/test_unread_counters.py`
- [ ] T018 [P] [US1] Teste de integração: `markConversationRead` com o último `seq` zera o contador, diminui o total e manda `notificationState.updated` só às conexões de quem leu, inclusive em outra instância (cenário 1.2; FR-008) em `services/chat-api/tests/integration/test_notification_state_fanout.py`
- [ ] T019 [P] [US1] Teste de integração: na conversa silenciada, o contador sobe e o total não muda (cenário 1.3) em `services/chat-api/tests/integration/test_unread_counters.py`
- [ ] T020 [P] [US1] Teste de integração do total com Solicitações por dados de teste: a participação com `request_status` diferente de `accepted` não soma no total, e o contador dela continua (cenário 1.4) em `services/chat-api/tests/unit/test_unread_total.py`, com o filtro de Solicitações do total injetado por dados de teste (T027) até o merge do #160; a versão com a coluna real é a T081
- [ ] T021 [P] [US1] Teste do aplicativo: contador na linha, número na aba "Conversas" sem as silenciadas e contador cinza nas silenciadas (cenários 1.1 e 1.3; CHAT 28.01) em `apps/mobile/src/features/chat/__tests__/unread-counters.test.js`
- [ ] T022 [P] [US1] Teste do aplicativo: `message.created` de outro autor fora da conversa aberta soma 1 no contador e no total (sem somar no total da silenciada); abrir a conversa zera o contador dela e tira o valor do total assim que `markConversationRead` responde; `notificationState.updated` substitui os valores, e a volta ao primeiro plano busca os valores do servidor (cenários 1.1 e 1.2; R9) em `apps/mobile/src/features/chat/__tests__/useUnreadCounters.test.js`
- [ ] T023 [P] [US1] Teste do aplicativo: sem conexão, a lista mostra o último valor conhecido e atualiza ao reconectar (CHAT 28.09) em `apps/mobile/src/features/chat/__tests__/unread-counters.test.js`
- [ ] T024 [P] [US1] Teste unitário do contador: `last_seq − last_read_seq`, zero para quem não participa mais (SPEC-026) e nunca negativo, em `services/chat-api/tests/unit/test_unread_count.py`

### Implementação da história de usuário 1

- [ ] T025 [US1] Acrescentar `unread_count` à consulta de fatos das conversas (`facts_for`) e a `ConversationMessageFacts` em `services/chat-api/src/chat_api/infrastructure/postgres_message_repository.py` e `services/chat-api/src/chat_api/application/ports/repositories.py`
- [ ] T026 [US1] Montar `unreadCount` e `mute` (silêncio vigente, `data-model.md` `conversation_mutes.muted_until`) na lista e no detalhe em `services/chat-api/src/chat_api/application/conversation_queries.py` e serializá-los em `services/chat-api/src/chat_api/api/schemas/conversations.py`
- [ ] T027 [US1] Criar `services/chat-api/src/chat_api/application/notification_state_service.py` com o total (`unreadTotal` sem as silenciadas; o filtro de Solicitações entra como dependência injetável, que deixa todas as conversas contarem até a T083) e o estado de uma conversa para o evento
- [ ] T028 [US1] Criar a rota `GET /chat/unread-summary` (`getChatUnreadSummary`) em `services/chat-api/src/chat_api/api/routes/notifications.py`, com os esquemas em `services/chat-api/src/chat_api/api/schemas/notifications.py`, e registrá-la em `services/chat-api/src/chat_api/main.py`
- [ ] T029 [US1] Em `markConversationRead`, mandar `pg_notify('chat_realtime', {type: 'notificationState', userId, conversationId, correlationId})` na mesma transação quando a marca avança, em `services/chat-api/src/chat_api/application/message_service.py` e `services/chat-api/src/chat_api/infrastructure/realtime/postgres_notifier.py`
- [ ] T030 [US1] Criar `services/chat-api/src/chat_api/application/notification_state_fanout.py`, que trata o aviso `notificationState` em cada instância e entrega `notificationState.updated` só às conexões do `userId` pelo `ConnectionRegistry`, e ligá-lo à escuta em `services/chat-api/src/chat_api/api/realtime_runtime.py`
- [ ] T031 [P] [US1] Criar `apps/mobile/src/features/chat/useUnreadCounters.js`: contador e total a partir de `listConversations` e `getChatUnreadSummary`, soma local no `message.created`, troca pelo `notificationState.updated` e nova busca ao reconectar e ao voltar ao primeiro plano, sem guardar nada no aparelho (DEC-017 q4)
- [ ] T032 [US1] Mostrar o contador na linha da conversa (cinza e com o ícone de silenciada quando há `mute`) e o total na aba "Conversas" nos componentes da lista em `apps/mobile/src/features/chat/components/` e em `apps/mobile/src/app/chat/index.jsx` (CHAT 28.01 e 28.09)
- [ ] T033 [US1] Conferência com o Figma: abrir pelo MCP do Figma o CHAT 28.01 e o CHAT 28.09 antes do código da lista e conferir a tela pronta contra eles; o resultado, tela por tela, vai na descrição do PR

**Ponto de verificação**: a história 1 funciona sozinha, sem push.

---

## Fase 4: História de usuário 2 - Push com o aplicativo fechado (Prioridade: P1)

**Objetivo**: push no celular quando chega mensagem, sem o texto, com o registro do aparelho do ADR-060 (FR-002, FR-003, FR-005a, FR-007).

**Teste independente**: fechar o aplicativo, receber uma mensagem e conferir o push com o nome do remetente e sem o texto; tocar e conferir que a conversa abre.

**Toda a fase espera o merge do #206** (ADR-060).

### Testes da história de usuário 2 (ao menos um por cenário de aceite) ⚠️

- [ ] T034 [P] [US2] Teste unitário de `decide_message_push`: mensagem comum em 1 pra 1 dá título com o remetente e texto "Nova mensagem" (cenário 2.1); em grupo e canal, "Remetente em Nome da conversa" (cenário 2.2; FR-005a); com `n > 1`, título da conversa (ou do remetente no 1 pra 1) e "`n` novas mensagens", sem som, com a mesma `collapse_key` (caso de borda de agrupamento); o autor não recebe (caso de borda) — em `services/chat-api/tests/unit/test_message_push.py`
- [ ] T035 [P] [US2] Teste de contrato do conteúdo mínimo (SC-002, FR-003): para mensagens com texto, com texto que contém o nome da conversa e com dados de anexo e prévia simulados, os pedidos montados para o FCM e o APNs validam contra `services/chat-api/tests/support/push_payload.schema.json` e não contêm o texto, o nome de anexo nem a prévia, em `services/chat-api/tests/contract/test_push_payload_contract.py`
- [ ] T036 [P] [US2] Teste de contrato de `registerPushDevice` (204, 400, 401, 403, 409) e `removePushDevice` (204 para registro inexistente ou de outra pessoa, 400, 401) em `services/chat-api/tests/contract/test_push_device_contract.py`
- [ ] T037 [P] [US2] Teste de integração do registro: o mesmo `deviceIdentifier` de outra pessoa substitui o registro; o mesmo `pushToken` de outro aparelho apaga o antigo; a renovação adia `expires_at` em 7 dias; o `deviceIdentifier` bruto não é gravado; a remoção não apaga o registro de outra pessoa (`data-model.md` `push_devices.device_key`, `push_devices.push_token_hash`, `push_devices.expires_at`) em `services/chat-api/tests/integration/test_push_devices.py`
- [ ] T038 [P] [US2] Teste de integração: com o emissor simulado, a mensagem numa conversa não silenciada gera um push para cada aparelho válido de cada participante vigente, menos o autor, inclusive no canal geral, só depois do commit, e a resposta de `sendMessage` não espera o envio (cenário 2.1; R1) em `services/chat-api/tests/integration/test_message_push_dispatch.py`
- [ ] T039 [P] [US2] Teste de integração: colaborador inativado por `syncChatMember` tem os registros apagados e não recebe push; registro vencido é ignorado; registro apagado por `removePushDevice` não recebe (cenário 2.6; FR-007) em `services/chat-api/tests/integration/test_message_push_dispatch.py`
- [ ] T040 [P] [US2] Teste unitário dos emissores com `httpx.MockTransport`: pedido do FCM HTTP v1 e do APNs (cabeçalhos `apns-collapse-id`, `apns-push-type`, `thread-id`, canal Android `chat` ou `chat-silent`), classificação das respostas (aceito, token recusado, falha temporária), JWT assinados com chave de teste e o emissor desligado sem credenciais, em `services/chat-api/tests/unit/test_push_senders.py`
- [ ] T041 [P] [US2] Teste de integração: token recusado pelo emissor (simulado como `UNREGISTERED` e `410`) apaga o registro; falha temporária não repete e não desfaz a mensagem (ADR-060, itens 5 e 8) em `services/chat-api/tests/integration/test_message_push_dispatch.py`
- [ ] T042 [P] [US2] Teste de log: `chat_push_dispatch` não contém token de push completo, `deviceIdentifier`, título, texto nem nomes, em `services/chat-api/tests/unit/test_push_logging.py`
- [ ] T043 [P] [US2] Teste do aplicativo: o toque no push guarda a conversa como navegação pendente e a abre depois do login quando a sessão expirou, e na hora com a sessão aberta (cenário 2.3) em `apps/mobile/src/services/notifications/__tests__/notification-response.test.js` — mais verificação manual num aparelho com *development build* (FCM/APNs `PENDENTE`), resultado no PR
- [ ] T044 [P] [US2] Teste do aplicativo: em primeiro plano, o push da conversa aberta não é mostrado, e o de outra conversa é (cenário 2.4; T12) em `apps/mobile/src/services/notifications/__tests__/notification-handler.test.js`
- [ ] T045 [P] [US2] Teste do aplicativo: com a permissão negada, a lista mostra o aviso do CHAT 28.08 com "Abrir ajustes do celular", o aparelho não registra e chama `removePushDevice` se estava registrado (cenário 2.5) em `apps/mobile/src/services/notifications/__tests__/push-registration.test.js`
- [ ] T046 [P] [US2] Teste do aplicativo: registro depois do login, a cada volta ao primeiro plano e na troca do token; nenhum registro na web; `removePushDevice` antes do logout, sem bloquear o logout se falhar (cenário 2.6; D11) em `apps/mobile/src/services/notifications/__tests__/push-registration.test.js`

### Implementação da história de usuário 2

- [ ] T047 [P] [US2] Criar `services/chat-api/src/chat_api/domain/conversation_names.py` com `GENERAL_CHANNEL_NAME = "Rede Andrade — Geral"` e o nome da conversa para o push (grupo e canal manual pelo nome; canal da propriedade pelo nome da propriedade; sem nome, título de 1 pra 1) ([pesquisa, R3](research.md#r3-conteúdo-agrupamento-e-som))
- [ ] T048 [US2] Criar `services/chat-api/src/chat_api/domain/push.py` com `MessagePush`, os textos de R3 e `decide_message_push`, recebendo `mentioned`, `mentions_everyone` e `request_effect` com padrão neutro (D12) e devolvendo título, texto, `collapse_key`, `thread_key`, `sound` e `data` só com identificadores ([data-model.md, Decisão do push](data-model.md#decisão-do-push-decide_message_push-domínio))
- [ ] T049 [US2] Implementar o `PushDeviceRepository` em `services/chat-api/src/chat_api/infrastructure/postgres_push_repository.py`: gravação com a substituição por aparelho e por token (`data-model.md` `push_devices.device_key`, `push_devices.push_token`, `push_devices.push_token_hash`, `push_devices.registered_at`, `push_devices.expires_at`), remoção do próprio, remoção por usuário, remoção por token e a consulta dos destinatários da mensagem ([data-model.md, Destinatários](data-model.md#destinatários-do-push-de-mensagem-pesquisa-r2))
- [ ] T050 [US2] Criar `services/chat-api/src/chat_api/application/push_device_service.py` (registrar com o SHA-256 do `deviceIdentifier`, `data-model.md` `push_devices.device_key`; exigir colaborador ativo no Chat, 409; remover só o próprio, sempre 204)
- [ ] T051 [US2] Criar as rotas `PUT /chat/push-device` e `POST /chat/push-device/remove` em `services/chat-api/src/chat_api/api/routes/notifications.py`, com os esquemas `PushDeviceInput` e `PushDeviceRemovalInput` em `services/chat-api/src/chat_api/api/schemas/notifications.py` (validação estrita do ADR-011)
- [ ] T052 [P] [US2] Criar o emissor simulado em `services/chat-api/src/chat_api/infrastructure/push/fake_sender.py` (guarda os pushes em memória para os testes e escreve no log só o tipo, a conversa e o resumo do token)
- [ ] T053 [P] [US2] Criar o emissor do FCM em `services/chat-api/src/chat_api/infrastructure/push/fcm_sender.py` (API HTTP v1, token OAuth pela asserção JWT RS256 assinada com `cryptography`, cache até 5 minutos antes de vencer, canal Android por `sound`)
- [ ] T054 [P] [US2] Criar o emissor do APNs em `services/chat-api/src/chat_api/infrastructure/push/apns_sender.py` (HTTP/2 com `httpx[http2]`, JWT ES256 renovado a cada 50 minutos, `apns-collapse-id`, `thread-id`, `sound` só quando pedido, ambiente por configuração) e acrescentar `httpx[http2]` a `services/chat-api/pyproject.toml`
- [ ] T055 [US2] Criar `services/chat-api/src/chat_api/infrastructure/push/routing_sender.py`, que escolhe o emissor pela plataforma, limita a concorrência e o timeout, desliga a plataforma sem credenciais fora de `local` e `test` com aviso no log na subida, e devolve por aparelho aceito, recusado ou falha temporária
- [ ] T056 [US2] Criar `services/chat-api/src/chat_api/application/message_push_dispatcher.py`: carrega os destinatários, resolve o nome da conversa (com `lookupPropertiesByIds` para o canal da propriedade, sem bloquear se falhar), chama `decide_message_push` por destinatário, envia, apaga os registros recusados e escreve `chat_push_dispatch` ([pesquisa, R13](research.md#r13-logs-auditoria-e-lgpd))
- [ ] T057 [US2] Agendar o `message_push_dispatcher` em segundo plano depois do commit de uma mensagem nova (não na repetição pelo `clientMessageId`) em `services/chat-api/src/chat_api/application/message_service.py` e na rota `sendMessage` em `services/chat-api/src/chat_api/api/routes/messages.py` (D1)
- [ ] T058 [US2] Apagar os `push_devices` do colaborador na mesma transação de `syncChatMember` com `status: inactive` em `services/chat-api/src/chat_api/application/member_sync_service.py` (D10)
- [ ] T059 [US2] Acrescentar à reconciliação o passo que apaga os registros vencidos (`data-model.md` `push_devices.expires_at`) e os pedidos com mais de 7 dias (`push_notification_requests.created_at`) em `services/chat-api/src/chat_api/application/member_reconciliation.py`, com teste em `services/chat-api/tests/integration/test_member_reconciliation.py` (D9)
- [ ] T060 [US2] Ligar o `RoutingSender` e o emissor simulado pela configuração em `services/chat-api/src/chat_api/api/dependencies.py` e `services/chat-api/src/chat_api/main.py`
- [ ] T061 [US2] Instalar o `expo-notifications` na versão do SDK 58 (ler antes a documentação versionada, conforme `apps/mobile/AGENTS.md`) e configurar o *config plugin* em `apps/mobile/app.json` e `apps/mobile/package.json`
- [ ] T062 [US2] Criar `apps/mobile/src/services/notifications/push-registration.js`: permissão, token nativo por `getDevicePushTokenAsync`, `addPushTokenListener`, registro no login e na volta ao primeiro plano, nada na web, remoção antes do logout e com a permissão retirada; chamar a remoção no fluxo de logout existente
- [ ] T063 [US2] Criar `apps/mobile/src/services/notifications/notification-channels.js` (canais Android `chat` e `chat-silent`) e `apps/mobile/src/services/notifications/notification-handler.js` (`setNotificationHandler` que esconde o push da conversa aberta)
- [ ] T064 [US2] Criar `apps/mobile/src/services/notifications/notification-response.js` com a navegação pendente do toque (`conversationId` para `/chat/[id]`; `target.screen` de outros serviços para a tela correspondente; desconhecida, o início) e ligá-la ao layout em `apps/mobile/src/app/_layout.jsx`; com a SPEC-026 na `dev`, a conversa abre com `aroundSeq = viewer.lastReadSeq + 1`
- [ ] T065 [US2] Mostrar o aviso de notificações desligadas (CHAT 28.08), com "Abrir ajustes do celular" (`Linking.openSettings`), acima da lista em `apps/mobile/src/features/chat/components/` e `apps/mobile/src/app/chat/index.jsx`
- [ ] T066 [US2] Conferência com o Figma: abrir pelo MCP do Figma o CHAT 28.03 e o CHAT 28.08 antes do código e conferir os textos do push e o aviso de notificações desligadas; o resultado vai na descrição do PR

**Ponto de verificação**: as histórias 1 e 2 funcionam sozinhas; o push real espera as contas do FCM e do APNs (`PENDENTE`).

---

## Fase 5: História de usuário 3 - Silenciar uma conversa (Prioridade: P2)

**Objetivo**: silenciar por 8 horas, 1 semana ou sempre, com menção e @todos furando o silêncio, em todos os aparelhos (FR-004, FR-005, FR-008).

**Teste independente**: silenciar um grupo por 8 horas, receber mensagens sem push, receber uma menção com push, e conferir que depois do prazo os pushes voltam.

### Testes da história de usuário 3 (ao menos um por cenário de aceite) ⚠️

- [ ] T067 [P] [US3] Teste de contrato de `muteConversation` (200 com `ConversationMute`, 400 com `duration` inválida, 401, 403, 404 para quem não participa hoje) e `unmuteConversation` (204, 401, 403, 404) em `services/chat-api/tests/contract/test_mute_contract.py`
- [ ] T068 [P] [US3] Teste de integração: silenciar por `eightHours`, `oneWeek` e `always` grava o período escolhido, devolve `until` (ausente em `always`) e aparece em `mute` na lista e no detalhe; silenciar de novo substitui (cenário 3.1) em `services/chat-api/tests/integration/test_mute.py`
- [ ] T069 [P] [US3] Teste unitário de `decide_message_push` com silêncio: mensagem comum não gera push (cenário 3.2); `mentioned` gera "Remetente mencionou você / em Nome da conversa", com som e `collapse_key` própria (cenário 3.3); `mentions_everyone` gera "Remetente em Nome da conversa / @todos · Nova mensagem" (cenário 3.4); dados de teste no lugar da SPEC-030 (C6; precedente DEC-027 q3) — em `services/chat-api/tests/unit/test_message_push.py`. **Espera o merge do #206**
- [ ] T070 [P] [US3] Teste de integração com relógio controlado: silenciada por 8 horas, nenhuma mensagem gera push durante o prazo (SC-003), e a mensagem depois do prazo gera, sem ação do colaborador (cenários 3.2 e 3.5) em `services/chat-api/tests/integration/test_mute.py`. **Espera o merge do #206**
- [ ] T071 [P] [US3] Teste de integração: `unmuteConversation` faz a próxima mensagem gerar push na hora (cenário 3.6), e o silêncio de um período encerrado não vale para o período novo de quem volta à conversa (D4) em `services/chat-api/tests/integration/test_mute.py`. A parte do push **espera o merge do #206**
- [ ] T072 [P] [US3] Teste de integração: silenciar e tirar o silêncio mandam `notificationState.updated` a todas as conexões da pessoa, inclusive em outra instância, e a lista do outro aparelho mostra o mesmo `mute` (cenário 3.7; FR-008) em `services/chat-api/tests/integration/test_notification_state_fanout.py`
- [ ] T073 [P] [US3] Teste do aplicativo: folha "Silenciar conversa" com as três opções e "Cancelar" (CHAT 28.05), sucesso (CHAT 28.06), faixa "Silenciada até …" com "Ativar avisos" e subtítulo do cabeçalho (CHAT 28.07), e a mudança vinda do `notificationState.updated` (cenários 3.1, 3.6 e 3.7) em `apps/mobile/src/features/chat/__tests__/conversation-mute.test.js`

### Implementação da história de usuário 3

- [ ] T074 [US3] Criar as rotas `PUT` e `DELETE /chat/conversations/{conversationId}/mute` em `services/chat-api/src/chat_api/api/routes/notifications.py`, com `MuteConversationInput` e `ConversationMute` em `services/chat-api/src/chat_api/api/schemas/notifications.py`, e os casos de uso em `services/chat-api/src/chat_api/application/notification_state_service.py` (período vigente obrigatório, 404 sem ele; `data-model.md` `conversation_mutes.duration`, `conversation_mutes.muted_until`, `conversation_mutes.muted_at`), com o `pg_notify` `notificationState` na mesma transação
- [ ] T075 [US3] Passar o silêncio vigente no `created_at` da mensagem para `decide_message_push` na consulta de destinatários em `services/chat-api/src/chat_api/infrastructure/postgres_push_repository.py` e em `services/chat-api/src/chat_api/application/message_push_dispatcher.py`. **Espera o merge do #206**
- [ ] T076 [P] [US3] Criar `apps/mobile/src/features/chat/useConversationMute.js` (silenciar, tirar o silêncio, estado vindo da conversa e do `notificationState.updated`)
- [ ] T077 [US3] Criar a folha de silenciar (CHAT 28.05), o sucesso (CHAT 28.06) e a faixa de silenciada com "Ativar avisos" e o subtítulo do cabeçalho (CHAT 28.07) em `apps/mobile/src/features/chat/components/` e ligar a entrada "Silenciar" ao menu da conversa em `apps/mobile/src/app/chat/[id]/`
- [ ] T078 [US3] Conferência com o Figma: abrir pelo MCP do Figma o CHAT 28.04, 28.05, 28.06 e 28.07 antes do código e conferir a tela pronta contra eles; o resultado vai na descrição do PR

**Ponto de verificação**: silêncio completo; menção e @todos reais chegam com a SPEC-030, que faz o teste de ponta a ponta deles.

---

## Fase 6: História de usuário 4 - Notificação de solicitações (Prioridade: P3)

**Objetivo**: um push só na primeira mensagem da solicitação, com o texto do CHAT 28.03, e nenhum nas seguintes nem nas arquivadas (FR-006; DEC-015 q3 e q6).

**Teste independente**: o mesmo da história 5 da SPEC-023.

### Testes da história de usuário 4 (ao menos um por cenário de aceite) ⚠️

- [ ] T079 [P] [US4] Teste unitário de `decide_message_push` com dados de teste: `requestOpened` gera "Nova solicitação de conversa / Remetente quer conversar com você", sem o texto e mesmo silenciada; `requestQuiet` não gera push (cenários 4.1 e 4.2) em `services/chat-api/tests/unit/test_message_push.py`. **Espera o merge do #206**
- [ ] T080 [US4] Teste de integração: três mensagens numa solicitação nova geram um push só, com o texto do CHAT 28.03 (cenário 4.1), e mensagens numa solicitação arquivada não geram push (cenário 4.2) em `services/chat-api/tests/integration/test_request_push.py`. **Espera o merge do #160 e do #206**
- [ ] T081 [US4] Teste de integração do total com a coluna real: as conversas com `request_status` `pending` ou `archived` não somam em `unreadTotal` (cenário 1.4) em `services/chat-api/tests/integration/test_unread_counters.py`. **Espera o merge do #160**

### Implementação da história de usuário 4

- [ ] T082 [US4] Passar o `request_effect` de cada destinatário, devolvido pelo caso de uso de envio da SPEC-023, ao `message_push_dispatcher` em `services/chat-api/src/chat_api/application/message_service.py` e `services/chat-api/src/chat_api/application/message_push_dispatcher.py`. **Espera o merge do #160 e do #206**
- [ ] T083 [US4] Ligar a condição `request_status = 'accepted'` (ou nula, em grupos e canais) no total de `services/chat-api/src/chat_api/application/notification_state_service.py` e na consulta de `services/chat-api/src/chat_api/infrastructure/postgres_message_repository.py`. **Espera o merge do #160**
- [ ] T084 [US4] Conferência com o Figma: abrir pelo MCP do Figma o CHAT 28.03 (push de solicitação) e o CHAT 28.01 (aba "Solicitações") e conferir o texto do push e que o número da aba vem de `getConversationRequestsSummary` (SPEC-023); o resultado vai na descrição do PR

**Ponto de verificação**: as quatro histórias funcionam de forma independente.

---

## Fase 7: Envio de push para outros serviços (ADR-060, item 3; consumida pela SPEC-037)

**Objetivo**: a operação interna `sendPushNotification`, com o formato fechado de [contracts/README.md](contracts/README.md#sendpushnotification--formato-fechado-para-a-spec-037).

**Toda a fase espera o merge do #206.**

- [ ] T085 [P] Teste de contrato de `sendPushNotification` (200 com `PushNotificationResult`, 400 com `kind` de outro serviço e com `params` que não são identificadores, 503) e da lista de consumidores igual ao `x-sura-consumidor` do contrato em `services/chat-api/tests/contract/test_send_push_notification_contract.py`
- [ ] T086 [P] Teste de segurança da operação interna, fora de `local` e `test`: sem token de serviço, com access token de usuário, com `aud` de outro serviço e com token vencido respondem 401 `AUTH_ACCESS_TOKEN_FAILED`; com token válido de serviço fora de `x-sura-consumidor` (por exemplo `usuarios`), 403 `FORBIDDEN`; e o gateway local responde 404 na rota, em `services/chat-api/tests/contract/test_send_push_notification_security.py`
- [ ] T087 [P] Teste de integração: `outcome` `sent` com aparelho, `noDevice` sem aparelho ou com todos os tokens recusados (e os registros apagados), `recipientUnavailable` para inativo ou desconhecido; o silêncio do Chat não vale; o mesmo `notificationId` devolve o resultado gravado com `repeated: true` sem novo envio; chamada concorrente com a linha `pending` recebe 503; falha do fornecedor responde 503 e permite reenviar (`data-model.md` `push_notification_requests.outcome`, `push_notification_requests.notification_id`) em `services/chat-api/tests/integration/test_send_push_notification.py`
- [ ] T088 [P] Teste do conteúdo mínimo da operação interna: os dados do push só levam `kind`, `screen` e os `params` de `target`, e o log `chat_push_request` não contém título nem texto, em `services/chat-api/tests/contract/test_push_payload_contract.py`
- [ ] T089 Acrescentar `PushNotificationRequest` a `services/chat-api/src/chat_api/domain/push.py` (prefixo de `kind` por serviço: `tarefas` → `tasks.`; `target` só com identificadores) e o `PushRequestRepository` em `services/chat-api/src/chat_api/infrastructure/postgres_push_repository.py` (`data-model.md` `push_notification_requests.caller`, `push_notification_requests.outcome`, `push_notification_requests.devices_count`)
- [ ] T090 Criar `services/chat-api/src/chat_api/application/push_notification_service.py` (idempotência, situação do destinatário, envio, resultado, log `chat_push_request`)
- [ ] T091 Criar a rota `POST /chat/push-notifications` em `services/chat-api/src/chat_api/api/routes/internal.py`, com `PushNotificationInput` e `PushNotificationResult` em `services/chat-api/src/chat_api/api/schemas/notifications.py`, e acrescentar `"sendPushNotification": frozenset({"tarefas"})` a `INTERNAL_OPERATION_CONSUMERS` em `services/chat-api/src/chat_api/api/internal_auth.py`
- [ ] T092 [P] Tratar no aplicativo o `target` dos pushes de outros serviços (`data.type` diferente de `chat.message`) em `apps/mobile/src/services/notifications/notification-response.js`, com teste em `apps/mobile/src/services/notifications/__tests__/notification-response.test.js`; a tela `taskDetail` é da SPEC-037

---

## Fase 8: Aviso dentro do aplicativo (CHAT 28.02)

**Objetivo**: o aviso do CHAT 28.02 no lugar do push do sistema em primeiro plano. **Toda a fase espera a DEC-087** ([plano](plan.md#decisão-pendente-dec-087)); se a resposta for "não", as tarefas saem e o frame sai da spec.

- [ ] T093 Teste do aplicativo: em primeiro plano, fora da conversa aberta, o push vira o aviso no topo com o remetente e "Nova mensagem · toque para abrir", sem o texto, e o toque abre a conversa; na conversa aberta, nada aparece, em `apps/mobile/src/features/chat/__tests__/in-app-notice.test.js`. **Espera a DEC-087**
- [ ] T094 Criar o componente do aviso e trocar o push do sistema por ele no `setNotificationHandler`, em `apps/mobile/src/features/chat/components/` e `apps/mobile/src/services/notifications/notification-handler.js`, conferindo o CHAT 28.02 pelo MCP do Figma antes do código e depois da tela pronta. **Espera a DEC-087**

---

## Fase 9: Acabamento e assuntos transversais

**Objetivo**: medições, documentação técnica e verificações finais.

- [ ] T095 Medir o SC-001 no local: tempo entre o commit e a chamada ao emissor simulado em 100 envios (meta: p95 abaixo de 1 segundo), e o p95 de `getChatUnreadSummary` e de `listConversations` com o contador (meta do plano: abaixo de 200 ms); com as contas do FCM e do APNs (`PENDENTE`), medir a chegada ao celular na homologação; os resultados vão na descrição do PR
- [ ] T096 [P] Atualizar `services/chat-api/README.md` (variáveis `CHAT_PUSH_*`, emissor simulado, credenciais pelo gerenciador de segredos) e `apps/mobile/docs/product-status.md`, `apps/mobile/docs/security-and-data.md`, `apps/mobile/docs/mocks.md` e `apps/mobile/README.md` (*development build* para o push, `google-services.json` fora do repositório)
- [ ] T097 [P] Conferir, antes do merge, se a SPEC-023, a SPEC-025, a SPEC-026 ou a SPEC-027 entraram antes na `dev` e refazer o `down_revision` de `20261210_chat_s028_notificacoes.py` (T3) e os trechos disputados do contrato (cabeçalho, `info.version`, fim de `paths`, `ConversationSummary`) e de `message_service.py`, `member_sync_service.py` e `member_reconciliation.py`
- [ ] T098 Rodar `python -m ruff check services/chat-api/src services/chat-api/tests`, `python -m pytest services/chat-api`, `npm --prefix apps/mobile test`, `npm --prefix apps/mobile run lint`, `npx --yes @redocly/cli@latest lint docs/04-contratos/openapi/chat.openapi.yaml` e a validação do AsyncAPI, e seguir o [guia de validação](quickstart.md); o resultado vai na descrição do PR
- [ ] T099 Passar `x-sura-status` das operações implementadas para `IMPLEMENTADO` no contrato oficial e tirar das descrições a nota "A SPEC-028 ainda não está implementada", em `docs/04-contratos/openapi/chat.openapi.yaml` e `docs/04-contratos/websocket/chat.asyncapi.yaml`

---

## Dependências e ordem de execução

### Dependências entre fases

- **Preparação (Fase 1)**: sem dependências.
- **Base (Fase 2)**: depende da Preparação; bloqueia todas as histórias.
- **US1 (Fase 3)**: depende da Base; não depende do #206.
- **US2 (Fase 4)**: depende da Base e do merge do #206.
- **US3 (Fase 5)**: depende da Base; as rotas, o evento e as telas não dependem do #206; a parte do push (T069 a T071, T075) depende da US2.
- **US4 (Fase 6)**: depende da US2; T080 a T083 esperam o merge do #160.
- **Operação interna (Fase 7)**: depende da Base e dos emissores da US2 (T052 a T055); espera o merge do #206.
- **Aviso no app (Fase 8)**: depende da US2 (T063) e espera a DEC-087.
- **Acabamento (Fase 9)**: depende das histórias desejadas.

### Dentro de cada história

- Os testes são escritos antes e falham antes da implementação.
- Domínio antes dos casos de uso; casos de uso antes das rotas; servidor antes do aplicativo, que anda em paralelo com o mock (T005).
- A tarefa de conferência com o Figma vem antes do código da tela e é repetida com a tela pronta.

### Oportunidades de paralelismo

- Fase 1: T002 a T006 em paralelo.
- Fase 2: T009, T010, T011, T013 e T014 em paralelo, depois de T007 e T008.
- US1: todos os testes (T015 a T024) em paralelo; T031 em paralelo com o servidor.
- US2: testes T034 a T046 em paralelo; emissores T052, T053 e T054 em paralelo; aplicativo (T061 a T065) em paralelo com o servidor.
- US3: T067 e T068 em paralelo com a US2; T076 e T077 em paralelo com o servidor.

### Exemplo de execução em paralelo (US2)

```text
T053 Emissor do FCM em infrastructure/push/fcm_sender.py
T054 Emissor do APNs em infrastructure/push/apns_sender.py
T052 Emissor simulado em infrastructure/push/fake_sender.py
T062 Registro do aparelho no aplicativo
```

## Estratégia de implementação

### MVP

1. Fases 1 e 2.
2. Fase 3 (US1): contador e total, que já funcionam sem push e sem o #206.
3. Parte da Fase 5 (US3) que não depende do push: silenciar, tirar o silêncio, evento e telas.
4. **Parar e validar** com o [guia de validação](quickstart.md), cenário 1 e 3.

### Entrega incremental

1. Depois do merge do #206: Fase 4 (US2), o resto da Fase 5 e a Fase 7, para a SPEC-037 começar a chamar a operação interna.
2. Depois do merge do #160: Fase 6 (US4).
3. Depois da DEC-087: Fase 8, se entrar.
4. Com as contas do FCM e do APNs: verificação manual no celular (T043) e medição do SC-001 (T095).

## Cobertura dos cenários de aceite

| Cenário | Tarefas de teste |
| --- | --- |
| 1.1 | T017, T021, T022 |
| 1.2 | T018, T022 |
| 1.3 | T019, T021 |
| 1.4 | T020 (dados de teste), T081 (#160) |
| 2.1 | T034, T038 |
| 2.2 | T034 |
| 2.3 | T043 (mais verificação manual) |
| 2.4 | T044 |
| 2.5 | T045 |
| 2.6 | T039, T046 |
| 3.1 | T067, T068, T073 |
| 3.2 | T069, T070 |
| 3.3 | T069 (dados de teste; ponta a ponta na SPEC-030) |
| 3.4 | T069 (dados de teste; ponta a ponta na SPEC-030) |
| 3.5 | T070 |
| 3.6 | T071, T073 |
| 3.7 | T072, T073 |
| 4.1 | T079, T080 (#160) |
| 4.2 | T079, T080 (#160) |
| Borda: agrupamento por conversa sem som a cada mensagem | T034, T040 |
| Borda: mensagem do próprio colaborador de outro aparelho | T034, T038 |
| Borda: canal geral notifica todos | T038 (canal geral entre os casos) |
| Borda: mensagem apagada antes do push | Sem teste nesta spec: a exclusão é da SPEC-031; o push já enviado não é recolhido (R1) |
| SC-001 | T095 (manual) |
| SC-002 | T035, T088 |
| SC-003 | T070 |
