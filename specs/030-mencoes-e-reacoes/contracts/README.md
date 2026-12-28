# Contratos: Menções, reações, citações, threads, figurinhas e criar tarefa pelo Chat

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](../plan.md)

Esta pasta só resume. **Os contratos oficiais ficam em `docs/04-contratos/` e já foram alterados nesta branch**, antes do código, só com acréscimos.

| Contrato oficial | Versão | O que muda |
| --- | --- | --- |
| [Contrato OpenAPI de Chat](../../../docs/04-contratos/openapi/chat.openapi.yaml) | `0.5.0` → `0.6.0` | Operações novas, esquemas novos e campos opcionais |
| [Contrato WebSocket do Chat](../../../docs/04-contratos/websocket/chat.asyncapi.yaml) | `0.3.0` → `0.4.0` | Evento `message.reactionsUpdated` |
| [Contrato OpenAPI de Gerenciamento de Tarefas](../../../docs/04-contratos/openapi/gerenciamento-de-tarefas.openapi.yaml) | `0.1.0` → `0.2.0` | Operação interna `getTaskSummary` |

## Contrato OpenAPI de Chat

**Operações novas** (todas `APROVADO_NAO_IMPLEMENTADO`):

| `operationId` | Rota | Para quê |
| --- | --- | --- |
| `setMessageReaction` | `PUT /chat/conversations/{conversationId}/messages/{messageId}/reaction` | Reagir ou trocar a reação |
| `removeMessageReaction` | `DELETE` na mesma rota | Retirar a própria reação |
| `listMessageReactions` | `GET .../messages/{messageId}/reactions` | Quem reagiu, por emoji (CHAT 30.04) |
| `listThreadMessages` | `GET .../messages/{messageId}/thread` | Abrir a thread (CHAT 30.12 a 30.14) |
| `getMessageReference` | `GET .../messages/{messageId}/reference` | Origem de tarefa: o link só abre para quem pode |
| `publishTaskNotice` | `POST /chat/conversations/{conversationId}/task-notices` | Aviso "Fulano criou a tarefa X" |

**Esquemas novos:** `StickerId`, `MessageSticker`, `MessageReactionSummary`, `MessageMentionInput`, `MessageMention`, `MessageReplyTo`, `MessageThread`, `MessageTaskNotice`, `ReactionPerson`, `MessageReactionList`, `SetReactionInput`, `ThreadPage`, `MessageReference` e `PublishTaskNoticeInput`.

**Esquemas alterados (campos opcionais e valores):**

- `MessageKind`: `text` ganha `sticker` e `taskCreated`.
- `Message`: `reactions`, `mentions`, `replyTo`, `threadRootId`, `thread`, `sticker` e `task`. Na mensagem excluída só `threadRootId` se soma à lista fechada.
- `SendMessageInput`: `stickerId`, `mentions`, `replyToMessageId` e `threadRootId`.
- `EditMessageInput`: `mentions`.

**Códigos de erro:** `MENTION_NOT_ALLOWED` (403), `KIND_NOT_EDITABLE` (409, o mesmo da SPEC-029) e `TASK_NOT_FOUND` (404, o mesmo do contrato de Tarefas). As regras de `@todos`, citação e thread estão em `sendMessage`; a de edição, em `editMessage`; o filtro da thread, em `listConversationMessages`.

**Compatibilidade:** só acréscimos. O aplicativo que não conhece `sticker` ou `taskCreated` mostra "mensagem não suportada nesta versão" (T1) e ignora os campos novos.

## Contrato WebSocket do Chat

`message.reactionsUpdated` (`conversationId`, `messageId`, `reactions` e `actor`), enviado aos participantes que podem ler a mensagem a cada reação, troca e retirada. A resposta em thread usa `message.created`; a contagem da thread chega pelo `message.updated` da mensagem de origem.

## Contrato OpenAPI de Gerenciamento de Tarefas

`getTaskSummary` (`GET /tasks/{taskId}/summary`), interna, com token de serviço (ADR-031) e `x-sura-consumidor: [chat]`: `id`, `title`, `createdById`, `createdAt` e `source`. O esquema `serviceToken` e as respostas `ServiceTokenFailed` e `ServiceNotAllowed` entram no contrato, como no do Chat.

## Mocks (ADR-021)

O mock de contrato do Chat e o do `tasks-api` (`infra/compose/mocks/`) são regenerados do contrato antes do código, para o aplicativo e o servidor andarem em paralelo.

## Conflitos esperados no merge

As SPEC-029 e SPEC-033 também levam o OpenAPI de Chat para `0.6.0` e acrescentam valores a `kind` (a 029) e linhas de origem no cabeçalho. O segundo merge refaz o número da versão, junta a lista de `MessageKind` e mantém uma só `KIND_NOT_EDITABLE` (C3 do mapa de contrato).
