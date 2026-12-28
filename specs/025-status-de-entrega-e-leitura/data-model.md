# Modelo de dados: Status de envio, entrega e leitura

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-10

Banco lógico `sura_chat`, do `chat-api` (ADR-001), sobre o [modelo de dados da SPEC-022](../022-conversas/data-model.md) e o [modelo de dados da SPEC-024](../024-mensagens-em-tempo-real/data-model.md). Uma migração nova, `chat_s025_recibos`, com `down_revision` na `chat002` da SPEC-024 ([pesquisa, R12](research.md#r12-migração)). Nenhum dado copiado de outro serviço: destinatários são identificadores de usuário, e nome e foto vêm do `ChatProfile` da SPEC-022, resolvido na consulta. As decisões estão na [pesquisa](research.md).

## `message_receipts` — recibo da mensagem

Uma linha por mensagem e destinatário, criada na primeira entrega ([pesquisa, R4](research.md#r4-recibos-em-tabela-própria)). Só em conversa 1 pra 1 e grupo (FR-001, FR-004).

| Coluna | Tipo | Regras |
| --- | --- | --- |
| `message_id` | uuid, FK `messages` `ON DELETE CASCADE` | Apagado com a mensagem no expurgo (ADR-059, item 3) |
| `recipient_user_id` | texto (64) | Quem recebeu. Nunca o autor da mensagem |
| `conversation_id` | uuid, FK `conversations` | Repetido da mensagem, para as consultas por conversa e destinatário |
| `delivered_at` | timestamptz | Primeira entrega. Não muda depois de gravado |
| `read_at` | timestamptz, nulo | Leitura. Não muda depois de gravado |

Restrições:

- chave primária `(message_id, recipient_user_id)`;
- índice em `(conversation_id, recipient_user_id)`;
- `CHECK (read_at IS NULL OR read_at >= delivered_at)`.

Gravação sempre com `INSERT ... ON CONFLICT (message_id, recipient_user_id) DO UPDATE` que só preenche o que está nulo: `delivered_at` e `read_at` nunca voltam nem mudam de valor.

## Coluna nova em `conversation_participants` (SPEC-022)

| Coluna | Tipo | Regras |
| --- | --- | --- |
| `delivered_seq` | bigint, padrão 0 | Até onde a entrega implícita e a leitura já gravaram recibos no período. Na entrada, recebe o `last_seq` da conversa, como o `last_read_seq`. Só avança, limitado ao `last_seq`, e nunca fica abaixo do `last_read_seq` ([pesquisa, R2 e R4](research.md#r4-recibos-em-tabela-própria)) |

A migração preenche `delivered_seq` com o `last_read_seq` de cada período. A abertura de período (SPEC-022, `open_participation`) passa a gravar o `last_seq` da conversa também em `delivered_seq`.

## Gravação dos recibos

Todas na conversa 1 pra 1 ou no grupo, nunca no canal, e só para mensagens de outro autor com `created_at` igual ou posterior ao `joined_at` do período vigente de quem recebe.

| Origem | Quando | O que grava | Marca |
| --- | --- | --- | --- |
| `confirmDelivery` (WebSocket) | O aparelho recebeu `message.created` | `delivered_at` daquela mensagem | Não muda `delivered_seq` |
| Entrega implícita | `listConversationMessages`, `listConversations`, `getConversation`; `listConversationRequests` depois do #160 | `delivered_at` das mensagens com `seq` em (`delivered_seq`, N] | `delivered_seq = N` |
| Leitura | `last_read_seq` avança de `antigo` para `novo` em `markConversationRead` ou `sendMessage` | `read_at` das mensagens com `seq` em (`antigo`, `novo`], e `delivered_at` das que não tinham | `delivered_seq = max(delivered_seq, novo)` |
| Leitura em Solicitações | Mesmo avanço, com quem recebe em `request_status` diferente de `accepted` (SPEC-023) | Só `delivered_at`; `read_at` fica nulo | `delivered_seq = max(delivered_seq, novo)` |
| Aceite (SPEC-023, depois do #160) | `request_status` de quem recebe vira `accepted`, pelo aceite ou pela resposta | `read_at` = hora do aceite nas mensagens do colega com `seq` até o `last_read_seq` e `read_at` nulo | — |

Cada gravação que muda pelo menos um recibo manda, na mesma transação, o aviso `receipts` entre instâncias (tabela abaixo). A leitura no envio (`sendMessage`) acontece na transação da SPEC-024, depois do avanço do `last_read_seq` do autor.

## Status resumido — calculado, não persistido

Para a mensagem `m`, do autor `a`, na conversa `c` ([pesquisa, R5](research.md#r5-status-resumido-e-quem-conta)):

```text
participantes_do_envio(m) = participações p de c com p.user_id <> a,
                            p.joined_at <= m.created_at
                            e (p.left_at IS NULL ou p.left_at > m.created_at)

contam(m) = participantes_do_envio(m) com p.left_at IS NULL     (DEC-053 q1)

deliveryStatus(m) = read       se contam(m) não é vazio e todos têm read_at
                    delivered  se contam(m) não é vazio e todos têm delivered_at
                    sent       nos demais casos
```

| Onde aparece | Regra |
| --- | --- |
| `Message.deliveryStatus` | Só para o autor, só em conversa 1 pra 1 e grupo; ausente para os demais e nos canais |
| Resposta de `sendMessage` e `message.created` às conexões do autor | `sent` |
| `MessageInfo.deliveryStatus` e itens de `receipt.updated` | O mesmo cálculo |

A saída de um participante do grupo pode mudar o resumo (DEC-053 q1) sem que ninguém leia. Ela não manda `receipt.updated`: o resumo novo aparece na próxima busca do autor.

Contagens para a DEC-085 q1, já disponíveis no mesmo cálculo: `recipientsCount = |contam(m)|` e `readCount = |contam(m) com read_at|`. Só entram no contrato se a DEC-085 q1 for decidida como sim ([pesquisa, R10](research.md#r10-dec-085-contagem-no-resumo-e-quem-ainda-não-recebeu)).

## Informações da mensagem (`MessageInfo`) — não persistido

| Campo | Origem |
| --- | --- |
| `messageId`, `conversationId`, `seq` | `messages` |
| `deliveryStatus` | Status resumido acima |
| `recipients[]` | Um por participante do envio: `profile` (`ChatProfile` da SPEC-022), `deliveredAt` e `readAt` do recibo, `leftAt` só quando o período que cobre o envio terminou |

Ordem: com `readAt`, do mais recente ao mais antigo; com `deliveredAt` e sem `readAt`, do mais recente ao mais antigo; sem recibo, por nome.

## Aviso entre instâncias — tipo novo no canal `chat_realtime`, não persistido

Somado aos tipos `message` e `closeUser` da SPEC-024. JSON com até 8.000 bytes, só identificadores.

| Tipo | Campos | Origem |
| --- | --- | --- |
| `receipts` | `conversationId`, `recipientId`, `fromSeq`, `toSeq`, `correlationId` | Qualquer gravação de recibo que mudou alguma linha. `fromSeq = toSeq` na confirmação de uma mensagem |

Cada instância com conexões abertas lê, no intervalo, as mensagens cujos autores estão conectados nela, calcula o resumo e entrega `receipt.updated` só às conexões de cada autor, com até 100 itens por evento ([pesquisa, R7](research.md#r7-evento-de-recibo-só-ao-autor)).

## Dado lido de outra spec: `request_status` (SPEC-023)

| Campo | Origem | Uso |
| --- | --- | --- |
| `conversation_participants.request_status` | Migração `chat003` da SPEC-023 (#160) | Esconde a leitura enquanto quem recebe não aceitou ([pesquisa, R6](research.md#r6-leitura-escondida-em-solicitações)). Lido pela porta `RequestStatusReader`; até o merge do #160, o adaptador responde `accepted` |
| `request_status` do colega | Idem | `ConversationViewer.awaitingCounterpartAcceptance` de quem enviou: verdadeiro quando o do colega não é `accepted`; ausente fora da conversa 1 pra 1 |
