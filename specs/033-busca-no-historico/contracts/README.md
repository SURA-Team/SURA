# Contratos da SPEC-033

Os contratos oficiais ficam em `docs/04-contratos/` (constituição, princípio II). Esta pasta só resume o que a spec muda neles.

| Contrato | Situação nesta branch |
| --- | --- |
| [Contrato OpenAPI de Chat](../../../docs/04-contratos/openapi/chat.openapi.yaml) | Alterado em 2026-12-17, sobre a `dev` trazida para esta branch (SPEC-026 e SPEC-034 já com merge), antes do código |
| [Contrato WebSocket do Chat](../../../docs/04-contratos/websocket/chat.asyncapi.yaml) | Sem mudança ([pesquisa, R9](../research.md#r9-contrato-websocket)) |
| Contratos de outros serviços | Sem mudança. `lookupUserDirectory`, de Usuários, já tem o Chat como consumidor |

Todas as alterações são acréscimos: nenhuma rota, campo ou valor existente muda. `info.version` vai de `0.5.0` para `0.6.0`; quem fizer o merge depois de outra spec que altere o mesmo arquivo ajusta a versão (C3 do mapa de contrato do Chat).

## Cabeçalho

`Tasks` (mais `SPEC-033`), `Origem da alteração`, a descrição de `info` e a tag nova `Busca`. `atualizado_em` já era 2026-12-17.

## Operações novas

| Operação | Rota | O que faz | `x-sura-status` |
| --- | --- | --- | --- |
| `searchMessages` | `GET /chat/search/messages` | Busca mensagens nas conversas que a pessoa pode ler. Parâmetros: `q` (2 a 100), `senderId`, `createdFrom`, `createdTo`, `conversationId`, `categoryId`, `cursor`, `limit`. Resposta `MessageSearchPage`, sem `totalCount`. 400 sem `q` nem filtro; 404 `MESSAGE_CATEGORY_NOT_FOUND` | `APROVADO_NAO_IMPLEMENTADO` |
| `listSearchPeople` | `GET /chat/search/people` | As pessoas do filtro "Pessoa": quem estava nas conversas enquanto a pessoa podia lê-las. Parâmetros: `search` (2 a 100), `cursor`, `limit` | `APROVADO_NAO_IMPLEMENTADO` |

## Esquemas novos

| Esquema | O que é |
| --- | --- |
| `MessageSearchResult` | `message` (com `viewerMarks`), `conversation` (`SavedMessageConversation`), `excerpt` (até 160 caracteres, sem destaque) e `requestStatus` (`pending` ou `archived`, só em solicitação não aceita) |
| `MessageSearchPage` | `items` e `nextCursor` |

Os esquemas, parâmetros e respostas existentes são reaproveitados sem mudança: `Message`, `SavedMessageConversation`, `ChatProfile`, `Cursor`, `Limit`, `CategoryNotFound` e `ValidationError`. Nenhum código de erro novo: o ADR-019 não muda.

## Para conferir ao implementar

- `x-sura-status` das duas operações passa a `IMPLEMENTADO` na tarefa de sincronia do contrato (T-final do `tasks.md`).
- Os testes de contrato conferem as duas respostas contra este arquivo, com resultado de solicitação, página vazia e cursor.
