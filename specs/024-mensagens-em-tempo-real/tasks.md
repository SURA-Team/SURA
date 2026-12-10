---

description: "Lista de tarefas da SPEC-024 — Envio e recebimento de mensagens em tempo real"
---

# Tarefas: Envio e recebimento de mensagens em tempo real

**Entrada**: documentos de desenho em `specs/024-mensagens-em-tempo-real/`

**Tarefa no Suricato**: SPEC-024. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/README.md](contracts/README.md), o [Contrato WebSocket do Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml) e o [ADR-043 — Conexão em tempo real do Chat](../../docs/02-arquitetura/adrs/ADR-043-conexao-em-tempo-real-do-chat.md).

**Testes**: cada cenário de aceite do spec.md tem ao menos uma tarefa de teste automatizado, indicada entre parênteses (por exemplo, "cenário 2.3"), e os casos de borda também. O SC-001 e o SC-004 têm verificação manual medida (T066), com o resultado na descrição do PR.

**Organização**: as tarefas são agrupadas por história de usuário. As histórias 1 e 2 são P1 e entram juntas no PR: a história 1 entrega o envio e o recebimento, e a história 2 fecha quem pode enviar. Nenhuma das duas vai para homologação sem a outra.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (US1 a US3)

## Convenções de caminho

- **Chat**: código em `services/chat-api/src/chat_api/`; testes em `services/chat-api/tests/{unit,contract,integration}/`. A estrutura é a da SPEC-022.
- **Aplicativo**: `apps/mobile/src/`.
- Rode tudo a partir da raiz do repositório.

## Dependências externas a esta lista

- **SPEC-022** (PR #159): cria o `chat-api`, o banco `sura_chat`, `viewer.canPublish`, o `ChatProfile`, os componentes do Chat no aplicativo e o `chat.openapi.yaml`. Está empilhada nesta branch desde 2026-12-04 (ADR-039, item 3): as tarefas abaixo não esperam o merge dela, mas começam por T001, e o PR fica em rascunho até esse merge ([pesquisa, R14](research.md#r14-dependência-da-spec-022-e-ordem-do-trabalho)).
- **SPEC-023** (PR #160): a regra do perfil restrito (DEC-015 q1) entra em `canPublish`. T054 liga as duas, conforme a que receber merge depois.
- **Frames do Chat no Figma** (UX/UI): CHAT 24.01 a 24.11, ligados na tabela de estados da spec. As tarefas de tela seguem esses frames.

---

## Fase 1: Preparação (infraestrutura compartilhada)

**Objetivo**: a branch tem a SPEC-022, o contrato REST das mensagens e o ambiente local repassando o WebSocket ao `chat-api`.

- [X] T001 Trazer de novo a branch da SPEC-022 (`feat/SPEC-022-conversas`) para esta, com merge, se ela tiver mudado desde o empilhamento de 2026-12-04, e de novo depois do merge dela na `dev`, e conferir que `services/chat-api`, `docs/04-contratos/openapi/chat.openapi.yaml` e `docs/02-arquitetura/adrs/ADR-042-canais-automaticos-e-participacao-no-chat.md` existem e que os testes do `chat-api` passam (`python -m pytest services/chat-api`)
- [x] T002 Aplicar ao Contrato OpenAPI de Chat tudo o que [contracts/README.md](contracts/README.md) descreve: cabeçalho e versão `0.2.0`, tag `Mensagens`, as quatro operações novas com `x-sura-status: APROVADO_NAO_IMPLEMENTADO`, os esquemas novos (`Message`, `MessagePreview`, `MessageEnvelope`, `SendMessageInput`, `MarkReadInput`, `RealtimeTicket`), `lastMessage`, `lastSeq` e `hasUnread` em `ConversationSummary` e `Conversation`, `MESSAGE_CLIENT_ID_CONFLICT` em `ConversationConflict` e as descrições de `canPublish`, `listConversations` e `syncChatMember`, em docs/04-contratos/openapi/chat.openapi.yaml
- [x] T003 Validar o contrato REST com `npx @redocly/cli lint chat` e conferir que a referência `../openapi/chat.openapi.yaml#/components/schemas/Message` do contrato WebSocket resolve, em docs/04-contratos/websocket/chat.asyncapi.yaml
- [X] T004 [P] Acrescentar nos extras `dev` o `jsonschema` (se ainda não estiver) e conferir que `uvicorn[standard]` e `psycopg` já estão nas dependências, sem acrescentar nenhuma, em services/chat-api/pyproject.toml
- [X] T005 [P] Acrescentar a `ChatSettings` as variáveis `CHAT_REALTIME_PUBLIC_URL` (endereço `wss://` devolvido no ticket), `CHAT_REALTIME_FANOUT_CONCURRENCY` (padrão 50), `CHAT_REALTIME_FANOUT_TIMEOUT_SECONDS` (padrão 2) e `CHAT_REALTIME_EXPIRY_CHECK_SECONDS` (padrão 30), em services/chat-api/src/chat_api/settings.py
- [ ] T006 Encaminhar `/api/v1/chat/realtime` ao `chat-api` com o *upgrade* de WebSocket (cabeçalhos `Upgrade` e `Connection`), antes da regra geral de `/api/v1/chat/`, com `proxy_read_timeout` acima do intervalo do *ping* do protocolo ([pesquisa, R13](research.md#r13-ambiente-local-o-mesmo-caminho-da-nuvem)), em infra/compose/gateway/nginx.conf
- [ ] T007 Acrescentar ao `chat-api` no Compose `CHAT_REALTIME_PUBLIC_URL=ws://localhost:<porta do gateway>/api/v1/chat/realtime`, em infra/compose/docker-compose.yml
- [X] T008 [P] Documentar as variáveis novas em .env.example e infra/compose/.env.example

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: banco, domínio, repositórios, registro das conexões, aviso entre instâncias e mocks prontos para todas as histórias.

**⚠️ CRÍTICO**: nenhuma história de usuário começa antes de esta fase terminar

### Banco

- [X] T011 Criar a migração `chat002` conforme data-model.md: a tabela `messages` (`messages.id`, `messages.conversation_id`, `messages.seq`, `messages.author_user_id`, `messages.client_message_id`, `messages.body`, `messages.created_at`, com os dois índices únicos e o `CHECK`), `realtime_tickets` (`realtime_tickets.ticket_hash`, `realtime_tickets.user_id`, `realtime_tickets.session_id`, `realtime_tickets.connection_expires_at`, `realtime_tickets.expires_at`, `realtime_tickets.used_at`), `conversations.last_seq` e `conversation_participants.last_read_seq`, preenchendo `last_read_seq` dos períodos existentes com o `last_seq` da conversa, em services/chat-api/alembic/versions/20261202_chat002_mensagens.py
- [X] T012 Acrescentar os modelos SQLAlchemy de `messages` e `realtime_tickets` e as colunas `conversations.last_seq` e `conversation_participants.last_read_seq` (data-model.md) em services/chat-api/src/chat_api/infrastructure/database/models.py
- [X] T013 Fazer a entrada num período de participação gravar `conversation_participants.last_read_seq` com o `conversations.last_seq` da conversa naquele momento (data-model.md; DEC-017 q3), em todos os pontos que abrem período (criação, adição, sincronização), em services/chat-api/src/chat_api/domain/participation.py e services/chat-api/src/chat_api/infrastructure/postgres_conversation_repository.py

### Domínio

- [X] T014 [P] Criar a validação do texto e o formato da mensagem conforme data-model.md (`messages.body`) e a [pesquisa, R10](research.md#r10-validação-do-texto): recusa do texto só com espaços em branco e de caracteres de controle diferentes de `\n`, `\r` e `\t`, contagem por ponto de código, texto gravado sem alteração; a prévia de 200 pontos de código de `MessagePreview`, em services/chat-api/src/chat_api/domain/message.py
- [X] T015 [P] Criar as regras puras da conexão em services/chat-api/src/chat_api/domain/realtime.py, conforme data-model.md (`realtime_tickets.expires_at`, `realtime_tickets.connection_expires_at` e o prazo da conexão aberta): geração do ticket com `secrets.token_urlsafe(32)`, hash SHA-256, validade de 60 segundos, conexão vencida e motivos de fechamento `expired` e `userInactivated`
- [X] T016 [P] Testes unitários de T014 e T015 (emoji, quebras de linha, 4.000 e 4.001 pontos de código, espaços, caracteres de controle, ticket vencido e conexão vencida) em services/chat-api/tests/unit/test_message.py e services/chat-api/tests/unit/test_realtime.py

### Repositórios, registro das conexões e aviso entre instâncias

- [X] T017 Criar a porta `MessageRepository` e o adaptador PostgreSQL em services/chat-api/src/chat_api/application/ports/repositories.py e services/chat-api/src/chat_api/infrastructure/postgres_message_repository.py ([pesquisa, R3 e R4](research.md#r3-ordem-e-posição-das-mensagens-seq-por-conversa)). Ele deve:
  - na gravação, travar a conversa com `UPDATE conversations SET last_seq = last_seq + 1 ... RETURNING`, gravar a mensagem com `created_at = clock_timestamp()` e atualizar `last_message_at` e `last_activity_at` na mesma transação (data-model.md: `messages.seq`, `messages.created_at`, `conversations.last_seq`);
  - buscar por `(author_user_id, client_message_id)` antes de gravar e tratar a violação do índice único como "já existe", devolvendo a gravada (data-model.md: `messages.client_message_id`);
  - listar as mais recentes ou as de `seq` acima de `afterSeq`, em ordem crescente, a partir do `joined_at` do período vigente;
  - avançar `conversation_participants.last_read_seq` só para cima, limitado a `conversations.last_seq`.
- [X] T018 [P] Criar a porta `RealtimeRepository` e o adaptador PostgreSQL em services/chat-api/src/chat_api/infrastructure/postgres_realtime_repository.py: gravar ticket só com o hash (data-model.md: `realtime_tickets.ticket_hash`), usar ticket de forma atômica (data-model.md: `realtime_tickets.used_at` e `realtime_tickets.expires_at`), devolvendo o prazo da conexão (`realtime_tickets.connection_expires_at`), listar os participantes vigentes de uma conversa entre um conjunto de usuários (a consulta de destinatários do data-model.md) e apagar os tickets vencidos
- [X] T019 [P] Criar a porta `ConnectionRegistry` e o registro em memória da instância ([pesquisa, R12](research.md#r12-registro-das-conexões-na-memória-da-instância)): registrar e remover conexão por usuário, com `sessionId` e prazo; dizer quais usuários têm conexão aberta e não vencida; enviar um evento a um conjunto de conexões em paralelo, até `CHAT_REALTIME_FANOUT_CONCURRENCY`, com o timeout de `CHAT_REALTIME_FANOUT_TIMEOUT_SECONDS`, fechando e removendo a que falhar; fechar as conexões de um usuário com `connection.closing`; fechar as vencidas com `expired` a cada `CHAT_REALTIME_EXPIRY_CHECK_SECONDS`, em services/chat-api/src/chat_api/application/ports/realtime.py e services/chat-api/src/chat_api/infrastructure/realtime/connection_registry.py
- [X] T020 [P] Criar a porta `RealtimeNotifier` (`notify_message(conversation_id, message_id)`, chamada dentro da transação, e `notify_close_user(user_id, reason)`) e o adaptador PostgreSQL ([pesquisa, R2](research.md#r2-websocket-no-chat-api-com-aviso-entre-instâncias-pelo-postgresql)): `pg_notify('chat_realtime', ...)` na transação, com o identificador de correlação, e a escuta `LISTEN chat_realtime` numa conexão assíncrona própria do `psycopg` 3, fora do pool do SQLAlchemy, iniciada e encerrada no `lifespan` do `main.py`, que reconecta com espera crescente se cair e entrega cada aviso à distribuição, em services/chat-api/src/chat_api/application/ports/realtime.py e services/chat-api/src/chat_api/infrastructure/realtime/postgres_notifier.py; e o socket falso para os testes, que registra o que recebeu e simula falha, em services/chat-api/tests/support/fake_websocket.py
- [X] T021 [P] Testes de integração do repositório (data-model.md: índices únicos de `messages`, `CHECK` de `messages.body`, uso único de `realtime_tickets.used_at`) e do aviso (o `pg_notify` só chega à escuta depois do commit e não chega se a transação for desfeita) em services/chat-api/tests/integration/test_message_repository.py, services/chat-api/tests/integration/test_realtime_repository.py e services/chat-api/tests/integration/test_realtime_notifier.py

### Aplicativo: cliente e mocks

- [X] T022 [P] Acrescentar `sendMessage`, `listConversationMessages`, `markConversationRead` e `createRealtimeTicket` à fachada, ao cliente HTTP e aos tipos em apps/mobile/src/services/chat/chat-service.js, apps/mobile/src/services/chat/chat-service.api.js e apps/mobile/src/services/chat/chat-types.js
- [X] T023 [P] Acrescentar as mesmas operações ao mock de cliente (ADR-021), com `seq`, idempotência por `clientMessageId`, as recusas 400, 403, 404 e 409 e `lastMessage` e `hasUnread` nas conversas, em apps/mobile/src/services/chat/chat-service.mock.js e apps/mobile/src/services/mocks/fixtures/chat-fixtures.js
- [X] T024 [P] Criar o mock da conexão em tempo real, que emite `message.created` e `connection.closing` no próprio processo e permite simular queda, em apps/mobile/src/services/chat/realtime/realtime-client.mock.js
- [X] T025 Testes do cliente e do mock (formatos do contrato, idempotência, recusas) em apps/mobile/src/services/__tests__/chat.test.js

**Ponto de verificação**: base pronta; as histórias de usuário já podem começar

---

## Fase 3: História de usuário 1 - Enviar e receber uma mensagem de texto na hora (Prioridade: P1) 🎯 MVP

**Objetivo**: o colaborador envia uma mensagem, e os participantes conectados a veem chegar na hora, com autor, data e hora, também nos outros aparelhos dele.

**Teste independente**: dois colaboradores com o aplicativo aberto na mesma conversa; um envia, o outro vê a mensagem em até 2 segundos.

### Testes da história de usuário 1 (ao menos um por cenário de aceite) ⚠️

> **OBSERVAÇÃO: escreva estes testes PRIMEIRO e confirme que eles FALHAM antes da implementação**

- [X] T026 [P] [US1] Teste de contrato de `sendMessage` (201 com `seq`, `createdAt` e `author`; 400 de vazio, só espaços e 4.001 caracteres) e de `listConversationMessages` (mais recentes, `afterSeq`, `hasMore`) contra o Contrato OpenAPI de Chat (cenários 1.1, 1.3, 1.5 e 1.6) em services/chat-api/tests/contract/test_messages_contract.py
- [X] T027 [P] [US1] Teste de contrato de `createRealtimeTicket` e da abertura da conexão em `/api/v1/chat/realtime`: ticket válido abre; ticket ausente, vencido ou já usado recusa o *handshake* com HTTP 401 (ADR-043, item 2), em services/chat-api/tests/contract/test_realtime_contract.py
- [X] T028 [P] [US1] Teste de contrato dos eventos: cada `message.created` e `connection.closing` enviado pelo registro de conexões ao socket falso valida contra os esquemas do Contrato WebSocket do Chat, com o `$ref` ao esquema `Message` resolvido, em services/chat-api/tests/contract/test_realtime_events_contract.py
- [X] T029 [P] [US1] Teste de contrato de `markConversationRead` e de `lastMessage`, `lastSeq` e `hasUnread` em `listConversations` e `getConversation` (cenário 1.2) em services/chat-api/tests/contract/test_conversation_unread_contract.py
- [X] T030 [P] [US1] Teste de integração da ordem: 20 envios concorrentes de autores diferentes na mesma conversa recebem `seq` de 1 a 20 sem lacuna, e `createdAt` acompanha o `seq` (cenário 1.3, FR-005, caso de borda das mensagens no mesmo instante) em services/chat-api/tests/integration/test_message_ordering.py
- [X] T031 [P] [US1] Teste de integração da distribuição, com duas instâncias do `chat-api` sobre o mesmo banco: o evento vai a todas as conexões abertas dos participantes vigentes, nas duas instâncias, inclusive às outras conexões do autor, com `clientMessageId` só nas do autor; não vai a conexão vencida nem a quem não participa; a conexão que falha no envio sai do registro (cenários 1.1 e 1.4, FR-001, FR-009) em services/chat-api/tests/integration/test_message_fanout.py
- [ ] T032 [P] [US1] Teste de integração de ponta a ponta pelo gateway local no Compose: ticket, conexão, envio por `sendMessage` e evento recebido no socket; o mesmo ticket recusado na segunda conexão; `ping` respondido com `pong` (ADR-043, item 2) em services/chat-api/tests/integration/test_realtime_end_to_end.py
- [X] T033 [P] [US1] Teste da conversa aberta: mensagens com autor, data e hora; mensagem nova recebida pelo evento aparece sem recarregar, na posição do `seq`; o envio mostra "enviando" até a resposta (cenários 1.1, 1.3 e 1.4; caso de borda do emoji e das quebras de linha) em apps/mobile/src/features/chat/__tests__/conversation-messages.test.js
- [X] T034 [P] [US1] Teste da lista de conversas: `message.created` de conversa que não está aberta sobe a conversa ao topo e marca não lida; abrir a conversa chama `markConversationRead` e tira a marca (cenário 1.2) em apps/mobile/src/features/chat/__tests__/conversation-list-realtime.test.js
- [X] T035 [P] [US1] Teste do campo de escrever: botão de enviar inativo sem texto ou só com espaços; aviso do limite de 4.000 caracteres; toque duplo no botão dispara um envio só, com um `clientMessageId` (cenários 1.5 e 1.6; caso de borda do toque duplo) em apps/mobile/src/features/chat/__tests__/composer.test.js

### Implementação da história de usuário 1

- [X] T036 [US1] Criar o caso de uso `message_service` com `send_message` (validação de T014, gravação de T017, `last_read_seq` do autor avançado ao próprio `seq`, `notify_message` na mesma transação), `list_conversation_messages` e `mark_conversation_read`, só para quem tem participação vigente (404 caso contrário), em services/chat-api/src/chat_api/application/message_service.py
- [X] T037 [US1] Criar a distribuição `message_fanout`, chamada pela escuta a cada aviso `message`: se a instância tem conexões de usuários da conversa, lê a mensagem e os participantes vigentes uma vez, monta o evento `message.created` (com o `author` pelo `ChatProfile` em cache e as duas variantes, com e sem `clientMessageId`), entrega pelo registro de conexões, fechando as vencidas, e registra `chat_realtime_fanout` no log, com a correlação do aviso, a quantidade de conexões e de falhas, sem texto e sem identificador de conexão completo, em services/chat-api/src/chat_api/application/message_fanout.py
- [X] T038 [US1] Criar o caso de uso `realtime_connection_service`: emitir ticket com o `sessionId` e o `exp` do access token (recusa 409 `CONVERSATION_ACTION_NOT_ALLOWED` para colaborador que não está ativo no Chat), abrir a conexão (usar o ticket de forma atômica, conferir que o colaborador está ativo no Chat e registrá-la na instância com o prazo do ticket), tirá-la do registro quando fechar, e `close_user_connections(user_id, reason)`, que avisa todas as instâncias por `notify_close_user`, em services/chat-api/src/chat_api/application/realtime_connection_service.py
- [X] T039 [US1] Criar as rotas `sendMessage` (201 na gravação, 200 na repetição), `listConversationMessages` e `markConversationRead` com os esquemas em camelCase, em services/chat-api/src/chat_api/api/routes/messages.py e services/chat-api/src/chat_api/api/schemas/messages.py
- [X] T040 [US1] Criar a rota `createRealtimeTicket` (com `Cache-Control: no-store`) e o WebSocket `/chat/realtime` ([pesquisa, R2](research.md#r2-websocket-no-chat-api-com-aviso-entre-instâncias-pelo-postgresql)): confere o ticket da *query string* antes de aceitar e recusa o *handshake* com HTTP 401 (`send_denial_response` do Starlette); responde `ping` com `pong` sem consultar a Auth API; gera a correlação da conexão; nunca registra o ticket no log, em services/chat-api/src/chat_api/api/routes/realtime.py; registrar os dois routers em services/chat-api/src/chat_api/main.py
- [X] T041 [US1] Acrescentar `lastMessage` (`MessagePreview`), `lastSeq` e `hasUnread` (mensagem de outro autor com `seq` acima de `conversation_participants.last_read_seq`, data-model.md) à lista e ao detalhe das conversas, em services/chat-api/src/chat_api/application/conversation_queries.py e services/chat-api/src/chat_api/api/schemas/conversations.py
- [X] T042 [US1] Atualizar o teste de cobertura do contrato com as quatro operações novas, em services/chat-api/tests/contract/test_contract_coverage.py
- [X] T043 [US1] Criar o cliente em tempo real ([pesquisa, R15](research.md#r15-aplicativo)): pede o ticket, abre o `WebSocket` na `url` devolvida, manda `ping` a cada 5 minutos, expõe o estado (`connecting`, `open`, `offline`) e entrega os eventos às telas, em apps/mobile/src/services/chat/realtime/realtime-client.js
- [X] T044 [US1] Criar o hook `useConversationMessages`: carrega as mais recentes, acrescenta as do evento pela ordem do `seq`, ignora o evento repetido pelo `id` e casa o evento do próprio envio pelo `clientMessageId`, e chama `markConversationRead` com a última mensagem visível ao abrir a conversa e, para as mensagens que chegam, só se houve interação dentro de `sessionInactivityTimeout` (senão, na próxima interação; [pesquisa, R9](research.md#r9-indicação-de-não-lida-na-lista)), em apps/mobile/src/features/chat/useConversationMessages.js
- [X] T045 [US1] Tela da conversa aberta, estados de carregamento, preenchido e vazio, pelos frames CHAT 24.01 a 24.04, com o balão de mensagem (`Chat / Balão de mensagem`) mostrando autor, data e hora, em apps/mobile/src/features/chat/components/MessageArea/index.jsx e apps/mobile/src/app/chat/[id]/index.jsx
- [X] T046 [US1] Campo de escrever, estados inicial, preenchido e enviando, pelos frames CHAT 24.05 e 24.06, com o `clientMessageId` gerado pelo `expo-crypto` e a contagem por ponto de código para o aviso do limite, em apps/mobile/src/features/chat/components/Composer/index.jsx
- [X] T047 [US1] Lista de conversas com a prévia da última mensagem, a subida ao topo e a marca de não lida pelo evento, pelo frame CHAT 24.11, em apps/mobile/src/features/chat/components/ConversationRow/index.jsx e apps/mobile/src/app/chat/index.jsx
- [X] T074 [US1] Conferir as telas da história de usuário 1 com os frames do spec.md (CHAT 24.01, CHAT 24.05, CHAT 24.11) pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

**Ponto de verificação**: aqui, a história de usuário 1 já funciona e pode ser testada sozinha no ambiente local

---

## Fase 4: História de usuário 2 - Só envia quem pode escrever na conversa (Prioridade: P1)

**Objetivo**: o servidor só aceita a mensagem de quem participa e pode escrever na conversa, e encerra a conexão do colaborador inativado.

**Teste independente**: enviar direto pela API uma mensagem a uma conversa de que o colaborador não participa e conferir a recusa.

### Testes da história de usuário 2 (ao menos um por cenário de aceite) ⚠️

- [X] T048 [P] [US2] Teste de contrato das recusas de `sendMessage`: 404 `CONVERSATION_NOT_FOUND` para quem não participa (cenário 2.1); 403 `FORBIDDEN` com `requiredPermission: chat.generalChannel.publish` no canal geral (cenário 2.2); 404 para o removido e para quem saiu do grupo (cenário 2.3); para o colaborador inativado (cenário 2.4), os dois casos: HTTP 401 `AUTH_ACCESS_TOKEN_FAILED` com a sessão já revogada pela inativação (o caso comum, ADR-005), e 409 `CONVERSATION_ACTION_NOT_ALLOWED` quando o Chat já o tem como inativo (`chat_members.status`) e o token ainda é aceito; 409 também para a conversa só leitura e para o canal manual sem `can_publish`; em todos, nenhum evento enviado, em services/chat-api/tests/contract/test_send_message_authorization_contract.py
- [X] T049 [P] [US2] Teste unitário de que o envio usa a mesma decisão de `viewer.canPublish` em todos os tipos de conversa (geral, propriedade, manual, grupo, 1 pra 1, só leitura) em services/chat-api/tests/unit/test_send_permission.py
- [X] T050 [P] [US2] Teste de integração da inativação: `syncChatMember` com `status: inactive` envia `connection.closing` com `userInactivated` e fecha todas as conexões do colaborador, também as mantidas por outra instância; o pedido de ticket dele é recusado depois (cenário 2.4, FR-008) em services/chat-api/tests/integration/test_inactivation_closes_connections.py
- [X] T051 [P] [US2] Teste do aplicativo: campo de escrever ausente com `viewer.canPublish` falso ou `readOnly` (frame CHAT 24.08); recusa 404 de quem acabou de ser removido mostra o aviso e tira o campo (caso de borda); recusa 401 segue o fluxo de sessão do ADR-005 (caso de borda da sessão expirada) em apps/mobile/src/features/chat/__tests__/send-permission.test.js
- [X] T073 [P] [US2] Teste de integração da situação do colega sem o cache: na conversa 1 pra 1, com o colega ativo no cache de perfis e inativo no mock do Serviço de Usuários, `sendMessage` responde 409 `CONVERSATION_ACTION_NOT_ALLOWED`, não grava e não envia evento; com o Serviço de Usuários sem resposta, responde 503 `SERVICE_UNAVAILABLE`, sem gravar; em grupo, a mesma situação de um participante não muda o envio ([pesquisa, R11](research.md#r11-quem-envia-a-mesma-regra-de-viewercanpublish); cenário 2.4, DEC-007 q2) em services/chat-api/tests/integration/test_send_message_colleague_status.py

### Implementação da história de usuário 2

- [X] T052 [US2] Aplicar em `send_message` a decisão de `canPublish` do domínio da SPEC-022, com as respostas da [pesquisa, R11](research.md#r11-quem-envia-a-mesma-regra-de-viewercanpublish), antes de qualquer gravação, em services/chat-api/src/chat_api/application/message_service.py. Na conversa 1 pra 1, a situação do colega vem de `lookupUserDirectory` sem o cache de perfis da SPEC-022 (503 se o Serviço de Usuários não responder)
- [X] T053 [US2] Fazer `syncChatMember` com `status: inactive` chamar `close_user_connections(user_id, "userInactivated")` depois do commit da sincronização, sem falhar a sincronização se o aviso falhar (registra no log), em services/chat-api/src/chat_api/application/member_sync_service.py
- [X] T054 [US2] Ligar a regra do perfil restrito (DEC-015 q1): se a SPEC-023 já estiver na `dev`, conferir que a decisão dela está em `canPublish` e acrescentar a T048 o cenário de envio a pessoa de perfil restrito sem a permissão; se não estiver, registrar no PR que a SPEC-023 aplica a regra ao entrar, em services/chat-api/src/chat_api/domain/conversation.py
- [X] T055 [US2] Esconder o campo de escrever por `viewer.canPublish` e `readOnly` (frame CHAT 24.08), e tratar a recusa 404 com aviso e a 403 e 409 com o aviso de que a pessoa não pode escrever na conversa, em apps/mobile/src/features/chat/components/Composer/index.jsx e apps/mobile/src/features/chat/useConversationMessages.js
- [X] T075 [US2] Conferir as telas da história de usuário 2 com os frames do spec.md (CHAT 24.08) pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

**Ponto de verificação**: aqui, as histórias de usuário 1 e 2 funcionam de forma independente

---

## Fase 5: História de usuário 3 - Falha, sem conexão e reconexão (Prioridade: P2)

**Objetivo**: sem conexão, o colaborador sabe disso, não perde o que tentou enviar e, ao voltar, recebe o que chegou no intervalo, sem duplicar.

**Teste independente**: desligar a rede do aparelho, tentar enviar, religar e conferir o envio e o recebimento do que chegou no intervalo.

### Testes da história de usuário 3 (ao menos um por cenário de aceite) ⚠️

- [X] T056 [P] [US3] Teste de contrato e de integração da idempotência: o mesmo `clientMessageId` reenviado responde 200 com a mesma mensagem, sem gravar de novo nem enviar outro evento; dois envios simultâneos com o mesmo `clientMessageId` gravam uma vez; mesmo `clientMessageId` com outro texto responde 409 `MESSAGE_CLIENT_ID_CONFLICT` (cenário 3.3, FR-004, SC-003, caso de borda do toque duplo) em services/chat-api/tests/integration/test_send_message_idempotency.py
- [X] T057 [P] [US3] Teste de integração da recuperação: com o aparelho desconectado, 20 mensagens enviadas por outros são devolvidas por `listConversationMessages` com `afterSeq`, na ordem, e `listConversations` traz `lastSeq` e `hasUnread` atualizados (cenário 3.4, FR-007) em services/chat-api/tests/integration/test_message_catch_up.py
- [X] T058 [P] [US3] Teste de integração de falha: com o banco do Chat indisponível (Toxiproxy ou sessão que falha), `sendMessage` responde 503 sem gravar e sem evento (cenário 3.5) em services/chat-api/tests/integration/test_send_message_failure.py
- [X] T059 [P] [US3] Teste do cliente em tempo real: reconexão com espera crescente (1, 2, 4, 8, 16, até 30 segundos) depois de uma queda; no `connectionExpiresAt`, com interação recente, o pedido de ticket recebe 401, o token é renovado pelo fluxo do ADR-005 e a conexão reabre, sem nenhuma renovação do token antes do `exp`; ticket pedido com o token perto do `exp` gera conexão curta, tratada pelo mesmo fluxo; sem interação dentro de `sessionInactivityTimeout`, a conexão vence sem reconectar e nenhuma chamada REST é disparada por evento recebido; com `userInactivated`, não reconecta (ADR-043, itens 3 a 5) em apps/mobile/src/services/chat/realtime/__tests__/realtime-client.test.js
- [X] T060 [P] [US3] Teste do aplicativo sem conexão: aviso de sem conexão com o `expo-network` desligado ou a conexão fechada há mais de 5 segundos, e o aviso some ao reconectar (cenário 3.1); envio sem rede fica como não enviado, com "tentar de novo", e continua na tela (cenário 3.2); "tentar de novo" reenvia com o mesmo `clientMessageId` (cenário 3.3); falha 503 marca como não enviada (cenário 3.5); ao reconectar, as mensagens do intervalo aparecem na ordem; evento com lacuna no `seq` dispara a busca com `afterSeq` (cenário 3.4) em apps/mobile/src/features/chat/__tests__/offline-and-retry.test.js

### Implementação da história de usuário 3

- [X] T061 [US3] Completar o cliente em tempo real com a reconexão com espera crescente e aleatória depois de uma queda, a reconexão no `connectionExpiresAt` pelo fluxo de 401 e renovação do ADR-005 (sem renovar o token antes do `exp`), a reconexão só com interação dentro de `sessionInactivityTimeout` (ADR-043, itens 3 e 4), o tratamento de `connection.closing` e o aviso de reconexão às telas, em apps/mobile/src/services/chat/realtime/realtime-client.js
- [X] T062 [US3] Registrar a interação do colaborador (toque, navegação, envio) para a regra de renovação, num ponto só do aplicativo, em apps/mobile/src/services/chat/realtime/user-activity.js
- [X] T063 [US3] Acrescentar a `useConversationMessages` a lista em memória de mensagens não enviadas (DEC-017 q4), o "tentar de novo" com o mesmo `clientMessageId`, a busca com `afterSeq` na lacuna do `seq` (só com interação dentro de `sessionInactivityTimeout`; senão, na próxima interação, [pesquisa, R5](research.md#r5-entrega-em-tempo-real-sem-perder-mensagem-confirmada)), ao reconectar e ao voltar ao primeiro plano (`AppState`), e a nova busca de `listConversations` nesses dois momentos, em apps/mobile/src/features/chat/useConversationMessages.js e apps/mobile/src/features/chat/useConversationPages.js
- [X] T064 [US3] Criar o hook `useRealtimeStatus` e o aviso de sem conexão na conversa e na lista (frames CHAT 24.09 e 24.10), e a mensagem não enviada com "tentar de novo" (frame CHAT 24.07), em apps/mobile/src/features/chat/useRealtimeStatus.js, apps/mobile/src/features/chat/components/MessageArea/index.jsx e apps/mobile/src/app/chat/index.jsx
- [X] T065 [US3] Acrescentar à rotina `chat-member-reconciliation` a limpeza dos tickets vencidos ([pesquisa, R12](research.md#r12-registro-das-conexões-na-memória-da-instância)), em services/chat-api/src/chat_api/application/member_reconciliation.py, com teste em services/chat-api/tests/integration/test_realtime_cleanup.py, que também confere que a instância fecha com `connection.closing` `expired` a conexão vencida
- [ ] T077 [P] [US3] Teste do envio automático (esclarecimento de 2026-12-09 da spec, FR-010): sem rede, a mensagem enviada aparece como "Esperando a internet" (cenário 3.2); ao reconectar com interação recente, a fila é enviada sozinha, na ordem, com o mesmo `clientMessageId`, sem duplicar, e aparece "Internet de volta. N mensagens enviadas." (cenário 3.3); sem interação dentro de `sessionInactivityTimeout`, nada é enviado até a próxima interação (cenário 3.6); recusa 4xx marca só aquela mensagem como não enviada; falha 5xx, de rede ou da renovação marca a mensagem e as seguintes como não enviadas, com "Tentar novamente" (cenário 3.5), em apps/mobile/src/features/chat/__tests__/offline-and-retry.test.js
- [ ] T078 [US3] Trocar, em `useConversationMessages`, a marca de não enviada do envio sem conexão pela fila "Esperando a internet" em memória (DEC-017 q4) e o envio automático ao reconectar, pela regra de interação de [R6](research.md#r6-vínculo-da-conexão-com-a-sessão-e-com-a-inatividade) ([pesquisa, R15](research.md#r15-aplicativo)); mostrar o estado "Esperando a internet" no balão, o aviso "Sem internet. As mensagens serão enviadas quando a internet voltar." (CHAT 24.09), o aviso "Internet de volta. N mensagens enviadas." (CHAT 24.10) e o rótulo "Não enviada · Tentar novamente" (CHAT 24.07), em apps/mobile/src/features/chat/useConversationMessages.js e apps/mobile/src/features/chat/components/MessageArea/index.jsx
- [ ] T076 [US3] Conferir as telas da história de usuário 3 com os frames do spec.md (CHAT 24.09, CHAT 24.10, CHAT 24.07) pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

**Ponto de verificação**: todas as histórias de usuário funcionam de forma independente

---

## Fase 6: Acabamento e assuntos transversais

**Objetivo**: metas medidas, contrato sincronizado com o código e documentação técnica em dia.

- [ ] T066 Medir no ambiente local o SC-001 (tempo entre o envio e a chegada ao outro aparelho, em pelo menos 20 envios) e o SC-004 (recuperação depois de 10 minutos sem conexão, com 20 mensagens no intervalo), e registrar os números na descrição do PR
- [ ] T067 Conferir nos logs do `chat-api` e do gateway local, depois dos testes de integração e do [quickstart.md](quickstart.md), que nenhum texto de mensagem, ticket, access token ou segredo aparece (princípio IV), com um teste que procura esses valores nos logs capturados em services/chat-api/tests/integration/test_no_sensitive_data_in_logs.py
- [X] T068 [P] Atualizar `x-sura-status` das quatro operações para `IMPLEMENTADO` em docs/04-contratos/openapi/chat.openapi.yaml e das três operações em docs/04-contratos/websocket/chat.asyncapi.yaml
- [X] T069 [P] Atualizar o README do `chat-api` (variáveis `CHAT_REALTIME_*`, como testar o tempo real pelo gateway local, e que a conexão do `LISTEN` precisa ser direta ao PostgreSQL, sem *pooler* em modo de transação, sem regras de negócio) em services/chat-api/README.md
- [X] T070 [P] Rodar as verificações da área alterada: `python -m ruff check services/chat-api/src services/chat-api/tests`, `python -m pytest services/chat-api`, e as verificações do aplicativo de apps/mobile/AGENTS.md
- [ ] T071 Validar o [quickstart.md](quickstart.md) de ponta a ponta, com os cenários manuais 1 a 16, e registrar o resultado e as verificações manuais dos frames na descrição do PR
- [X] T072 Listar na descrição do PR os documentos que citam os arquivos alterados (AGENTS.md, "Documentos", item 6), as dependências com a SPEC-023, a SPEC-025, a SPEC-026 e a SPEC-028 e o que a infraestrutura na nuvem precisa pelo ADR-043

---

## Dependências e ordem de execução

### Dependências entre fases

- **Preparação (Fase 1)**: começa por T001, sobre a SPEC-022 empilhada. T002 e T003, antes de qualquer código (constituição, princípio II), foram feitas no planejamento, em 2026-12-04
- **Base (Fase 2)**: depende da Preparação; BLOQUEIA todas as histórias de usuário
- **Histórias de usuário (Fases 3 a 5)**: todas dependem da Base
- **Acabamento (Fase 6)**: depende das três histórias

### Dependências entre histórias de usuário

- **História de usuário 1 (P1)**: começa depois da Base; não depende de outras histórias
- **História de usuário 2 (P1)**: começa depois da Base. T052 altera o caso de uso de T036, e T055 altera os arquivos de T044 e T046: no mesmo arquivo, faça depois da história 1. Os testes de T048 a T051 e T073 podem ser escritos em paralelo com a história 1
- **História de usuário 3 (P2)**: começa depois da Base. Os testes do servidor (T056 a T058) só dependem da Base e de T036 e T039; o aplicativo (T061 a T064) completa os arquivos de T043 e T044

### Dentro de cada história de usuário

- Os testes DEVEM ser escritos e FALHAR antes da implementação
- Domínio antes dos casos de uso, casos de uso antes das rotas
- Cliente e mock antes das telas
- História concluída antes de passar para a próxima prioridade

### Oportunidades de paralelismo

- Preparação: T004 a T008 em paralelo, depois de T001
- Base: T014 a T016, T018 a T021 e T022 a T024 em paralelo; T017 depois de T011 e T012
- História 1: T026 a T035 em paralelo; no servidor, T036 a T042, e no aplicativo, T043 a T047, em duas frentes paralelas
- História 2: T048 a T051 e T073 em paralelo
- História 3: T056 a T060 em paralelo
- Acabamento: T068 a T070 em paralelo

---

## Exemplo de paralelismo: história de usuário 1

```bash
# Rodar juntos os testes do servidor da história de usuário 1:
Tarefa: "Teste de contrato de sendMessage e listConversationMessages em services/chat-api/tests/contract/test_messages_contract.py"
Tarefa: "Teste de contrato dos eventos em services/chat-api/tests/contract/test_realtime_events_contract.py"
Tarefa: "Teste de integração da ordem em services/chat-api/tests/integration/test_message_ordering.py"
Tarefa: "Teste de integração da distribuição em services/chat-api/tests/integration/test_message_fanout.py"

# Duas frentes, servidor e aplicativo, sobre o contrato e os mocks:
Tarefa: "Caso de uso message_service em services/chat-api/src/chat_api/application/message_service.py"
Tarefa: "Cliente em tempo real em apps/mobile/src/services/chat/realtime/realtime-client.js"
```

---

## Estratégia de implementação

### MVP primeiro (histórias 1 e 2)

1. Concluir a Fase 1 (o contrato REST já está aplicado)
2. Concluir a Fase 2: Base (CRÍTICO, bloqueia todas as histórias)
3. Concluir a Fase 3: história 1, e validar no ambiente local com dois aparelhos
4. Concluir a Fase 4: história 2. Só com ela o envio respeita quem pode escrever; as duas formam o MVP
5. **PARAR E VALIDAR**: cenários 1 a 9 do quickstart

### Entrega incremental

1. Preparação + Base → base pronta
2. Histórias 1 e 2 → testar → demonstrar (MVP)
3. História 3 → testar sem rede e com reconexão → demonstrar
4. Acabamento → medir as metas → PR pronto para revisão do QA

## Observações

- Tarefas [P] = arquivos diferentes, sem dependências
- O rótulo [História] liga a tarefa à história de usuário, para rastreabilidade
- Confirme que os testes falham antes de implementar
- O commit de cada etapa é feito pelo gancho `sura.commit` (`/speckit-implement`)
- Não guarde nada do Chat no aparelho (DEC-017 q4), nem o texto das mensagens não enviadas
- Na revisão de 2026-12-04 (conexão terminada no `chat-api`, sem emulador nem rotas de integração), as tarefas T009 e T010 saíram e as tarefas T006, T007, T008, T019, T020, T027, T031, T037, T038, T040 e T042 mudaram. Os outros números não mudaram, para não quebrar referências
