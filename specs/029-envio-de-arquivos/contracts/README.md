# Contratos da SPEC-029

Os contratos oficiais ficam em `docs/04-contratos/` (constituição, princípio II). Esta pasta só resume o que a spec muda neles.

| Contrato | Situação nesta branch |
| --- | --- |
| [Contrato OpenAPI de Chat](../../../docs/04-contratos/openapi/chat.openapi.yaml) | Alterado em 2026-12-17, sobre a `dev` trazida para esta branch, antes do código, com o lint do Redocly sem erro |
| [Contrato OpenAPI de Arquivos](../../../docs/04-contratos/openapi/arquivos.openapi.yaml) | Alterado em 2026-12-17: um parâmetro, um consumidor a mais e uma operação interna nova, só acréscimos |
| [Contrato WebSocket do Chat](../../../docs/04-contratos/websocket/chat.asyncapi.yaml) | Sem mudança de estrutura: `message.created` e `message.updated` usam o esquema `Message`, que passa a levar `attachments` ([pesquisa, R7](../research.md#r7-o-que-os-anexos-mudam-nas-outras-specs-do-chat)) |

Todas as alterações são acréscimos: nenhuma rota, campo ou valor existente muda de forma incompatível. `info.version` do Chat vai de `0.5.0` para `0.6.0`; a SPEC-033 faz o mesmo no mesmo arquivo, e quem fizer o segundo merge ajusta a versão e a linha `Tasks` do cabeçalho (C3 do mapa de contrato do Chat).

## Contrato de Chat

| Item | O que muda | `x-sura-status` |
| --- | --- | --- |
| `MessageKind` | Valores `image`, `document` e `audio` | — |
| `Message` | `attachments` (opcional; ausente em `text` e na mensagem excluída) | — |
| `SendMessageInput` | `attachments` (obrigatório em `image`, `document` e `audio`, proibido em `text`); `body` passa a ser a legenda opcional em `image` | — |
| `MessageAttachment` (novo) | `id`, `type`, `status` (`verifying`, `available`, `rejected`), `contentType`, `sizeBytes`, `name` e `durationSeconds` opcionais | — |
| `SendMessageAttachmentInput` (novo) | `fileId` e `durationSeconds` (só áudio) | — |
| `getMessageAttachmentUrl` (nova) | `GET /chat/conversations/{conversationId}/messages/{messageId}/attachments/{attachmentId}/url`; 200 com `url` e `expiresAt`, 404 `MESSAGE_NOT_FOUND`, 409 `FILE_IN_QUARANTINE`, 503 | `APROVADO_NAO_IMPLEMENTADO` |
| `sendMessage` | 400 `VALIDATION_ERROR` em `attachments` para arquivo recusado; 503 sem o Serviço de Arquivos | `IMPLEMENTADO` (sem mudança de status até a implementação) |

Nenhum código de erro novo: o ADR-019 já tem `MESSAGE_NOT_FOUND`, `VALIDATION_ERROR`, `SERVICE_UNAVAILABLE` e `FILE_IN_QUARANTINE` (classe Arquivos, reaproveitada).

## Contrato de Arquivos

| Item | O que muda | `x-sura-status` |
| --- | --- | --- |
| `linkFile` | Parâmetro de consulta `authorUserId`, obrigatório só com `chatMessage` (ADR-054, item 11); `chat` em `x-sura-consumidor` | `IMPLEMENTADO` (o parâmetro é implementado pela SPEC-029) |
| `unlinkFile` | `chat` em `x-sura-consumidor` | `IMPLEMENTADO` |
| `getFileSummary` (nova, interna) | `GET /files/{fileId}/summary`, consumidor `chat`; devolve `id`, `name`, `purpose`, `contentType`, `sizeBytes`, `status`, `uploadedById` | `APROVADO_NAO_IMPLEMENTADO` |

## Para conferir ao implementar

- As operações novas passam a `IMPLEMENTADO` na tarefa de sincronia do contrato, no fim.
- Os testes de contrato conferem `sendMessage` com anexo, `getMessageAttachmentUrl` e as três operações de Arquivos contra os arquivos acima, com arquivos renomeados (SC-003).
