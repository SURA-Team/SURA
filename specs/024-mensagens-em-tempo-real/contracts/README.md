# Contratos da SPEC-024

Os contratos oficiais ficam em `docs/04-contratos/` (constituição, princípio II). Esta pasta só resume o que a spec muda neles.

| Contrato | Situação nesta branch |
| --- | --- |
| [Contrato WebSocket do Chat](../../../docs/04-contratos/websocket/chat.asyncapi.yaml) | Novo, escrito nesta etapa |
| [Contrato OpenAPI de Chat](../../../docs/04-contratos/openapi/chat.openapi.yaml) | Nasce na SPEC-022 (PR #159). As alterações abaixo entram nele na primeira tarefa do `tasks.md`, depois do merge da SPEC-022 e da `dev` nesta branch, antes do código ([pesquisa, R14](../research.md#r14-dependência-da-spec-022-e-ordem-do-trabalho)) |

Todas as alterações no contrato REST são acréscimos: nenhuma rota ou campo da SPEC-022 muda de forma incompatível.

## Contrato OpenAPI de Chat — o que entra

### Cabeçalho

- `Tasks`: acrescentar `SPEC-024`; `Origem da alteração`: mensagens, ticket da conexão em tempo real e rotas de integração do API Gateway.
- `info.version`: `0.2.0`.
- `info.description`: trocar "As mensagens, o envio em tempo real e o contrato WebSocket ficam para a SPEC-024" por um apontamento ao contrato WebSocket do Chat (`docs/04-contratos/websocket/chat.asyncapi.yaml`).
- `x-sura-adrs`: acrescentar `ADR-043 — Conexão em tempo real do Chat`.
- Tag nova `Mensagens`.

### Operações novas

| Operação | Rota | Tag | Permissão | Respostas |
| --- | --- | --- | --- | --- |
| `sendMessage` | `POST /chat/conversations/{conversationId}/messages` | Mensagens | Participação vigente e `viewer.canPublish`; no canal geral, `chat.generalChannel.publish` | 201 `MessageEnvelope` (gravada agora); 200 `MessageEnvelope` (mesmo `clientMessageId`, já gravada); 400 `ValidationError`; 401; 403 `ForbiddenOrPasswordChangeRequired`; 404 `ConversationNotFound`; 409 `ConversationConflict` (`CONVERSATION_ACTION_NOT_ALLOWED` ou `MESSAGE_CLIENT_ID_CONFLICT`); 503 |
| `listConversationMessages` | `GET /chat/conversations/{conversationId}/messages` | Mensagens | Participação vigente | 200 `{ items: Message[], hasMore }`; 400; 401; 403 `PasswordChangeRequired`; 404; 503 |
| `markConversationRead` | `POST /chat/conversations/{conversationId}/read` | Mensagens | Participação vigente | 204; 400; 401; 403 `PasswordChangeRequired`; 404; 503 |
| `createRealtimeTicket` | `POST /chat/realtime/tickets` | Mensagens | Só autenticação | 201 `{ ticket, url, expiresAt, connectionExpiresAt }`; 401; 403 `PasswordChangeRequired`; 409 `CONVERSATION_ACTION_NOT_ALLOWED` (colaborador não ativo no Chat); 503 |
| `openRealtimeConnection` | `POST /chat/realtime/connections/{connectionId}` | Interno | `x-sura-consumidor: [api-gateway]`; cabeçalho `X-Sura-Realtime-Gateway-Secret` fora de `local` e `test` | 204; 401 `AUTH_ACCESS_TOKEN_FAILED` (ticket inválido, vencido ou usado, ou segredo ausente); 400 |
| `closeRealtimeConnection` | `DELETE /chat/realtime/connections/{connectionId}` | Interno | Igual à anterior | 204 (também quando a conexão já não existe) |

Detalhes:

- **`sendMessage`** — corpo `SendMessageInput` `{ clientMessageId: uuid, body: string }`, `additionalProperties: false`. `body` de 1 a 4.000 caracteres, contados por ponto de código, não só espaços em branco, sem caracteres de controle além de quebra de linha e tabulação ([pesquisa, R10](../research.md#r10-validação-do-texto)). A descrição cita a regra de quem escreve (`ConversationViewer.canPublish`), que na conversa 1 pra 1 confere a situação do colega no Serviço de Usuários na hora do envio, com 503 se ele não responder ([R11](../research.md#r11-quem-envia-a-mesma-regra-de-viewercanpublish)), a idempotência por `clientMessageId` ([R4](../research.md#r4-uma-gravação-por-mensagem-clientmessageid)) e que o evento `message.created` do contrato WebSocket é enviado depois da gravação.
- **`listConversationMessages`** — parâmetros `afterSeq` (inteiro, opcional, mínimo 0) e `limit` (1 a 100, padrão 50). Sem `afterSeq`, devolve as `limit` mensagens mais recentes; com `afterSeq`, as primeiras `limit` depois dele. Sempre em ordem crescente de `seq`. `hasMore` diz se há mais depois da última devolvida (com `afterSeq`) ou antes da primeira (sem `afterSeq`). Só mensagens do período de participação vigente, a partir do `joinedAt` (DEC-017 q3). A leitura das conversas de que a pessoa saiu e a carga das mais antigas ao rolar ficam com a SPEC-026, que acrescenta `beforeSeq`.
- **`markConversationRead`** — corpo `{ lastReadSeq: integer }`. O aplicativo chama ao abrir a conversa e, para mensagens que chegam com ela aberta, só se houve interação dentro da janela de inatividade da sessão ([R9](../research.md#r9-indicação-de-não-lida-na-lista)). Só avança; valor menor que o gravado responde 204 sem mudança; valor maior que o `last_seq` da conversa é limitado a ele.
- **`createRealtimeTicket`** — sem corpo. `ticket` é opaco, vale 60 segundos e um uso. `url` é o endereço completo da conexão, com o ticket. `connectionExpiresAt` é o `exp` do access token usado no pedido; nele a conexão vence, e o aparelho reconecta depois de renovar o token pelo fluxo do ADR-005 ([R6](../research.md#r6-vínculo-da-conexão-com-a-sessão-e-com-a-inatividade) e [R7](../research.md#r7-autenticação-da-conexão-ticket-de-uso-único)). A resposta tem `Cache-Control: no-store`.
- **`openRealtimeConnection`** — corpo `{ ticket: string }`, mapeado pelo API Gateway a partir da *query string* do `$connect`. Em `x-sura-consumidor`, `api-gateway` não é um serviço com token do ADR-031: as duas rotas de integração são conferidas pelo segredo do item 6 do ADR-043, e a descrição delas diz isso. As duas rotas de integração nunca ficam expostas no API Gateway como REST público (ADR-031 e ADR-043).

### Esquemas novos

- `Message`: `id`, `conversationId`, `seq` (int64, mínimo 1), `author` (`ChatProfile`), `body`, `createdAt` (date-time) obrigatórios; `clientMessageId` (uuid) só para o autor. `additionalProperties: false`.
- `MessagePreview`: `id`, `seq`, `authorId`, `authorName`, `body` (até 200 pontos de código, cortado pelo servidor), `createdAt`.
- `MessageEnvelope`: `{ success: true, data: Message }`.
- `SendMessageInput`, `MarkReadInput`, `RealtimeTicket`, `RealtimeConnectionInput`.

### Esquemas alterados

- `ConversationSummary` e `Conversation`: campos opcionais novos `lastMessage` (`MessagePreview`, ausente sem mensagens), `lastSeq` (int64) e `hasUnread` (boolean, verdadeiro quando há mensagem de outro autor com `seq` acima do último visto, [R9](../research.md#r9-indicação-de-não-lida-na-lista)).
- `ConversationViewer.canPublish`: a descrição troca "O envio é da SPEC-024" por "Aplicada no servidor por `sendMessage`".
- `ConversationConflict`: acrescentar `MESSAGE_CLIENT_ID_CONFLICT` ao `enum` de `code`.
- `listConversations`: a descrição da conversa 1 pra 1 troca "(SPEC-024)" por "(`sendMessage`)".
- `syncChatMember`: a descrição acrescenta que `status: inactive` fecha as conexões em tempo real do colaborador (FR-008).

## Outros arquivos do acervo

- `docs/04-contratos/openapi/README.md`: a seção "Pastas relacionadas" passa a apontar o contrato WebSocket do Chat, no lugar de "ainda não criado" (alterado nesta etapa).
- `redocly.yaml`: sem mudança; o contrato WebSocket é AsyncAPI e não passa pelo Redocly. A validação dele é o teste de contrato do `chat-api` ([plano](../plan.md#contratos-e-decisões-do-acervo)).
