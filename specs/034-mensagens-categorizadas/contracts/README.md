# Contratos: Mensagens fixadas, favoritas e categorias

**Spec**: [../spec.md](../spec.md) | **Plano**: [../plan.md](../plan.md) | **Data**: 2026-12-10

Os contratos oficiais ficam em `docs/04-contratos/` e já foram alterados nesta branch, antes do código (constituição, princípio II). Esta pasta só resume o que mudou; ela não substitui os contratos.

## Contrato OpenAPI de Chat — 0.3.0

Arquivo: [`docs/04-contratos/openapi/chat.openapi.yaml`](../../../docs/04-contratos/openapi/chat.openapi.yaml). Todas as alterações são acréscimos. Lint: `npx --yes @redocly/cli@latest lint docs/04-contratos/openapi/chat.openapi.yaml`, sem erro.

| Operação | Rota | Respostas |
| --- | --- | --- |
| `pinMessage` | `PUT /chat/conversations/{conversationId}/messages/{messageId}/pin` | 200, 400, 401, 403, 404, 409, 503 |
| `unpinMessage` | `DELETE` na mesma rota | 204, 401, 403, 404, 409, 503 |
| `favoriteMessage` | `PUT /chat/conversations/{conversationId}/messages/{messageId}/favorite` | 204, 401, 403, 404, 409, 503 |
| `unfavoriteMessage` | `DELETE` na mesma rota | 204, 401, 403, 503 |
| `setMessageCategories` | `PUT /chat/conversations/{conversationId}/messages/{messageId}/categories` | 204, 400, 401, 403, 404, 409, 503 |
| `listFavoriteMessages` | `GET /chat/favorites` | 200, 400, 401, 403, 503 |
| `listMessageCategories` | `GET /chat/categories` | 200, 401, 403, 503 |
| `createMessageCategory` | `POST /chat/categories` | 201, 400, 401, 403, 409, 503 |
| `renameMessageCategory` | `PATCH /chat/categories/{categoryId}` | 200, 400, 401, 403, 404, 409, 503 |
| `deleteMessageCategory` | `DELETE /chat/categories/{categoryId}` | 204, 401, 403, 404, 503 |
| `listCategoryMessages` | `GET /chat/categories/{categoryId}/messages` | 200, 400, 401, 403, 404, 503 |

Esquemas novos: `PinDuration`, `PinMessageInput`, `PinnedMessage`, `PinnedMessagesEnvelope`, `MessageCategoryRef`, `MessageViewerMarks`, `MessageCategory`, `MessageCategoryEnvelope`, `MessageCategoryInput`, `SetMessageCategoriesInput`, `SavedMessageConversation`, `SavedMessage` e `SavedMessagePage`. Parâmetro novo: `CategoryId`. Respostas novas: `MessageOrCategoryNotFound`, `CategoryNotFound`, `CategoryConflict` e `PinConflict`. Tag nova: "Mensagens fixadas e salvas".

Campos opcionais novos em esquemas que já existem:

| Esquema | Campo | Dono do esquema |
| --- | --- | --- |
| `ConversationViewer` | `canPinMessages` | SPEC-022 (a 026 e a 031 também acrescentam campos) |
| `Conversation` | `pinnedMessages` (até 3) | SPEC-022 |
| `Message` | `viewerMarks` | SPEC-031 (T1). A 034 só acrescenta o campo opcional, que convive com `kind`, `editedAt`, `deletion` e `editableUntil` da 031 |

`ConversationSummary` não muda: nenhum frame da SPEC-034 mostra fixada, favorita ou categoria na lista de conversas.

Códigos novos: `PINNED_MESSAGES_LIMIT_REACHED`, `MESSAGE_CATEGORY_NAME_TAKEN`, `MESSAGE_CATEGORY_LIMIT_REACHED` (409) e `MESSAGE_CATEGORY_NOT_FOUND` (404), também na tabela de códigos do [README dos contratos OpenAPI](../../../docs/04-contratos/openapi/README.md).

**Repetidos da SPEC-031, com o mesmo texto:** o parâmetro `MessageId`, a resposta `ConversationOrMessageNotFound` e o código `MESSAGE_NOT_FOUND`. São da 031 e estão aqui para o contrato valer nesta branch; no merge, fica uma cópia só.

Permissão: nenhuma nova. `chat.channels.manage` passa a fixar e desafixar em qualquer canal, e o dono do canal manual também fixa (DEC-008 q2, T21, [ADR-063](../../../docs/02-arquitetura/adrs/ADR-063-moderacao-e-fixacao-de-mensagens-no-chat.md), PR #210); a descrição muda no contrato, no catálogo do README dos contratos e no `PERMISSION_DESCRIPTIONS` do `chat-api`.

## Contrato WebSocket do Chat — 0.2.0

Arquivo: [`docs/04-contratos/websocket/chat.asyncapi.yaml`](../../../docs/04-contratos/websocket/chat.asyncapi.yaml). Validado com `npx --yes @asyncapi/cli@latest validate`, sem erro.

| Evento | Operação | Destinatários |
| --- | --- | --- |
| `conversation.pinnedMessagesUpdated` | `enviarFixadasDaConversa` (`send`) | Participantes vigentes, cada um com as fixadas que pode ler |

Esquema novo: `PinnedMessagesUpdatedEvent`, que referencia `PinnedMessage` do contrato OpenAPI. Favoritas e categorias não têm evento ([pesquisa, R6](../research.md#r6-favoritas-e-categorias-sem-evento-entre-os-aparelhos)).

## Convivência no merge

| Spec | O que se encontra no arquivo | Como resolver |
| --- | --- | --- |
| 031 | Versões 0.3.0 e 0.2.0 nos dois arquivos; `MessageId`, `ConversationOrMessageNotFound`; `Message` e `ConversationViewer` | Quem entrar depois sobe a versão; fica uma cópia dos repetidos; `viewerMarks` entra ao lado dos campos da 031; os exemplos desta spec ganham `kind: text` |
| 026 | `ConversationViewer` (`joinedAt`, `lastReadSeq`, `leftAt`, `leftReason`); descrição de `listConversationMessages` | Os campos convivem; o parágrafo de `viewerMarks` fica no texto da operação |
| 023, 025, 027 a 033 | Mesmos arquivos | `git merge` da base; sem campo disputado com esta spec |
