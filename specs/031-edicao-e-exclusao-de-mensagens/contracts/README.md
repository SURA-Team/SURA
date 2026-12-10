# Contratos da SPEC-031

Os contratos oficiais ficam em `docs/04-contratos/` (constituição, princípio II). Esta pasta só resume o que a spec muda neles. As alterações foram aplicadas nesta branch em 2026-12-10, antes do código, sobre a SPEC-024 empilhada, com o lint do Redocly sem erro no OpenAPI e o `asyncapi validate` sem erro no AsyncAPI.

| Contrato | Versão |
| --- | --- |
| [Contrato OpenAPI de Chat](../../../docs/04-contratos/openapi/chat.openapi.yaml) | 0.2.0 → 0.3.0 |
| [Contrato WebSocket do Chat](../../../docs/04-contratos/websocket/chat.asyncapi.yaml) | 0.1.0 → 0.2.0 |
| [README dos contratos OpenAPI](../../../docs/04-contratos/openapi/README.md) | Linha do Chat na tabela de permissões |

## Contrato OpenAPI de Chat

### Operações novas

| Operação | Rota | Permissão | Respostas |
| --- | --- | --- | --- |
| `editMessage` | `PATCH /chat/conversations/{conversationId}/messages/{messageId}` | Autor, até `editableUntil`, com `viewer.canPublish` | 200 `MessageEnvelope`; 400; 401; 403 `ForbiddenOrPasswordChangeRequired`; 404 `ConversationOrMessageNotFound`; 409 `ConversationConflict` (`MESSAGE_WINDOW_EXPIRED`, `CONVERSATION_ACTION_NOT_ALLOWED`); 503 |
| `deleteMessage` | `DELETE /chat/conversations/{conversationId}/messages/{messageId}` | Autor até `editableUntil`; em grupo e canal, dono ou `chat.messages.moderate`, a qualquer tempo | 200 `MessageEnvelope` (aviso); 401; 403; 404 `ConversationOrMessageNotFound`; 409; 503 |

### Esquemas

| Esquema | Mudança |
| --- | --- |
| `MessageKind` | Novo: `enum: [text]`. Outras specs acrescentam valores |
| `MessageDeletion` | Novo: `by` (`author` ou `moderation`) e `deletedAt` |
| `Message` | `kind` obrigatório; `body` deixa de ser obrigatório (presente em `kind: text` não excluída); novos `editedAt`, `deletion` e `editableUntil` (só para o autor). A excluída traz só `id`, `conversationId`, `seq`, `author`, `kind`, `createdAt`, `deletion` e, ao autor, `clientMessageId` |
| `MessagePreview` | `kind` obrigatório; `deletion` novo; `body` deixa de ser obrigatório (ausente na excluída) |
| `SendMessageInput` | `kind` opcional (padrão `text`); `body` sai da lista de obrigatórios do esquema e continua obrigatório em `kind: text`, no servidor |
| `EditMessageInput` | Novo: `body` |
| `ConversationViewer` | `canModerateMessages` (opcional no esquema, sempre enviado) |

### Parâmetros, respostas e cabeçalho

- Parâmetro `MessageId`.
- Resposta `ConversationOrMessageNotFound` (`CONVERSATION_NOT_FOUND` ou `MESSAGE_NOT_FOUND`).
- `ConversationConflict` ganha `MESSAGE_WINDOW_EXPIRED` e a explicação de `CONVERSATION_ACTION_NOT_ALLOWED` nas duas operações novas.
- `sendMessage`: descrição de `kind`; o exemplo 201 ganha `kind` e `editableUntil`.
- `listConversationMessages`: a mensagem excluída aparece como aviso, a editada com o texto atual.
- `info.description`: permissão `chat.messages.moderate`; `x-sura-adrs`: ADR-059.

## Contrato WebSocket do Chat

- Evento novo `message.updated` (`MessageUpdatedEvent`, operação `enviarMensagemAlterada`), com a `Message` completa, aos participantes vigentes que entraram até o envio da mensagem.
- Descrição: "Mensagem alterada" e a recuperação ao reconectar (página mais recente da conversa aberta).
- O exemplo de `message.created` ganha `kind`.
- `x-sura-adrs`: ADR-059.

## Compatibilidade

O aplicativo do Chat ainda não foi publicado nas lojas, por isso `kind` obrigatório na resposta e `body` opcional são de mão dupla (mapa do Chat, T1). Nenhum outro serviço consome as operações de mensagens. Para as outras specs do Chat: acrescentar valores a `kind` e campos opcionais a `Message`, `MessagePreview` e `SendMessageInput`, e usar `message.updated` para as mudanças que todos os participantes veem.
