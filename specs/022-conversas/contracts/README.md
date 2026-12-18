# Contratos da SPEC-022

Esta pasta não guarda contrato. O contrato oficial é o [Contrato OpenAPI de Chat](../../../docs/04-contratos/openapi/chat.openapi.yaml), criado nesta branch antes do código (constituição, princípio II). O contrato WebSocket do Chat fica para a SPEC-024.

## Contrato novo: Chat

| Operação | Rota | Quem chama |
| --- | --- | --- |
| `listConversations` | `GET /chat/conversations` | Aplicativo |
| `getConversation` | `GET /chat/conversations/{conversationId}` | Aplicativo |
| `openDirectConversation` | `POST /chat/direct-conversations` | Aplicativo |
| `createGroup` | `POST /chat/groups` | Aplicativo |
| `createChannel` | `POST /chat/channels` (`chat.channels.create`) | Aplicativo |
| `listConversationParticipants` | `GET /chat/conversations/{conversationId}/participants` | Aplicativo |
| `addConversationParticipants` | `POST /chat/conversations/{conversationId}/participants` | Aplicativo |
| `updateConversationParticipant` | `PATCH /chat/conversations/{conversationId}/participants/{userId}` | Aplicativo |
| `removeConversationParticipant` | `DELETE /chat/conversations/{conversationId}/participants/{userId}` | Aplicativo |
| `leaveConversation` | `POST /chat/conversations/{conversationId}/leave` | Aplicativo |
| `listConversationHistory` | `GET /chat/conversations/{conversationId}/history` | Aplicativo |
| `searchChatDirectory` | `GET /chat/directory` | Aplicativo |
| `syncChatMember` | `PUT /chat/members/{userId}` (Interno) | `users-api` |

Códigos novos: `CONVERSATION_NOT_FOUND` (404), `CONVERSATION_ACTION_NOT_ALLOWED`, `CONVERSATION_USER_UNAVAILABLE` e `CONVERSATION_OWNER_SUCCESSOR_REQUIRED` (409).

## Acréscimos em outros contratos

Só acréscimos, sem remover nem mudar rota ou campo existente.

| Contrato | Mudança |
| --- | --- |
| [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml) | Operações internas `listUserDirectory` (`GET /users/directory`) e `lookupUserDirectory` (`GET /users/directory/lookup`), consumidas pelo `chat`, e schema `UserDirectoryEntry` |
| [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) | Operações internas `lookupPropertiesByIds` (`GET /properties/lookup`) e `lookupJobTitlesByIds` (`GET /job-titles/lookup`), consumidas pelo `chat`, com o parâmetro `LookupIds` e os schemas `PropertyLookupItem` e `JobTitleLookupItem` |
| [Contrato OpenAPI de Arquivos](../../../docs/04-contratos/openapi/arquivos.openapi.yaml) | `chat` no `x-sura-consumidor` de `issueFileReadUrl` |
| [Contratos OpenAPI](../../../docs/04-contratos/openapi/README.md) | Contrato do Chat na tabela, códigos, permissões e responsabilidade do Chat |
| [`redocly.yaml`](../../../redocly.yaml) | Contrato do Chat registrado com o apelido `chat` |

## Decisões que acompanham o contrato

- [ADR-042 — Canais automáticos e participação nas conversas do Chat](../../../docs/02-arquitetura/adrs/ADR-042-canais-automaticos-e-participacao-no-chat.md), novo nesta branch: DEC-003, DEC-007 q2 e DEC-017 q2 e q3.
- [ADR-019 — Respostas e erros de autorização](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md), revisão de 2026-12-01: classe Chat no catálogo e o 404 para a conversa de que o colaborador não participa.

## Mocks

- O aplicativo usa o mock de cliente do Chat em `apps/mobile/src/services/mocks/` enquanto o `chat-api` não está implantado (ADR-021).
- O `users-api` chama `syncChatMember` no mock de dependência do Chat (Prism, gerado deste contrato), atrás do Toxiproxy, no ambiente local.
- O `chat-api` usa os mocks de Usuários, Estrutura Organizacional e Arquivos que já existem no Compose. O Prism passa a servir as operações novas assim que os contratos entram.
