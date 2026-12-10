# Contratos da SPEC-026

Os contratos oficiais ficam em `docs/04-contratos/` (constituição, princípio II). Esta pasta só resume o que a spec muda neles.

| Contrato | Situação nesta branch |
| --- | --- |
| [Contrato OpenAPI de Chat](../../../docs/04-contratos/openapi/chat.openapi.yaml) | Alterado em 2026-12-10, sobre a ponta da SPEC-024 trazida para esta branch, antes do código, com o lint do Redocly sem erro |
| [Contrato WebSocket do Chat](../../../docs/04-contratos/websocket/chat.asyncapi.yaml) | Sem mudança ([pesquisa, R9](../research.md#r9-contrato-websocket)) |
| Contratos de outros serviços | Sem mudança. O passo da reconciliação usa `lookupPropertiesByIds`, de Estrutura Organizacional, que já tem `chat` como consumidor |

Todas as alterações são acréscimos: nenhuma rota, campo ou valor existente muda de forma incompatível. `info.version` fica em `0.2.0`: as SPEC-025, 027 e 028 alteram o mesmo arquivo em paralelo, e quem fizer o último merge ajusta a versão (C3 do mapa de contrato do Chat).

## Cabeçalho

`atualizado_em`, `Tasks` (mais `SPEC-026`) e `Origem da alteração`.

## Operações alteradas

| Operação | O que muda | `x-sura-status` |
| --- | --- | --- |
| `listConversationMessages` | Parâmetros `beforeSeq` e `aroundSeq`; `hasMoreBefore` e `hasMoreAfter` na resposta; leitura por quem participou, limitada aos períodos; 400 com dois modos ao mesmo tempo; nota do expurgo de 5 anos | `IMPLEMENTADO` → `AJUSTE_APROVADO` |
| `getConversation` | Leitura por quem participou, só para leitura, com `viewer.leftAt` e `viewer.leftReason` e `lastSeq`, `lastMessage` e `hasUnread` recortados | `IMPLEMENTADO` → `AJUSTE_APROVADO` |
| `listConversationHistory` | Leitura por quem participou, limitada aos períodos; `propertyInactivated` visível a quem participou do canal em qualquer período | `IMPLEMENTADO` → `AJUSTE_APROVADO` |

A semântica completa de `beforeSeq` e `aroundSeq`, que as SPEC-028, 030, 033 e 034 consomem, está na [pesquisa, R2](../research.md#r2-beforeseq-e-aroundseq-em-listconversationmessages-t6) e na descrição da operação.

Continuam só para quem participa hoje, com 404 para os demais: `sendMessage`, `markConversationRead`, `listConversationParticipants` e as operações de participantes e de saída. `listConversations` não muda nesta etapa: a presença das conversas de que a pessoa saiu na lista depende da DEC-086 ([plano](../plan.md#decisão-pendente-dec-086)).

## Esquemas alterados

| Esquema | O que muda |
| --- | --- |
| `ConversationViewer` | `joinedAt`, `lastReadSeq`, `leftAt` e `leftReason` (`left`, `removed`, `transferred`), todos opcionais |
| `HistoryAction` | Valor `propertyInactivated` |
| `HistoryItem` | `toProperty` (`PropertyRef`), opcional, só para o próprio transferido |
| Resposta `ConversationNotFound` | Texto: nas três leituras, o 404 é para a conversa inexistente e para quem nunca participou |

`Message`, `SendMessageInput` e `message.updated` são da SPEC-031 (T1 e T2 do mapa) e não mudam aqui.

## Dependência de texto no ADR-019

A seção dos códigos do Chat do ADR-019 diz que `CONVERSATION_NOT_FOUND` responde à conversa "de que o colaborador não participa hoje". As três leituras acima seguem o ADR-042, item 6, e o código delas espera a revisão do ADR-019 descrita no [plano](../plan.md#dependências-e-o-que-espera-merge).
