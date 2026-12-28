# Modelo de dados: Histórico persistente e rolagem

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-10

Banco lógico `sura_chat`, do `chat-api` (ADR-001). Esta spec não cria tabela: acrescenta colunas e um índice às tabelas da SPEC-022 e da SPEC-024, numa migração Alembic nova, `chat_s026_historico`, com `down_revision = "20261202_chat002"` (T3 do mapa: quem fizer o segundo merge entre esta e a `chat003` da SPEC-023, que também acrescenta colunas a `conversation_participants` e ainda não foi escrita, refaz o `down_revision`). As decisões estão na [pesquisa](research.md).

Nada aqui é cópia de outro serviço: `target_property_id` é só o identificador, e o nome vem de `lookupPropertiesByIds` na consulta.

## `conversation_participants` (SPEC-022) — colunas novas

| Coluna | Tipo | Regras |
| --- | --- | --- |
| `joined_seq` | bigint, não nulo, padrão 0 | `last_seq` da conversa na abertura do período, lido na mesma instrução, dentro da trava da conversa ([R1](research.md#r1-limites-do-período-de-participação-por-seq)) |
| `left_seq` | bigint, nulo | `last_seq` da conversa no fechamento do período, lido na mesma instrução, dentro da trava. Nulo no período vigente |

Restrições:

- `CHECK ((left_at IS NULL) = (left_seq IS NULL))`;
- `CHECK (left_seq IS NULL OR left_seq >= joined_seq)`.

Preenchimento dos períodos que já existem: `joined_seq` = maior `seq` da conversa com `created_at < joined_at` (0 se não houver); `left_seq` = maior `seq` com `created_at <= left_at` (o `joined_seq` se não houver), que é a regra de hoje.

**Mensagem visível num período:** `seq > joined_seq AND (left_seq IS NULL OR seq <= left_seq)`. **Visível para a pessoa:** visível em pelo menos um dos períodos dela na conversa. Quem não tem período na conversa não vê nada.

`last_read_seq` (SPEC-024) não muda: continua só para o período vigente.

## `conversations` (SPEC-022) — coluna nova

| Coluna | Tipo | Regras |
| --- | --- | --- |
| `property_inactivated_at` | timestamptz, nulo | Só no canal de propriedade. Preenchida quando a reconciliação vê a propriedade `inactive` pela primeira vez; limpa quando a vê `active` de novo ([R4](research.md#r4-aviso-de-propriedade-inativada-chat-2219-dec-036-q2-e-dec-038-q1)) |

`CHECK (property_inactivated_at IS NULL OR (channel_kind IS NOT NULL AND channel_kind = 'property'))` (o `IS NOT NULL` impede que o NULL do grupo passe pela comparação).

## `conversation_history` (SPEC-022) — ação e coluna novas

A tabela continua só de inclusão (ADR-029, gatilho da `chat001`). A migração altera a definição, não as linhas.

| Mudança | Regras |
| --- | --- |
| `ck_history_action` aceita `propertyInactivated` | Sem `actor_user_id`, sem `subject_user_id` e sem `reason`. Validada também no domínio (`HistoryEntry`) |
| Coluna `target_property_id` texto(64), nula | Só em `participantDeparted` com `reason = 'transfer'`: a propriedade de destino, gravada pelo `syncChatMember` ([R5](research.md#r5-propriedade-de-destino-no-aviso-de-transferência-chat-2610)). `CHECK (target_property_id IS NULL OR (action = 'participantDeparted' AND reason = 'transfer'))` |

**Quem vê cada item:** os itens dentro dos períodos da pessoa (SPEC-022), mais os `propertyInactivated` do canal para quem tem qualquer período nele.

## `messages` (SPEC-024) — índice novo

| Índice | Uso |
| --- | --- |
| `ix_messages_created_at` em `(created_at)` | Escolha dos lotes do expurgo ([R7](research.md#r7-expurgo-diário-dos-5-anos-t8-adr-059)) |

Regra para as tabelas das outras specs do Chat ligadas a uma mensagem (ADR-059, item 3): chave estrangeira para `messages.id` com `ON DELETE CASCADE`, ou `ON DELETE SET NULL` quando o dado fica sem a citação. O que precisa de ação fora do banco usa `MessagePurgeExtension`.

## Expurgo — não persistido

| Elemento | Regras |
| --- | --- |
| Corte | `now() - make_interval(months => CHAT_MESSAGE_RETENTION_MONTHS)`, padrão 60 |
| Lote | Até `CHAT_MESSAGE_PURGE_BATCH_SIZE` (padrão 500) mensagens com `created_at < corte`, `FOR UPDATE SKIP LOCKED`, numa transação: extensões (`before_delete`), depois `DELETE` |
| Resumo da execução | Linha JSON de log técnico: corte, prazo, quantidade apagada, lotes, duração e correlação; sem identificadores de mensagem ou de conversa |

## Janela de mensagens (`listConversationMessages`) — não persistida

| Campo | Origem |
| --- | --- |
| `items` | Mensagens visíveis do modo pedido ([R2](research.md#r2-beforeseq-e-aroundseq-em-listconversationmessages-t6)), em ordem crescente de `seq` |
| `hasMoreBefore` | Existe mensagem visível com `seq` menor que a primeira de `items` (ou que o ponto pedido, com `items` vazio) |
| `hasMoreAfter` | Existe mensagem visível com `seq` maior que a última de `items` (ou maior ou igual ao ponto pedido, com `items` vazio) |
| `hasMore` | Compatibilidade com a SPEC-024: `hasMoreBefore` sem parâmetro e com `beforeSeq`, `hasMoreAfter` com `afterSeq`, os dois somados com `aroundSeq` |

## `ConversationViewer` — campos novos, calculados

| Campo | Quem participa | Quem não participa mais |
| --- | --- | --- |
| `joinedAt` | Entrada no período vigente | Entrada no último período |
| `lastReadSeq` | `last_read_seq` do período vigente | Ausente |
| `leftAt` | Ausente | `left_at` do último período |
| `leftReason` | Ausente | `left`, `removed`, `transferred` ou `inactivated` (decisão da Tech Lead de 2026-12-14), do `left_reason` do último período |

Para quem não participa mais, `getConversation` também recorta `lastSeq` (o `left_seq` do último período), `lastMessage` (a última visível) e `hasUnread` (falso) ([R3](research.md#r3-leitura-por-quem-saiu-ou-foi-removido-t7)).

## Transições do período, com os campos novos

```text
  entrada (trava): joined_at, joined_seq = last_seq          saída (trava): left_at, left_seq = last_seq, left_reason
 ───────────────────────────────────────────────▶ vigente ────────────────────────────────────────────────────▶ encerrado
                                                                                                  nova entrada abre outro período
```
