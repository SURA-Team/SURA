# Contratos da SPEC-028

Os contratos oficiais ficam em `docs/04-contratos/` (constituição, princípio II). Esta pasta só resume o que a spec muda neles.

## Já nesta branch (bloco A)

| Contrato | Acréscimo |
| --- | --- |
| [OpenAPI de Chat](../../../docs/04-contratos/openapi/chat.openapi.yaml), 0.7.0 | `getChatUnreadSummary`, `muteConversation`, `unmuteConversation`; `unreadCount` e `mute` em `ConversationSummary` e `Conversation`; `listConversations` em `AJUSTE_APROVADO` |
| [WebSocket do Chat](../../../docs/04-contratos/websocket/chat.asyncapi.yaml), 0.4.0 | Evento `notificationState.updated` |

Saíram deste plano, e nunca chegaram à `dev`: `registerPushDevice`, `removePushDevice` e `sendPushNotification`. O registro do aparelho e o envio são da SPEC-040.

## No bloco B, quando o contrato de Notificações chegar à branch

`docs/04-contratos/openapi/notificacoes.openapi.yaml`, só acréscimos:

| Onde | Acréscimo |
| --- | --- |
| `NotificationType` e tabela de tipos | `chat.message` (fora da central), `chat.mention`, `chat.everyoneMention`, `chat.request` |
| `NotificationScreen` | `conversation`, com `conversationId` em `NotificationTarget.params` |

| Tipo | `params` obrigatórios | `params` opcionais | Push lê | Agrupa por | Som |
| --- | --- | --- | --- | --- | --- |
| `chat.message` | `conversationType` | `conversationName` | os dois | conversa | só o primeiro |
| `chat.mention` | `conversationType` | `conversationName` | os dois | mensagem | sempre |
| `chat.everyoneMention` | `conversationType` | `conversationName` | os dois | mensagem | sempre |
| `chat.request` | — | — | — | mensagem | sempre |

Em todos, `actorId` é o autor, `itemId` é a conversa e `recipients[].pendingCount` vai só em `chat.message`. Textos em [pesquisa, R5](../research.md). O `ServiceIdentifier` `chat` já existe.

## Casos de teste por cenário

| Cenário | Onde |
| --- | --- |
| 1.1 a 1.4 | `chat-api` (integração) e aplicativo |
| 2.1, 2.2, 4.1, 4.2 | Unitário da decisão no `chat-api`; textos no `notifications-api` |
| 2.3, 2.4, 2.7 a 2.9 | Aplicativo |
| 2.5, 2.6 | SPEC-040 (cenários 1.5 e 1.3) |
| 3.1, 3.6, 3.7 | `chat-api` e aplicativo |
| 3.2 a 3.5 | Unitário e integração da decisão no `chat-api` |
