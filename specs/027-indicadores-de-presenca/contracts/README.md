# Contratos da SPEC-027

Os contratos oficiais ficam em `docs/04-contratos/` (constituição, princípio II). Esta pasta só resume o que a spec muda neles.

| Contrato | Situação nesta branch |
| --- | --- |
| [Contrato WebSocket do Chat](../../../docs/04-contratos/websocket/chat.asyncapi.yaml) | Alterado em 2026-12-10, antes do código. Só acréscimos |
| [Contrato OpenAPI de Chat](../../../docs/04-contratos/openapi/chat.openapi.yaml) | Sem mudança: a presença não entra nas respostas REST ([pesquisa, R5](../research.md#r5-assinatura-e-entrega-pelo-websocket)). Lint do Redocly sem erro em 2026-12-10 |
| [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml) | Sem mudança: o filtro usa `chatPermissions` de `lookupUserDirectory`, que a SPEC-023 já pôs no contrato |

## Contrato WebSocket do Chat — o que entrou

- **Cabeçalho:** `Tasks` com `SPEC-027`, `Origem da alteração`, `atualizado_em`; `info.version` `0.2.0`; `x-sura-adrs` com o ADR-045 e o ADR-050.
- **Descrição:** a conexão passa a levar do aparelho também a assinatura de presença; parágrafos novos "Segundo plano" e "Presença".
- **Mensagens novas no canal `tempoReal`:** `presenceSubscribe` (`presence.subscribe`) e `presenceUpdated` (`presence.updated`).
- **Operações novas**, com `x-sura-status: APROVADO_NAO_IMPLEMENTADO`:

  | Operação | Ação | Mensagem | Resposta |
  | --- | --- | --- | --- |
  | `receberAssinaturaDePresenca` | `receive` | `presence.subscribe` com `userIds` (até 100, sem repetição; vazia cancela) | `presence.updated` com o estado de todos os assinados |
  | `enviarPresenca` | `send` | `presence.updated` com `presences[]` de `{ userId, status }` | — |

- **Esquemas novos:** `PresenceStatus` (`online`, `away`, `hidden`), `PresenceSubscribeMessage` e `PresenceUpdatedEvent`.

Nada de `message.created`, `connection.closing`, `ping` nem `Message` muda. `message.updated` e os eventos das SPEC-025, 028, 031 e 034 não são desta spec.
