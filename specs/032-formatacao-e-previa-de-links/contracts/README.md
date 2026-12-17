# Contratos da SPEC-032

Os contratos oficiais ficam em `docs/04-contratos/` (constituição, princípio II). Esta pasta só resume o que a spec muda neles.

| Contrato | Situação nesta branch |
| --- | --- |
| [Contrato OpenAPI de Chat](../../../docs/04-contratos/openapi/chat.openapi.yaml) | Alterado em 2026-12-10, antes do código, sobre a forma da SPEC-024 empilhada nesta branch; lint do Redocly sem erro. Versão 0.3.0; 0.4.0 no merge da SPEC-031 na branch |
| [Contrato WebSocket do Chat](../../../docs/04-contratos/websocket/chat.asyncapi.yaml) | Sem mudança: `message.created` usa o esquema `Message` do contrato REST e passa a levar `linkPreview` sozinho. O `message.updated` é da SPEC-031 |
| [README dos contratos OpenAPI](../../../docs/04-contratos/openapi/README.md) | Sem mudança: não há permissão nova |

Todas as alterações são acréscimos: nenhuma rota ou campo da SPEC-022 e da SPEC-024 muda de forma incompatível.

## Contrato OpenAPI de Chat — o que entrou

### Cabeçalho

- `Tasks`: `SPEC-032`; `Origem da alteração`: formatação e prévia de links.
- `info.version`: `0.3.0`, e `0.4.0` depois do merge da SPEC-031 (junção abaixo); `info.description`: a formatação e a prévia, com o ADR-051.
- `x-sura-adrs`: `ADR-051 — Prévia de links no Chat`.

### Operações novas

| Operação | Rota | Tag | Permissão | Respostas |
| --- | --- | --- | --- | --- |
| `createLinkPreview` | `POST /chat/link-previews` | Mensagens | Só autenticação e colaborador ativo no Chat | 200 `{ status, url, preview?, expiresAt? }`; 400 (`url`); 401; 403 `PasswordChangeRequired`; 409 `CONVERSATION_ACTION_NOT_ALLOWED`; 503 |
| `getLinkPreviewImage` | `GET /chat/link-previews/{linkPreviewId}/image` | Mensagens | Pendente: quem pediu. Da mensagem: participante vigente que entrou até o envio | 200 `image/jpeg` com `Cache-Control: private, max-age=600` e `X-Content-Type-Options: nosniff`; 401; 403 `PasswordChangeRequired`; 404 `LINK_PREVIEW_NOT_FOUND`; 503 |

### Operação alterada

- `sendMessage`: descrição da marcação e da prévia; `linkPreviewId` opcional no corpo; 400 também no campo `linkPreviewId`; exemplos com marcação e com prévia.

### Esquemas

| Esquema | Mudança |
| --- | --- |
| `Message` | `linkPreview` (`LinkPreview`), opcional; descrição de `body` com o dialeto da marcação |
| `MessagePreview` | Descrição de `body`: sem marcação, cortado depois da limpeza |
| `SendMessageInput` | `linkPreviewId` (UUID), opcional |
| `LinkPreview` | Novo: `id`, `url`, `hasImage` obrigatórios; `title`, `description`, `siteName` opcionais |
| `LinkPreviewInput` | Novo: `url` |
| `LinkPreviewResult` | Novo: `status` (`ready`, `unavailable`), `url`, `preview`, `expiresAt` |

Parâmetro novo `LinkPreviewId`; resposta nova `LinkPreviewNotFound`.

## Junção com a SPEC-031 (PR #168)

A SPEC-031 é dona de `Message` e `SendMessageInput` e, na branch dela, acrescenta `kind`, `deletion`, `editedAt`, `editableUntil`, `EditMessageInput`, `editMessage`, `deleteMessage` e o `message.updated`, e tira `body` dos obrigatórios. No merge das duas:

- as propriedades de `Message` e `SendMessageInput` se somam; o `required` fica o da SPEC-031;
- `linkPreview` fica fora da lista fechada da mensagem excluída, como a descrição de `Message` da SPEC-031 já diz ("prévia de link");
- `MessagePreview.body` junta as duas descrições: sem marcação (032) e ausente na excluída (031);
- o cabeçalho junta as duas "Origem da alteração", e a versão sobe para a seguinte à que entrou antes;
- depois do merge do #168, esta spec acrescenta `linkPreviewId` (opcional, aceita `null`) a `EditMessageInput`, antes do código da edição ([pesquisa, R10](../research.md#r10-edição-e-exclusão-spec-031)).
