---

description: "Lista de tarefas da SPEC-034 — Mensagens fixadas, favoritas e categorias"
---

# Tarefas: Mensagens fixadas, favoritas e categorias

**Entrada**: documentos de desenho em `specs/034-mensagens-categorizadas/`

**Tarefa no Suricato**: SPEC-034. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Arquivos divididos com a SPEC-031**: o código desta spec fica em arquivos novos, e nos arquivos que a 031 também muda entra só a ligação, conforme o [plano](plan.md#arquivos-divididos-com-a-spec-031).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/README.md](contracts/README.md), o [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml) e o [Contrato WebSocket do Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml).

**Testes**: cada cenário de aceite do spec.md tem ao menos uma tarefa de teste automatizado, indicada entre parênteses (por exemplo, "cenário 2.3"), e os casos de borda também. O SC-003 tem verificação manual medida (T075), com o resultado na descrição do PR.

**Organização**: as tarefas são agrupadas por história de usuário (US1 a US3), na ordem de prioridade da spec. As três são independentes depois da Base.

**Marcas de espera**:

- **Espera o merge da 026 (#163)**: usa o `aroundSeq` (T6) ou a leitura por período (T7) da SPEC-026. O contrato já está definido; o código só entra depois do merge dela.
- **Espera o merge da 031 (#168)**: usa a exclusão, o `message.updated` ou as ações da mensagem da SPEC-031. É feita na branch que entrar por último entre a 031 e esta.
- **Espera o merge do #206**: aplica o ADR-059 no expurgo, que é da SPEC-026.
- **Espera o merge do #210**: aplica o ADR-063 (quem fixa e o alcance de `chat.channels.manage`). O PR desta spec só recebe merge depois do #210.
- **Ver D-034-3 ou D-034-4**: divergência com o ADR-019 revisto no #208, para o Tech Lead ([plano, pendências](plan.md#pendências-de-tela-e-escopo)). A tarefa segue a resposta.
- **Espera a UX/UI**: o estado não tem frame (pedido registrado na spec).

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (US1 a US3)

## Convenções de caminho

- **Chat**: código em `services/chat-api/src/chat_api/`; testes em `services/chat-api/tests/{unit,contract,integration}/`. A estrutura é a da SPEC-022 e da SPEC-024.
- **Aplicativo**: `apps/mobile/src/` (telas em `apps/mobile/src/app/chat/`).
- Rode tudo a partir da raiz do repositório.

## Dependências externas a esta lista

- **SPEC-024** (PR #161): `messages`, `seq`, `lock_conversation`, `listConversationMessages`, o aviso `chat_realtime`, a distribuição e o aplicativo da conversa. Empilhada nesta branch (ADR-039, item 3); o PR fica em rascunho até o merge dela.
- **SPEC-026** (PR #163), **SPEC-031** (PR #168), **ADR-059** (PR #206) e **ADR-063** (PR #210): ver as marcas de espera.
- **SPEC-023** (PR #160): só a ordem da migração (T3 do plano).
- **ADR-019** revisto (PR #208, com merge na `dev`) e **DEC-102** (decidida): nada a esperar.
- **Frames do Chat no Figma** (UX/UI): CHAT 34.01 a 34.18, ligados na tabela de telas da spec.

---

## Fase 1: Preparação (infraestrutura compartilhada)

**Objetivo**: a branch tem a base atualizada, o contrato alterado e a permissão descrita.

- [ ] T001 Trazer de novo `origin/feat/SPEC-024-mensagens-em-tempo-real` e `origin/dev` para esta branch, com `git merge`, e conferir que os testes do `chat-api` e do aplicativo passam (`python -m pytest services/chat-api` e `npm --prefix apps/mobile run test`) antes de começar
- [x] T002 Aplicar ao Contrato OpenAPI de Chat, ao Contrato WebSocket do Chat e ao README dos contratos tudo o que [contracts/README.md](contracts/README.md) descreve, com `x-sura-status: APROVADO_NAO_IMPLEMENTADO` nas operações e no evento novos, e validar com `npx --yes @redocly/cli@latest lint docs/04-contratos/openapi/chat.openapi.yaml` e `npx --yes @asyncapi/cli@latest validate docs/04-contratos/websocket/chat.asyncapi.yaml` (feito no planejamento, em 2026-12-10), em docs/04-contratos/openapi/chat.openapi.yaml, docs/04-contratos/websocket/chat.asyncapi.yaml e docs/04-contratos/openapi/README.md
- [x] T003 [P] Acrescentar à descrição de `chat.channels.manage` em `PERMISSION_DESCRIPTIONS` o "fixar e desafixar mensagens em qualquer canal" (DEC-008 q2, T21), com o teste do catálogo ajustado em services/chat-api/tests/unit/test_register_permission_catalog.py, em services/chat-api/src/chat_api/domain/permissions.py

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: tabelas, regras puras, portas, rotas registradas, erros e os clientes do aplicativo prontos para as três histórias.

**⚠️ CRÍTICO**: nenhuma história de usuário começa antes de esta fase terminar

- [x] T004 Criar a migração `20261210_chat034` (`down_revision` `20261202_chat002`, T3) com as quatro tabelas, as restrições e os índices de [data-model.md](data-model.md): `pinned_messages` (`message_id`, `conversation_id`, `pinned_by_user_id`, `duration`, `pinned_at`, `expires_at`), `favorite_messages` (`user_id`, `message_id`, `conversation_id`, `created_at`), `message_categories` (`id`, `owner_user_id`, `name`, `name_key`, `created_at`, `updated_at`) e `message_category_marks` (`category_id`, `message_id`, `owner_user_id`, `conversation_id`, `created_at`), todas as chaves para `messages.id` com `ON DELETE CASCADE`, em services/chat-api/alembic/versions/20261210_chat034_fixadas_favoritas_categorias.py
- [x] T005 [P] Acrescentar os quatro modelos ao fim do arquivo, com as mesmas colunas da T004, sem tocar no modelo `Message`, em services/chat-api/src/chat_api/infrastructure/database/models.py
- [x] T006 [P] Testes unitários das regras puras: `PinDuration`, `pin_expires_at` (24 horas, 7 dias, sem prazo em `always`), `normalize_category_name` e `category_name_key` (`strip`, 1 a 40 pontos de código, caractere de controle recusado, NFKC, espaços internos e `casefold`, acento conta) e os limites `MAX_PINNED_MESSAGES` e `MAX_CATEGORIES_PER_USER` (cenários 1.8, 3.5), em services/chat-api/tests/unit/test_saved_messages.py
- [x] T007 [P] Criar o domínio das marcações conforme [data-model.md](data-model.md#domínio--regras-puras) (`pinned_messages.duration`, `pinned_messages.expires_at`, `message_categories.name`, `message_categories.name_key`) e [pesquisa, R10](research.md#r10-categorias-nome-limite-e-ordem), sem banco nem HTTP (`can_pin_messages` e `pin_refusal` entram neste arquivo na T023), em services/chat-api/src/chat_api/domain/saved_messages.py
- [x] T008 Acrescentar as portas `PinnedMessageRepository`, `SavedMessageRepository` e `MarksReader` e o método `RealtimeNotifier.notify_pinned_messages(conversation_id, correlation_id)`, acrescentado depois dos existentes, com os repositórios no `UnitOfWork`, em services/chat-api/src/chat_api/application/ports/repositories.py, services/chat-api/src/chat_api/application/ports/realtime.py e services/chat-api/src/chat_api/infrastructure/postgres_unit_of_work.py
- [x] T009 Criar `readable_message(conversation_id, message_id, user_id)` num leitor próprio, fora do repositório de mensagens que a SPEC-031 muda: a mensagem da conversa, visível no período vigente pelo filtro da SPEC-024, ou nada ([pesquisa, R8](research.md#r8-quem-pode-favoritar-e-categorizar)); com teste de integração (inexistente, de outra conversa, anterior à entrada, visível), em services/chat-api/src/chat_api/infrastructure/postgres_message_reader.py e services/chat-api/tests/integration/test_readable_message.py
- [x] T010 [P] Acrescentar os erros de aplicação e o mapeamento HTTP de `MESSAGE_NOT_FOUND` (404, `MessageNotFoundError`, mesmo nome da SPEC-031 e texto do ADR-019 revisto no #208), `MESSAGE_CATEGORY_NOT_FOUND` (404), `PINNED_MESSAGES_LIMIT_REACHED`, `MESSAGE_CATEGORY_NAME_TAKEN` e `MESSAGE_CATEGORY_LIMIT_REACHED` (409), num bloco próprio ao fim dos dois arquivos, com teste do mapeamento, em services/chat-api/src/chat_api/application/errors.py, services/chat-api/src/chat_api/api/errors.py e services/chat-api/tests/unit/test_saved_message_errors.py
- [x] T011 Criar os esquemas Pydantic estritos (ADR-011, campo desconhecido recusado) de `PinMessageInput`, `MessageCategoryInput`, `SetMessageCategoriesInput` (sem repetidos, até 20) e das respostas `PinnedMessage`, `MessageViewerMarks`, `MessageCategory`, `SavedMessage`, `SavedMessagePage` e do evento `conversation.pinnedMessagesUpdated`, e o arquivo de rotas com o roteador registrado no `create_app` por uma linha, em services/chat-api/src/chat_api/api/schemas/saved_messages.py, services/chat-api/src/chat_api/api/routes/saved_messages.py e services/chat-api/src/chat_api/main.py
- [x] T012 Acrescentar as 11 operações, com método, caminho e códigos de resposta de [contracts/README.md](contracts/README.md), ao `EXPECTED` do teste de cobertura do contrato, num bloco próprio, em services/chat-api/tests/contract/test_contract_coverage.py
- [x] T013 [P] Criar a fachada `saved-messages-service` com as 11 operações, pela API e pelo mock de cliente (ADR-021), com o mesmo `selectServiceImplementation` e os formatos do contrato, e os testes do mock; no `chat-service.mock.js`, só o preenchimento de `viewer.canPinMessages` e `pinnedMessages` na conversa, por função do mock novo, em apps/mobile/src/services/chat/saved-messages-service.js, apps/mobile/src/services/chat/saved-messages-service.api.js, apps/mobile/src/services/chat/saved-messages-service.mock.js, apps/mobile/src/services/chat/chat-service.mock.js, apps/mobile/src/services/chat/chat-types.js e apps/mobile/src/features/chat/__tests__/saved-messages-service.test.js
- [x] T014 [P] Tratar `conversation.pinnedMessagesUpdated` no cliente em tempo real e no mock da conexão com uma entrada só no despacho, entregando a lista a quem assinou pelo `conversationId` (o tratamento fica em `usePinnedMessages`, T033), com teste, em apps/mobile/src/services/chat/realtime/realtime-client.js, apps/mobile/src/services/chat/realtime/realtime-client.mock.js e apps/mobile/src/services/chat/realtime/__tests__/realtime-client.test.js
- [ ] T015 [P] Criar o menu de ações da mensagem no toque longo, como lista de seções que cada história preenche (N15), com as seções desta spec em `saved-sections.jsx`, ligado ao balão da conversa só pelo toque longo, com teste de abrir e fechar, em apps/mobile/src/features/chat/components/MessageActions/index.jsx, apps/mobile/src/features/chat/components/MessageActions/saved-sections.jsx, apps/mobile/src/features/chat/components/MessageBubble/index.jsx e apps/mobile/src/features/chat/__tests__/message-actions.test.js

**Ponto de verificação**: base pronta; as histórias de usuário já podem começar em paralelo

---

## Fase 3: História de usuário 1 - Fixar mensagens importantes no grupo ou canal (Prioridade: P1) 🎯 MVP

**Objetivo**: quem responde pela conversa fixa até 3 mensagens, por 24 horas, 7 dias ou sempre, e todos os participantes as veem no topo.

**Teste independente**: o dono de um grupo fixa uma mensagem e todos os participantes a veem no topo; um participante comum tenta fixar e é recusado.

### Testes da história de usuário 1

- [ ] T016 [P] [US1] Testes unitários de `can_pin_messages` e `pin_refusal`: dono e membro do grupo, canal geral, da propriedade e manual com e sem `chat.channels.manage`, conversa 1 pra 1, conversa só leitura (cenários 1.1, 1.2, 1.3, 1.6), em services/chat-api/tests/unit/test_can_pin_messages.py
- [ ] T017 [P] [US1] Teste de contrato de `pinMessage` e `unpinMessage`: 200 com a lista, nova fixação que troca o tempo sem ocupar vaga, 403 com `requiredPermission: chat.channels.manage`, 409 `CONVERSATION_ACTION_NOT_ALLOWED` para membro do grupo, 409 `PINNED_MESSAGES_LIMIT_REACHED` na quarta, 404 `CONVERSATION_NOT_FOUND` e `MESSAGE_NOT_FOUND`, 204 ao desafixar, também sem fixação, e 400 com `duration` inválido (cenários 1.1, 1.2, 1.3, 1.5, 1.6, 1.7, 1.8), em services/chat-api/tests/contract/test_pinned_messages_contract.py
- [ ] T018 [P] [US1] Teste de contrato de `getConversation` e `listConversations` com `viewer.canPinMessages` e `pinnedMessages` (vazia sem fixadas, ordem por `pinnedAt`, `expiresAt` ausente em `always`), com o tipo da conversa para o estado vazio (cenários 1.1, 1.9), em services/chat-api/tests/contract/test_conversation_pins_contract.py
- [ ] T019 [P] [US1] Teste de integração do limite: duas fixações concorrentes com 2 vigentes deixam passar só uma; a fixada vencida não conta e é apagada na próxima fixação; fixar de novo não ocupa vaga (cenário 1.7, N2), em services/chat-api/tests/integration/test_pinned_messages_limit.py
- [ ] T020 [P] [US1] Teste de integração do vencimento pelo relógio do banco: fixada com `oneDay` e `sevenDays` some de `getConversation` quando `expires_at` passa (ajustado por SQL no teste), sem rotina e sem evento; `always` não vence (cenário 1.8), em services/chat-api/tests/integration/test_pinned_messages_expiry.py
- [ ] T021 [P] [US1] Teste de integração de quem vê: o participante que entrou depois da mensagem fixada não a recebe em `pinnedMessages` nem no evento, e o limite de 3 conta a fixada mesmo assim (N3, DEC-017 q3); o dono do grupo sai e as fixadas continuam, e o novo dono as desafixa (caso de borda), em services/chat-api/tests/integration/test_pinned_messages_visibility.py
- [ ] T022 [P] [US1] Teste de integração do aviso `pinnedMessages`: enviado só depois do commit, não enviado no 409 nem no desafixar sem mudança, e distribuído com a lista filtrada por destinatário; o evento enviado é conferido contra o AsyncAPI (cenários 1.1, 1.5), em services/chat-api/tests/integration/test_pinned_messages_fanout.py e services/chat-api/tests/contract/test_realtime_events_contract.py

### Implementação da história de usuário 1

- [ ] T023 [US1] Implementar `can_pin_messages`, `PinRefusal` e `pin_refusal` no domínio das marcações e, em `conversation.py`, só o campo `can_pin_messages` em `ConversationViewer` e a chamada em `build_viewer`, pela T21 e pelo ADR-063 ([pesquisa, R2](research.md#r2-quem-fixa-e-o-que-é-recusado)); **o código espera o merge do #210**, em services/chat-api/src/chat_api/domain/saved_messages.py e services/chat-api/src/chat_api/domain/conversation.py
- [ ] T024 [US1] **Espera o merge do #210.** Acrescentar o dono do canal manual (`role = owner`) a `can_pin_messages` (ADR-063, item 4; D-034-1 resolvida), com o caso no teste T016, em services/chat-api/src/chat_api/domain/saved_messages.py
- [ ] T025 [US1] Implementar o repositório das fixadas: vigentes da conversa (`pinned_messages.expires_at` de [data-model.md](data-model.md#pinned_messages--mensagem-fixada-nova)), apagar as vencidas da conversa, contar, gravar ou trocar o tempo (`pinned_messages.duration`, `pinned_messages.pinned_at`, `pinned_messages.pinned_by_user_id`) e apagar, em services/chat-api/src/chat_api/infrastructure/postgres_pinned_message_repository.py
- [ ] T026 [US1] Acrescentar o aviso `pinnedMessages` (`conversationId`, `correlationId`) ao `pg_notify` e ao despacho do `LISTEN`, em services/chat-api/src/chat_api/infrastructure/realtime/postgres_notifier.py
- [ ] T027 [US1] Implementar `pin_message`, `unpin_message` e `pinned_messages_for(viewer)`, com o autor de cada mensagem resolvido pelo cache de perfis da SPEC-022: participação vigente, `pin_refusal`, `readable_message`, trava da conversa, limite de 3, gravação, aviso só com mudança e log JSON com correlação, sem texto ([pesquisa, R3](research.md#r3-prazo-da-fixada-conferido-na-consulta-e-limite-de-3) e [R4](research.md#r4-quem-vê-cada-fixada)), em services/chat-api/src/chat_api/application/pinned_message_service.py
- [ ] T028 [US1] Tratar o aviso `pinnedMessages` na distribuição: participantes vigentes com conexão aberta na instância, lista montada por destinatário e evento `conversation.pinnedMessagesUpdated` ([pesquisa, R5](research.md#r5-evento-conversationpinnedmessagesupdated-t2)), num módulo próprio, com só uma entrada no despacho de `message_fanout.py`, em services/chat-api/src/chat_api/application/pinned_fanout.py e services/chat-api/src/chat_api/application/message_fanout.py
- [ ] T029 [US1] Acrescentar `canPinMessages` ao `viewer` da lista e do detalhe e `pinnedMessages` ao detalhe, só para quem participa hoje, com uma chamada a `pinned_messages_for(viewer)` em `conversation_queries.py`, em services/chat-api/src/chat_api/application/conversation_queries.py e services/chat-api/src/chat_api/api/schemas/conversations.py
- [ ] T030 [US1] Implementar as rotas `PUT` e `DELETE /chat/conversations/{conversationId}/messages/{messageId}/pin`, em services/chat-api/src/chat_api/api/routes/saved_messages.py

### Aplicativo da história de usuário 1

- [ ] T031 [P] [US1] Testes do aplicativo: "Fixar no topo" ausente sem `canPinMessages`, com a nota do CHAT 34.02 (cenário 1.3); escolha do tempo (CHAT 34.03, cenário 1.8); aviso do limite com "Ver mensagens fixadas" (CHAT 34.04, cenário 1.7); faixa "Fixada · 1 de 3" (cenários 1.1, 1.2, 1.6); lista com "Desafixar" (cenário 1.5); evento troca a lista; fixada sai do topo em `expiresAt` (cenário 1.8); textos do vazio por tipo (cenário 1.9), em apps/mobile/src/features/chat/__tests__/pinned-messages.test.js
- [ ] T032 [P] [US1] Criar o modelo da tela: texto do vazio por tipo de conversa (cenário 1.9), rótulo do prazo ("Até 07/12", "Sempre", "Até amanhã, 09:20") a partir de `expiresAt`, em apps/mobile/src/features/chat/saved-messages-model.js
- [ ] T033 [US1] Criar `usePinnedMessages`: lista de `getConversation`, troca pelo evento, saída no `expiresAt` com temporizador, recarga ao reconectar, em apps/mobile/src/features/chat/usePinnedMessages.js
- [ ] T034 [US1] Criar a faixa do topo (CHAT 34.05), a folha do tempo (CHAT 34.03) e o aviso do limite (CHAT 34.04), e as entradas "Fixar no topo" e "Desafixar" nas seções desta spec do menu de ações, com só a ligação da faixa na tela da conversa, em apps/mobile/src/features/chat/components/PinnedBanner/index.jsx, apps/mobile/src/features/chat/components/PinDurationSheet/index.jsx, apps/mobile/src/features/chat/components/MessageActions/saved-sections.jsx e apps/mobile/src/app/chat/[id]/index.jsx
- [ ] T035 [US1] Criar a lista de fixadas, preenchida e vazia (CHAT 34.06 e 34.07), com "Desafixar" para quem pode, em apps/mobile/src/app/chat/[id]/pinned.jsx
- [ ] T036 [US1] **Espera o merge da 026 (#163).** Tocar na faixa ou num item da lista abre a conversa em volta da mensagem (`aroundSeq` = `seq` da fixada, T6), com teste do salto e da mensagem que não vier na janela (cenário 1.4, SC-001), em apps/mobile/src/features/chat/useConversationMessages.js e apps/mobile/src/features/chat/__tests__/pinned-messages.test.js
- [ ] T037 [US1] Conferência com o Figma: abrir pelo MCP do Figma os frames CHAT 34.01 a 34.07 antes de escrever as telas e conferir cada tela pronta contra eles antes de pedir a revisão; registrar o resultado, tela por tela, na descrição do PR

**Ponto de verificação**: a história 1 funciona e é testável sozinha

---

## Fase 4: História de usuário 2 - Favoritar mensagens para mim (Prioridade: P2)

**Objetivo**: o colaborador marca mensagens como favoritas, de forma pessoal, e as vê numa lista de todas as conversas.

**Teste independente**: favoritar mensagens em duas conversas e conferir a lista de favoritas; conferir que outro participante não vê a marcação.

### Testes da história de usuário 2

- [ ] T038 [P] [US2] Teste de contrato de `favoriteMessage`, `unfavoriteMessage` e `listFavoriteMessages`: 204 ao favoritar e de novo, 404 `CONVERSATION_NOT_FOUND` e `MESSAGE_NOT_FOUND`, 204 ao tirar, inclusive sem marcação, página com `message.viewerMarks`, `conversation`, `nextCursor` e `totalCount` (cenários 2.1, 2.4), em services/chat-api/tests/contract/test_favorite_messages_contract.py
- [ ] T039 [P] [US2] Teste de contrato do isolamento: com a favorita de A, as respostas a B (`listConversationMessages`, `listFavoriteMessages`) não trazem a marcação de A, e nenhum evento sai (cenário 2.2, SC-002), em services/chat-api/tests/contract/test_saved_messages_isolation_contract.py
- [ ] T040 [P] [US2] Teste de contrato de `listConversationMessages` com `viewerMarks` em cada mensagem e sem `viewerMarks` em `sendMessage` e no `message.created` (N5), num arquivo próprio, fora do teste de mensagens que a SPEC-031 muda, em services/chat-api/tests/contract/test_viewer_marks_contract.py
- [ ] T041 [P] [US2] Teste de integração da lista: ordem pela data da mensagem com desempate pelo `id`, cursor estável, `totalCount`, e a favorita some quando a mensagem é apagada do banco (`CASCADE`, simulando o expurgo) (cenários 2.1, 2.4), em services/chat-api/tests/integration/test_favorite_messages.py
- [ ] T042 [P] [US2] Teste de integração da favorita de um grupo de que o colaborador saiu: continua em `listFavoriteMessages`, com a conversa e a mensagem, sem nova conferência de leitura (cenário 2.5). Abrir a conversa daquele período é da leitura de quem saiu da SPEC-026 (T051 e T072), em services/chat-api/tests/integration/test_favorite_after_leaving.py

### Implementação da história de usuário 2

- [ ] T043 [US2] Implementar no repositório pessoal as favoritas (`favorite_messages.user_id`, `favorite_messages.message_id`, `favorite_messages.conversation_id`, `favorite_messages.created_at` de [data-model.md](data-model.md#favorite_messages--favorita-nova)) e o `MarksReader` para os ids de uma página, em services/chat-api/src/chat_api/infrastructure/postgres_saved_message_repository.py
- [ ] T044 [US2] Implementar `favorite_message`, `unfavorite_message` e `list_favorite_messages`, com `readable_message`, os rótulos das conversas e os perfis resolvidos em lote (como a lista de conversas) e log sem texto ([pesquisa, R8](research.md#r8-quem-pode-favoritar-e-categorizar) e [R15](research.md#r15-desempenho-sc-003)), em services/chat-api/src/chat_api/application/saved_message_service.py
- [ ] T045 [US2] Acrescentar `viewerMarks` às mensagens de `listConversationMessages` por `attach_viewer_marks`, que usa o `MarksReader` sobre a página já montada, sem alterar `present_message`; em `message_service.py`, só a chamada; em `schemas/messages.py`, só o campo opcional, em services/chat-api/src/chat_api/application/viewer_marks.py, services/chat-api/src/chat_api/application/message_service.py e services/chat-api/src/chat_api/api/schemas/messages.py
- [ ] T046 [US2] Implementar as rotas `PUT` e `DELETE /chat/conversations/{conversationId}/messages/{messageId}/favorite` e `GET /chat/favorites`, em services/chat-api/src/chat_api/api/routes/saved_messages.py

### Aplicativo da história de usuário 2

- [ ] T047 [P] [US2] Testes do aplicativo: "Favoritar" e "Desfavoritar" pelo `viewerMarks` (cenários 2.1, 2.4); "Mensagens salvas" na aba Favoritas carregando, vazia e preenchida, com "3 favoritas · de todas as conversas" e os chips de categoria (CHAT 34.08 a 34.10); sem conexão, listas visíveis e marcar desabilitado (CHAT 34.18), em apps/mobile/src/features/chat/__tests__/favorite-messages.test.js
- [ ] T048 [US2] Criar `useSavedMessages` (favoritas e, depois, mensagens da categoria, por cursor) e o item das listas, em apps/mobile/src/features/chat/useSavedMessages.js e apps/mobile/src/features/chat/components/SavedMessageRow/index.jsx
- [ ] T049 [US2] Criar a tela "Mensagens salvas" com a aba Favoritas, carregando, vazia, preenchida e sem conexão (CHAT 34.08 a 34.10 e 34.18), em apps/mobile/src/app/chat/saved/index.jsx
- [ ] T050 [US2] Acrescentar "Favoritar" e "Desfavoritar" às seções desta spec do menu de ações, desabilitados sem conexão, com o `viewerMarks` atualizado na resposta por uma função pura de `saved-messages-model.js`, aplicada pela troca por `id` da SPEC-031 se ela já tiver entrado, ou por um `patchMessage(id, patch)` mínimo em `useConversationMessages.js`, em apps/mobile/src/features/chat/components/MessageActions/saved-sections.jsx, apps/mobile/src/features/chat/saved-messages-model.js e apps/mobile/src/features/chat/useConversationMessages.js
- [ ] T051 [US2] **Espera o merge da 026 (#163).** Tocar numa favorita abre a conversa em volta da mensagem (`aroundSeq`, T6), com teste (cenário 2.3), em apps/mobile/src/app/chat/saved/index.jsx e apps/mobile/src/features/chat/__tests__/favorite-messages.test.js
- [ ] T052 [US2] **Espera o merge da 026 (#163). Ver D-034-3.** Trocar `readable_message` pela leitura por período da SPEC-026 (faixas `joined_seq`/`left_seq`, T7), para favoritar e categorizar em conversa de que a pessoa saiu, com o teste de segurança por período (nunca participou, período encerrado, dois períodos, depois da saída) (FR-005, cenário 2.5); se a D-034-3 seguir a recomendação, a tarefa só confirma que quem saiu recebe 404 `CONVERSATION_NOT_FOUND` ao favoritar e categorizar e que a favorita feita continua na lista, em services/chat-api/src/chat_api/infrastructure/postgres_message_reader.py e services/chat-api/tests/integration/test_readable_message.py
- [ ] T053 [US2] Criar a entrada para "Mensagens salvas" num ícone no cabeçalho da lista de conversas do Chat (DEC-102 q1, decidida em 2026-12-11), com teste de navegação; o que o frame não desenhar vai ao PR como pedido à UX/UI, em apps/mobile/src/app/chat/index.jsx e apps/mobile/src/features/chat/__tests__/favorite-messages.test.js
- [ ] T054 [US2] Conferência com o Figma: abrir pelo MCP do Figma os frames CHAT 34.08 a 34.10 e 34.18, e a entrada da DEC-102 q1, antes de escrever as telas e conferir cada tela pronta contra eles antes de pedir a revisão; registrar o resultado, tela por tela, na descrição do PR

**Ponto de verificação**: as histórias 1 e 2 funcionam sozinhas

---

## Fase 5: História de usuário 3 - Categorias personalizadas (Prioridade: P3)

**Objetivo**: o colaborador cria até 20 categorias pessoais, marca mensagens com elas e vê cada categoria numa lista.

**Teste independente**: criar a categoria "Escalas", marcar duas mensagens de conversas diferentes e conferir a lista da categoria (o filtro na busca é testado na SPEC-033).

### Testes da história de usuário 3

- [ ] T055 [P] [US3] Teste de contrato das categorias: `createMessageCategory` 201, 400 com nome vazio ou acima de 40, 409 `MESSAGE_CATEGORY_NAME_TAKEN` com outra caixa, 409 `MESSAGE_CATEGORY_LIMIT_REACHED` na 21ª; `renameMessageCategory` 200 e mensagens com o nome novo; `deleteMessageCategory` 204; `listMessageCategories` com `messagesCount` e `maxCategories`; `setMessageCategories` 204, 400 com repetido, 404 `MESSAGE_CATEGORY_NOT_FOUND`; `listCategoryMessages` com `totalCount` (cenários 3.1 a 3.6), em services/chat-api/tests/contract/test_message_categories_contract.py
- [ ] T056 [P] [US3] Teste de integração: 20 criações concorrentes mais uma deixam 20; nome repetido pela `name_key`; renomear para o mesmo nome; `setMessageCategories` substitui o conjunto; excluir a categoria tira as marcações e não apaga mensagens (cenários 3.2, 3.3, 3.4, 3.5, 3.6), em services/chat-api/tests/integration/test_message_categories.py
- [ ] T057 [P] [US3] Estender o teste de isolamento: B não lista, não renomeia, não exclui e não usa a categoria de A (404 igual ao da inexistente), e não vê as marcações de A em `viewerMarks` (cenário 3.1, SC-002), em services/chat-api/tests/contract/test_saved_messages_isolation_contract.py

### Implementação da história de usuário 3

- [ ] T058 [US3] Implementar no repositório pessoal as categorias e as marcações (`message_categories.*` e `message_category_marks.*` de [data-model.md](data-model.md#message_categories--categoria-pessoal-nova)), com `pg_advisory_xact_lock` da pessoa na criação e a contagem por categoria, em services/chat-api/src/chat_api/infrastructure/postgres_saved_message_repository.py
- [ ] T059 [US3] Implementar `list_categories`, `create_category`, `rename_category`, `delete_category`, `set_message_categories` e `list_category_messages`, com `readable_message` e log sem o nome da categoria ([pesquisa, R10](research.md#r10-categorias-nome-limite-e-ordem) e [R11](research.md#r11-o-que-a-spec-033-consome)), em services/chat-api/src/chat_api/application/saved_message_service.py
- [ ] T060 [US3] Implementar as rotas de `/chat/categories`, `/chat/categories/{categoryId}`, `/chat/categories/{categoryId}/messages` e `PUT .../messages/{messageId}/categories`, em services/chat-api/src/chat_api/api/routes/saved_messages.py

### Aplicativo da história de usuário 3

- [ ] T061 [P] [US3] Testes do aplicativo: aba Categorias vazia e preenchida com "4 de 20 categorias" (cenário 3.1); nova categoria e nome repetido (CHAT 34.13, cenário 3.5); excluir com confirmação (CHAT 34.14, cenário 3.4); categorizar com várias e "Salvar" (CHAT 34.15, cenário 3.2); lista da categoria preenchida e vazia (CHAT 34.16 e 34.17), em apps/mobile/src/features/chat/__tests__/message-categories.test.js
- [ ] T062 [US3] Criar `useMessageCategories` e a folha de nome da categoria (criar), em apps/mobile/src/features/chat/useMessageCategories.js e apps/mobile/src/features/chat/components/CategoryNameSheet/index.jsx
- [ ] T063 [US3] Criar a aba Categorias, a confirmação de excluir e a lista da categoria (CHAT 34.11, 34.12, 34.14, 34.16, 34.17), em apps/mobile/src/app/chat/saved/index.jsx e apps/mobile/src/app/chat/saved/categories/[categoryId].jsx
- [ ] T064 [US3] Criar a folha de categorizar (CHAT 34.15), com "Nova categoria", e a entrada "Categorizar" nas seções desta spec do menu de ações, em apps/mobile/src/features/chat/components/CategorizeSheet/index.jsx e apps/mobile/src/features/chat/components/MessageActions/saved-sections.jsx
- [ ] T065 [US3] **Espera a UX/UI.** Renomear uma categoria (cenário 3.3), sem frame, com teste em apps/mobile/src/features/chat/__tests__/message-categories.test.js, em apps/mobile/src/features/chat/components/CategoryNameSheet/index.jsx
- [ ] T066 [US3] **Espera a UX/UI.** Aviso da recusa da 21ª categoria (cenário 3.6), sem frame, com teste em apps/mobile/src/features/chat/__tests__/message-categories.test.js, em apps/mobile/src/features/chat/components/CategoryNameSheet/index.jsx
- [ ] T067 [US3] Conferência com o Figma: abrir pelo MCP do Figma os frames CHAT 34.11 a 34.17 antes de escrever as telas e conferir cada tela pronta contra eles antes de pedir a revisão; registrar o resultado, tela por tela, na descrição do PR

**Ponto de verificação**: as três histórias funcionam sozinhas

---

## Fase 6: Integração com as specs sem merge

**Objetivo**: os casos de borda que dependem da 031 e do expurgo.

- [ ] T068 **Espera o merge da 031 (#168). Ver D-034-4.** Na transação de `deleteMessage` da SPEC-031, apagar as linhas de `pinned_messages`, `favorite_messages` e `message_category_marks` da mensagem e enviar o aviso `pinnedMessages` se ela estava fixada; filtrar `messages.deleted_at IS NULL` nas leituras desta spec; recusar fixar, favoritar e categorizar mensagem excluída com o código que a D-034-4 indicar (hoje no contrato, 409 `CONVERSATION_ACTION_NOT_ALLOWED`; recomendação, 404 `MESSAGE_NOT_FOUND`, do ADR-019) ([pesquisa, R9](research.md#r9-mensagem-excluída-editada-e-expurgada)); com teste de integração (apagada pelo autor e removida pela moderação saem das três listas de todos e liberam a vaga da fixada) (caso de borda, FR-006), em services/chat-api/src/chat_api/application/message_change_service.py, services/chat-api/src/chat_api/application/pinned_message_service.py e services/chat-api/tests/integration/test_saved_messages_on_delete.py
- [ ] T069 **Espera o merge da 031 (#168).** Mensagem editada continua fixada, favorita e categorizada com o texto novo: teste de integração no servidor e, no aplicativo, a fixada trocada pelo `id` no `message.updated`, mantendo o `viewerMarks` conhecido (caso de borda), em services/chat-api/tests/integration/test_saved_messages_on_edit.py, apps/mobile/src/features/chat/usePinnedMessages.js e apps/mobile/src/features/chat/__tests__/pinned-messages.test.js
- [ ] T070 **Espera o merge da 031 (#168).** Juntar as entradas desta spec e as da SPEC-031 num só `MessageActions` (N15), ligando `saved-sections.jsx` à lista de seções, com os testes das duas passando, em apps/mobile/src/features/chat/components/MessageActions/index.jsx
- [ ] T071 **Espera o merge do #206 e o da 026 (#163).** Teste de integração do expurgo da SPEC-026: a mensagem vencida sai com a fixação, a favorita e as marcações, pelo `CASCADE` (ADR-059, item 3; caso de borda "apagada pelo prazo de 5 anos"), em services/chat-api/tests/integration/test_message_purge_saved_entries.py
- [ ] T072 **Espera o merge da 026 (#163).** Com a leitura por quem saiu da SPEC-026 (D3 dela), conferir que `getConversation` para quem não participa mais traz `canPinMessages` falso e `pinnedMessages` ausente (N3), e que `pinMessage` e `unpinMessage` continuam respondendo 404 a essa pessoa, com teste de contrato, em services/chat-api/src/chat_api/application/conversation_queries.py e services/chat-api/tests/contract/test_conversation_pins_contract.py

---

## Fase 7: Acabamento e assuntos transversais

**Objetivo**: logs, documentação técnica, situação do contrato e medição.

- [ ] T073 Estender a busca de dados sensíveis nos logs (criada pela SPEC-024; se ainda não existir, criá-la aqui) às operações desta spec: nenhum nome de categoria nem texto de mensagem nos logs capturados (princípio IV), em services/chat-api/tests/integration/test_no_sensitive_data_in_logs.py
- [ ] T074 [P] Documentar as operações novas e o evento na documentação técnica, em services/chat-api/README.md e apps/mobile/docs/api-contract.md
- [ ] T075 Rodar o [quickstart.md](quickstart.md) no ambiente local e medir o SC-003 (p95 de `listFavoriteMessages` com 500 favoritas e o tempo até a lista aparecer no aplicativo), com o resultado e a conferência dos cenários manuais na descrição do PR
- [ ] T076 Trocar `x-sura-status` das 11 operações e da operação `enviarFixadasDaConversa` para `IMPLEMENTADO` quando os testes de contrato passarem, em docs/04-contratos/openapi/chat.openapi.yaml e docs/04-contratos/websocket/chat.asyncapi.yaml
- [ ] T077 Rodar as verificações da área alterada (`python -m ruff check services/chat-api/src services/chat-api/tests`, `python -m pytest services/chat-api`, `npm --prefix apps/mobile run lint`, `npm --prefix apps/mobile run test`) antes de pedir a revisão

O filtro por categoria na busca (FR-007) é da SPEC-033, que consome a forma estável do [plano](plan.md#o-que-a-spec-033-pode-consumir); não há tarefa dele aqui.

---

## Dependências e ordem de execução

### Dependências entre fases

- **Preparação (Fase 1)**: sem dependências.
- **Base (Fase 2)**: depende da Preparação; bloqueia as histórias.
- **Histórias 1, 2 e 3 (Fases 3 a 5)**: dependem só da Base; podem seguir em paralelo, exceto as tarefas que editam o mesmo arquivo (`saved_messages.py` das rotas e do domínio, `postgres_saved_message_repository.py`, `saved_message_service.py`, `MessageActions/saved-sections.jsx`, `saved/index.jsx`), que seguem a ordem dos números.
- **Integração (Fase 6)**: depende das histórias e dos merges marcados.
- **Acabamento (Fase 7)**: depende das histórias.

### Dependências externas por tarefa

- **Espera o merge da 026 (#163)**: T036, T051, T052, T071 e T072.
- **Espera o merge da 031 (#168)**: T068, T069 e T070.
- **Espera o merge do #206**: T071.
- **Espera o merge do #210**: T023 e T024 (o código; os testes podem ser escritos antes) e o merge do PR.
- **Ver D-034-3**: T052. **Ver D-034-4**: T068.
- **Espera a UX/UI**: T065 e T066.

### Dentro de cada história

- Os testes são escritos antes e falham antes da implementação.
- Domínio antes do repositório, repositório antes do caso de uso, caso de uso antes da rota.
- O aplicativo usa o mock (T013) e não espera o `chat-api`.

### Oportunidades de paralelismo

- T005, T006, T007 e T010; T013, T014 e T015.
- Os testes marcados [P] de cada história.
- O aplicativo de cada história em paralelo com o `chat-api` da mesma história.

---

## Exemplo de paralelismo: história de usuário 1

```bash
# Testes da história 1, juntos:
Tarefa: "T016 Testes unitários de can_pin_messages em services/chat-api/tests/unit/test_can_pin_messages.py"
Tarefa: "T017 Teste de contrato de pinMessage e unpinMessage em services/chat-api/tests/contract/test_pinned_messages_contract.py"
Tarefa: "T019 Teste de integração do limite em services/chat-api/tests/integration/test_pinned_messages_limit.py"
Tarefa: "T031 Testes do aplicativo em apps/mobile/src/features/chat/__tests__/pinned-messages.test.js"
```

---

## Estratégia de implementação

### MVP primeiro

1. Fases 1 e 2.
2. Fase 3: fixadas. Validar sozinha: o salto (T036) entra quando a 026 tiver merge; até lá, a faixa e a lista funcionam sem ele.

### Entrega incremental

1. Base → fixadas → favoritas → categorias → integração → acabamento.
2. O PR fica em rascunho até o merge do #161 (SPEC-024); passa a pronto para revisão quando a implementação termina. As tarefas que esperam outra spec, uma decisão ou a UX/UI e ainda estiverem pendentes ficam anotadas no PR.

## Observações

- Cenários de aceite e onde são testados: 1.1 (T017, T018, T022, T031), 1.2 (T016, T017, T031), 1.3 (T016, T017, T031), 1.4 (T036), 1.5 (T017, T022, T031), 1.6 (T016, T017, T031), 1.7 (T017, T019, T031), 1.8 (T006, T017, T020, T031), 1.9 (T018, T031), 2.1 (T038, T041, T047), 2.2 (T039), 2.3 (T051), 2.4 (T038, T041, T047), 2.5 (T042, T052), 3.1 (T055, T057, T061), 3.2 (T055, T056, T061), 3.3 (T055, T056, T065), 3.4 (T055, T056, T061), 3.5 (T006, T055, T056, T061), 3.6 (T055, T056, T066).
- Casos de borda: apagada pelo autor ou pela moderação (T068), editada (T069), prazo de 5 anos (T041 pelo `CASCADE`, T071 pela rotina), dono do grupo que sai (T021).
- SC-001 (T036), SC-002 (T039, T057), SC-003 (medição manual em T075).
