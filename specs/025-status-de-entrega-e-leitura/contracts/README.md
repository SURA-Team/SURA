# Contratos da SPEC-025

Os contratos oficiais ficam em `docs/04-contratos/` (constituição, princípio II). Esta pasta só resume o que a spec muda neles. As alterações foram aplicadas nesta branch em 2026-12-10, junto com o plano e antes do código, e são todas acréscimos.

| Contrato | O que muda |
| --- | --- |
| [Contrato OpenAPI de Chat](../../../docs/04-contratos/openapi/chat.openapi.yaml) | Operação nova `getMessageInfo`; campos opcionais `Message.deliveryStatus` e `ConversationViewer.awaitingCounterpartAcceptance`; esquemas `MessageDeliveryStatus`, `MessageRecipient`, `MessageInfo` e `MessageInfoEnvelope`; parâmetro `MessageId`; resposta `ConversationOrMessageNotFound` com o código novo `MESSAGE_NOT_FOUND`; texto de `ConversationConflict`; descrições de `listConversations`, `getConversation`, `listConversationMessages`, `markConversationRead` e `sendMessage` |
| [Contrato WebSocket do Chat](../../../docs/04-contratos/websocket/chat.asyncapi.yaml) | Operação `receive` nova `receberConfirmacaoDeEntrega` (mensagem `confirmDelivery`); operação `send` nova `enviarRecibo` (evento `receipt.updated`, esquema `ReceiptUpdatedEvent`); parágrafo "Confirmação de entrega" da descrição |

O `info.version` dos dois contratos não foi trocado nesta branch: outras specs do Chat (023, 026 a 028 e 031) alteram os mesmos arquivos em paralelo, e quem fizer o merge ajusta a versão, como os cabeçalhos `Tasks` e `Origem da alteração`.

## Contrato OpenAPI de Chat

| Operação | Rota | Situação | Respostas |
| --- | --- | --- | --- |
| `getMessageInfo` | `GET /chat/conversations/{conversationId}/messages/{messageId}/info` | Nova, `APROVADO_NAO_IMPLEMENTADO` | 200 `MessageInfoEnvelope`; 401; 403 `PasswordChangeRequired`; 404 `ConversationOrMessageNotFound` (`CONVERSATION_NOT_FOUND` ou `MESSAGE_NOT_FOUND`); 409 `ConversationConflict` (`CONVERSATION_ACTION_NOT_ALLOWED`: outro autor ou canal); 503 |
| `listConversations`, `getConversation` | sem mudança de rota | Texto: entrega implícita até `lastSeq` | sem mudança |
| `listConversationMessages` | sem mudança de rota | `AJUSTE_APROVADO`: `deliveryStatus` nas mensagens do próprio colaborador e entrega implícita | sem mudança |
| `markConversationRead` | sem mudança de rota | `AJUSTE_APROVADO`: leitura das mensagens entre a marca anterior e a nova | sem mudança |
| `sendMessage` | sem mudança de rota | `AJUSTE_APROVADO`: `deliveryStatus: sent` e leitura pelo avanço da marca do autor | sem mudança |

Esquemas:

- `Message.deliveryStatus` — opcional, só para o autor, na conversa 1 pra 1 e no grupo ([pesquisa, R5](../research.md#r5-status-resumido-e-quem-conta)). O dono de `Message` é a SPEC-031 (T1); esta spec só acrescenta o campo opcional.
- `MessageDeliveryStatus` — `sent`, `delivered`, `read`.
- `MessageRecipient` — `profile` (`ChatProfile`), `deliveredAt`, `readAt`, `leftAt`, todos opcionais menos `profile`.
- `MessageInfo` — `messageId`, `conversationId`, `seq`, `deliveryStatus`, `recipients`.
- `ConversationViewer.awaitingCounterpartAcceptance` — opcional, só na conversa 1 pra 1: o colega ainda não aceitou, e quem enviou vê só "entregue" (CHAT 25.09; [pesquisa, R6](../research.md#r6-leitura-escondida-em-solicitações)). Preenchido com o `request_status` da SPEC-023, depois do merge do #160. A SPEC-023 também acrescenta campos a `ConversationViewer`: no merge, os dois acréscimos ficam.

DEC-085 q1 decidida como sim: `readCount` e `recipientsCount`, opcionais, em `Message` e nos itens de `receipt.updated`, só para o autor e só no grupo ([pesquisa, R10](../research.md#r10-dec-085-contagem-no-resumo-e-quem-ainda-não-recebeu); decisão D18 do [plano](../plan.md)).

## Contrato WebSocket do Chat

| Item | Direção | Conteúdo |
| --- | --- | --- |
| `confirmDelivery` | aparelho → servidor (`receive`) | `{ action: "confirmDelivery", messageId }`; sem resposta; inválida é ignorada ([pesquisa, R1](../research.md#r1-confirmação-de-entrega-pelo-websocket)) |
| `receipt.updated` | servidor → autor (`send`) | `conversationId`, `recipientId`, `items[]` (até 100) com `messageId`, `seq`, `deliveryStatus`, `deliveredAt`, `readAt` ([pesquisa, R7](../research.md#r7-evento-de-recibo-só-ao-autor)) |

O `deliveryStatus` dos itens referencia `MessageDeliveryStatus` do contrato OpenAPI, como o `message.created` referencia `Message`.

## Validação

- `npx --yes @redocly/cli@latest lint docs/04-contratos/openapi/chat.openapi.yaml`: válido em 2026-12-10.
- Os testes de contrato do `chat-api` (`tests/contract/test_contract_coverage.py` e `tests/contract/test_realtime_events_contract.py`) recebem as entradas novas nas tarefas do `tasks.md`.
