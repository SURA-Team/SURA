# Contratos da SPEC-023

Esta pasta não guarda contrato. Os contratos oficiais foram alterados nesta branch, antes do código (constituição, princípio II), só com acréscimos:

- o [Contrato OpenAPI de Chat](../../../docs/04-contratos/openapi/chat.openapi.yaml), versão 0.2.0;
- o [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml).

As decisões estão no [ADR-045 — Perfil restrito e Solicitações no Chat](../../../docs/02-arquitetura/adrs/ADR-045-perfil-restrito-e-solicitacoes-no-chat.md) e na [pesquisa](../research.md).

## Chat: operações novas

Todas com `x-sura-status: APROVADO_NAO_IMPLEMENTADO`.

| Operação | Rota | Resposta de sucesso |
| --- | --- | --- |
| `listConversationRequests` | `GET /chat/conversation-requests` (`folder`, `search`, `propertyType`, `cursor`, `limit`) | 200, itens `ConversationRequest` |
| `getConversationRequestsSummary` | `GET /chat/conversation-requests/summary` | 200, `pendingCount` |
| `acceptConversationRequest` | `POST /chat/conversation-requests/{conversationId}/accept` | 204 |
| `archiveConversationRequest` | `POST /chat/conversation-requests/{conversationId}/archive` | 204 |
| `deleteConversationRequest` | `DELETE /chat/conversation-requests/{conversationId}` | 204 |
| `authorizeConversationContinuation` | `POST /chat/conversations/{conversationId}/continuation` (`chat.restrictedProfile.apply`) | 204 |

## Chat: operações alteradas

Passam de `IMPLEMENTADO` a `AJUSTE_APROVADO`.

| Operação | Mudança |
| --- | --- |
| `listConversations` | Deixa de trazer a conversa 1 pra 1 em estado `pending`, `archived` ou `deleted` para quem consulta |
| `getConversation` e `listConversations` | `viewer` ganha `requestStatus`, `publishRestriction` e `canAuthorizeContinuation`, opcionais |
| `openDirectConversation` | Cria a conversa em Solicitações para o colega; HTTP 403 `FORBIDDEN` para colega restrito sem a permissão e sem conversa existente |
| `createGroup`, `createChannel` e `addConversationParticipants` | HTTP 403 `FORBIDDEN` ao incluir pessoa restrita sem a permissão, em grupo e em canal manual (DEC-015 q4; DEC-121) |
| `searchChatDirectory` | Parâmetro `excludeRestricted` e campo `contactRestricted` em `ChatProfile` |

Esquemas novos: `PropertyType`, `RequestStatus` e `ConversationRequest`. A tag `Solicitações` é nova. O código `FORBIDDEN` com `details.requiredPermission` já existia (ADR-019); nenhum código de erro novo.

## Chat: depois do merge da SPEC-024

`sendMessage` só existe no contrato depois do merge da SPEC-024 ([pesquisa, R13](../research.md#r13-dependências-e-ordem-do-trabalho)). Quando ele chegar a esta branch, a primeira tarefa da implementação acrescenta à descrição dele, antes de qualquer código:

- HTTP 403 `FORBIDDEN`, com `details.requiredPermission: chat.restrictedProfiles.contact`, na conversa 1 pra 1 com pessoa restrita, sem a permissão e sem a autorização de continuação;
- os efeitos do envio sobre Solicitações: responder aceita; a mensagem do colega reabre a solicitação excluída; a mensagem de quem tem perfil restrito autoriza a continuação.

## Usuários: operações alteradas

Passam de `IMPLEMENTADO` a `AJUSTE_APROVADO`.

| Operação | Mudança |
| --- | --- |
| `listUserDirectory` e `lookupUserDirectory` | Campo opcional `chatPermissions` em `UserDirectoryEntry`: os códigos `chat.*` concedidos sem escopo, com a regra de `getUserAuthorization` |
| `listUserDirectory` | Parâmetro opcional `excludeChatPermission`, só com o prefixo `chat` |

## Outros documentos

- [Contratos OpenAPI](../../../docs/04-contratos/openapi/README.md): permissões do Chat, responsabilidade de Solicitações e link para esta spec.
- [ADR-007 — Modelo de autorização](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md): linha de revisão e a exceção do ADR-045.

## Mocks

- O aplicativo usa o mock de cliente do Chat em `apps/mobile/src/services/mocks/` (ADR-021), com as seis operações novas e os campos novos.
- O `chat-api` usa o mock de dependência de Usuários (Prism) do Compose, que passa a servir `chatPermissions` assim que o contrato entra.
