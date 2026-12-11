# Contratos da SPEC-028

Os contratos oficiais ficam em `docs/04-contratos/` (constituição, princípio II). Esta pasta só resume o que a spec muda neles.

| Contrato | Situação nesta branch |
| --- | --- |
| [Contrato OpenAPI de Chat](../../../docs/04-contratos/openapi/chat.openapi.yaml) | Alterado em 2026-12-10, sobre a ponta da SPEC-024 trazida para esta branch, antes do código, com o lint do Redocly sem erro |
| [Contrato WebSocket do Chat](../../../docs/04-contratos/websocket/chat.asyncapi.yaml) | Alterado em 2026-12-10, validado com o AsyncAPI CLI sem erro |
| Contratos de outros serviços | Sem mudança. O nome do canal da propriedade vem de `lookupPropertiesByIds`, de Estrutura Organizacional, que já tem `chat` como consumidor. O identificador `tarefas` ainda não está em `ServiceIdentifier` do contrato de Autenticação e Acessos: entra no PR que cadastra o `tasks-api` como chamador (SPEC-035 ou SPEC-037), conforme o ADR-031 |

Todas as alterações são acréscimos: nenhuma rota, campo ou valor existente muda de forma incompatível. `info.version` fica em `0.2.0` no OpenAPI e `0.1.0` no AsyncAPI: as SPEC-025, 026 e 027 alteram os mesmos arquivos em paralelo, e quem fizer o último merge ajusta a versão (C3 do mapa de contrato do Chat).

## OpenAPI — cabeçalho e metadados

`atualizado_em`, `Tasks` (mais `SPEC-028`) e `Origem da alteração`; a tag `Notificações`; ADR-050 e ADR-060 em `x-sura-adrs`.

## OpenAPI — operações novas (`APROVADO_NAO_IMPLEMENTADO`)

| Operação | Rota | Uso |
| --- | --- | --- |
| `getChatUnreadSummary` | `GET /chat/unread-summary` | Total de não lidas do Chat, sem as silenciadas e sem Solicitações (CHAT 28.01) |
| `muteConversation` | `PUT /chat/conversations/{conversationId}/mute` | Silenciar por `eightHours`, `oneWeek` ou `always` (CHAT 28.05 e 28.06); 200 com `ConversationMute` |
| `unmuteConversation` | `DELETE /chat/conversations/{conversationId}/mute` | "Ativar avisos" (CHAT 28.07); 204 |
| `registerPushDevice` | `PUT /chat/push-device` | Registrar ou renovar o aparelho; 204; 409 com colaborador não ativo |
| `removePushDevice` | `POST /chat/push-device/remove` | Apagar o registro ao sair; 204 sempre |
| `sendPushNotification` | `POST /chat/push-notifications` (interna) | Envio de push pedido por outro serviço, abaixo |

### `sendPushNotification` — formato fechado para a SPEC-037

Tag `Interno`, `security: serviceToken`, `x-sura-consumidor: [tarefas]`. Nunca passa pelo gateway (ADR-031).

- **Entrada `PushNotificationInput`:** `notificationId` (UUID, obrigatório, chave de idempotência por serviço por 7 dias), `recipientUserId` (obrigatório), `kind` (obrigatório, `^[a-z][a-zA-Z]*\.[a-z][a-zA-Z]*$`, prefixo `tasks.` para `tarefas`), `title` (obrigatório, 1 a 100), `body` (opcional, 1 a 200), `target` (obrigatório: `screen` em camelCase e `params` com até 5 identificadores `^[A-Za-z0-9_-]{1,64}$`), `threadKey` (opcional, agrupa e substitui no celular) e `silent` (opcional, padrão falso).
- **Resposta 200 `PushNotificationResult`:** `notificationId`, `outcome` (`sent`, `noDevice`, `recipientUnavailable`), `devicesCount` e `repeated`.
- **Erros:** 400 `VALIDATION_ERROR` (inclusive prefixo de `kind` de outro serviço, `details.field: kind`), 401 `AUTH_ACCESS_TOKEN_FAILED` (`ServiceTokenFailed`), 403 `FORBIDDEN` (`ServiceNotAllowed`) e 503 `SERVICE_UNAVAILABLE` (fornecedor sem resposta, envio desligado no ambiente ou o mesmo `notificationId` em andamento). Nenhum código novo no ADR-019.
- **Conteúdo mínimo (ADR-060, item 6):** responsabilidade de quem chama em `title` e `body`; `target` só aceita identificadores. O silêncio das conversas do Chat não vale.

## OpenAPI — operações alteradas

| Operação | O que muda | `x-sura-status` |
| --- | --- | --- |
| `listConversations` | Descrição de `unreadCount` e `mute` nos itens | `IMPLEMENTADO` → `AJUSTE_APROVADO` |
| `markConversationRead` | Descrição: o avanço da marca gera `notificationState.updated` aos aparelhos do próprio colaborador | Sem mudança (o texto descreve o que a SPEC-028 acrescenta) |

`getConversation` ganha os mesmos campos pelo esquema `Conversation`, sem mudar a descrição da operação, que a SPEC-026 também altera.

## OpenAPI — esquemas

| Esquema | Mudança |
| --- | --- |
| `ConversationSummary` | `unreadCount` (int64, ≥ 0) e `mute` (`ConversationMute`, presente só com silêncio vigente), opcionais |
| `Conversation` | Os mesmos dois campos, opcionais |
| `MuteDuration`, `MuteConversationInput`, `ConversationMute` | Novos |
| `UnreadSummary` | Novo: `unreadTotal` |
| `PushPlatform`, `PushDeviceInput`, `PushDeviceRemovalInput` | Novos |
| `PushNotificationTarget`, `PushNotificationInput`, `PushNotificationResult` | Novos |

`Message`, `SendMessageInput` e `message.updated` não mudam (são da SPEC-031, T1 e T2 do mapa).

## AsyncAPI

| Item | Mudança |
| --- | --- |
| Mensagem `notificationStateUpdated` (`notificationState.updated`) | Nova: `conversationId`, `unreadCount`, `lastReadSeq`, `mute` (referência a `ConversationMute` do OpenAPI) e `unreadTotal` |
| Operação `avisarEstadoDeNotificacao` (`send`) | Nova: só às conexões do próprio colaborador, depois de `markConversationRead`, `muteConversation` e `unmuteConversation` |

## Formato do push enviado ao FCM e ao APNs (não é contrato do SURA)

Os dados do push são conferidos pelos testes de contrato desta spec (SC-002), com um JSON Schema próprio em `services/chat-api/tests/support/`:

| Campo | Push de mensagem | Push da operação interna |
| --- | --- | --- |
| Título e texto visíveis | Tabela de [R3](../research.md#r3-conteúdo-agrupamento-e-som) | `title` e `body` recebidos |
| `data.type` | `chat.message` | `kind` |
| Outros campos de `data` | `conversationId`, `seq` | `screen` e os `params` de `target` |
| Android `tag` e iOS `apns-collapse-id` | `chat:<conversationId>` ou `chat:<conversationId>:<seq>` | `threadKey`, ou o `notificationId` |
| iOS `thread-id` e grupo Android | `conversationId` | `threadKey`, se houver |
| Canal Android e som no iOS | `chat` com som, ou `chat-silent` sem som | Canal `general`; sem som com `silent` |

Nunca: texto da mensagem, nome de anexo, prévia de link, token de push ou qualquer campo além dos da tabela.
