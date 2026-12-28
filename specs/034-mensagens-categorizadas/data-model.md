# Modelo de dados: Mensagens fixadas, favoritas e categorias

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-10

Banco lógico `sura_chat`, do `chat-api` (ADR-001). Esta spec acrescenta quatro tabelas, numa migração Alembic nova (`20261210_chat034`) sobre a `20261202_chat002` da SPEC-024 ([pesquisa, R13](research.md#r13-migração)). Identificadores são UUID gerados pelo serviço e expostos como texto opaco; datas em `timestamptz`, UTC. As decisões estão na [pesquisa](research.md).

Nada aqui é cópia de outro serviço: pessoas são identificadores de usuário, e o nome e a foto vêm do `ChatProfile` da SPEC-022, resolvido na consulta. `conversation_id` nas tabelas pessoais é cópia da própria `messages`, do mesmo serviço, para filtrar sem junção.

Toda chave para `messages.id` usa `ON DELETE CASCADE`: o expurgo do ADR-059 (item 3), feito pela SPEC-026, apaga as entradas junto com a mensagem, sem extensão própria ([pesquisa, R9](research.md#r9-mensagem-excluída-editada-e-expurgada)).

## `pinned_messages` — mensagem fixada (nova)

| Coluna | Tipo | Regras |
| --- | --- | --- |
| `message_id` | uuid, PK, FK `messages(id)` `ON DELETE CASCADE` | Uma fixação por mensagem |
| `conversation_id` | uuid, FK `conversations(id)` | A conversa da mensagem; conferido no caso de uso |
| `pinned_by_user_id` | texto | Quem fixou por último. Não vai à API |
| `duration` | texto | `oneDay`, `sevenDays` ou `always` (DEC-018 q3) |
| `pinned_at` | timestamptz | `clock_timestamp()` na fixação; trocado ao fixar de novo |
| `expires_at` | timestamptz, nulo | `pinned_at` + 24 horas ou + 7 dias; nulo em `always` |

Restrições:

- `CHECK (duration IN ('oneDay', 'sevenDays', 'always'))`;
- `CHECK ((duration = 'always') = (expires_at IS NULL))`;
- índice em `(conversation_id, pinned_at DESC)`.

Fixada **vigente**: `expires_at IS NULL OR expires_at > now()`. Toda leitura usa esse filtro; as vencidas de uma conversa são apagadas na próxima fixação nela, sob a trava da conversa ([pesquisa, R3](research.md#r3-prazo-da-fixada-conferido-na-consulta-e-limite-de-3)). No máximo 3 vigentes por conversa, conferido na mesma trava; com 3, se quem fixa não vê ao menos uma, a nova substitui a mais antiga (por `pinned_at`) das que ele não vê ([pesquisa, R4](research.md#r4-quem-vê-cada-fixada)).

### Transições

```text
                fixar (canPinMessages, < 3 vigentes)        fixar de novo (troca o tempo)
  sem fixação ─────────────────────────────────────▶ fixada ◀──────────────┐
       ▲                                               │  └────────────────┘
       │ desafixar · exclusão da mensagem (SPEC-031)   │
       │ · expires_at vencido (só na consulta)         │
       │ · expurgo da mensagem (CASCADE)               │
       └───────────────────────────────────────────────┘
```

| Evento | Efeito | Evento em tempo real |
| --- | --- | --- |
| Fixar mensagem não fixada, com menos de 3 vigentes | Insere | `conversation.pinnedMessagesUpdated` |
| Fixar com 3 vigentes, quem fixa vê as 3 | Nada; 409 `PINNED_MESSAGES_LIMIT_REACHED` | — |
| Fixar com 3 vigentes, quem fixa não vê ao menos uma | Apaga a mais antiga (por `pinned_at`) das que ele não vê e insere, na mesma transação | Um `conversation.pinnedMessagesUpdated` |
| Fixar mensagem já fixada | Troca `duration`, `pinned_at`, `expires_at`, `pinned_by_user_id` | `conversation.pinnedMessagesUpdated` |
| Desafixar | Apaga a linha; 204 também sem linha | Só se apagou |
| Prazo vencido | Some das leituras; a linha sai na próxima fixação da conversa | Nenhum |
| Exclusão da mensagem (SPEC-031) | Apaga a linha na transação da exclusão | `conversation.pinnedMessagesUpdated` |
| Expurgo da mensagem (ADR-059) | `CASCADE` | Nenhum |

## `favorite_messages` — favorita (nova)

| Coluna | Tipo | Regras |
| --- | --- | --- |
| `user_id` | texto, PK (1) | Dono da marcação |
| `message_id` | uuid, PK (2), FK `messages(id)` `ON DELETE CASCADE` | |
| `conversation_id` | uuid | A conversa da mensagem |
| `created_at` | timestamptz | Quando foi marcada |

Índice da PK `(user_id, message_id)`, usado pela lista e pelas marcações de uma página. A lista ordena por `messages.created_at DESC, messages.id DESC` com junção pela chave de `messages`.

Índice em `message_id`, para o `ON DELETE CASCADE` do expurgo achar as favoritas da mensagem apagada sem varrer a tabela (decisão da Fase 2 do [plano](plan.md#decisões-técnicas-novas-mão-dupla-para-veto-do-tech-lead)).

## `message_categories` — categoria pessoal (nova)

| Coluna | Tipo | Regras |
| --- | --- | --- |
| `id` | uuid, PK | Gerado pelo servidor; é o `MessageCategory.id` |
| `owner_user_id` | texto | Dono; só ele vê, renomeia, exclui e usa |
| `name` | texto | 1 a 40 pontos de código depois de `strip()`, sem caractere de controle, gravado como foi escrito |
| `name_key` | texto | NFKC, espaços internos reduzidos a um e `casefold()`; base do nome repetido ([pesquisa, R10](research.md#r10-categorias-nome-limite-e-ordem)) |
| `created_at` | timestamptz | Ordem da lista |
| `updated_at` | timestamptz | Última renomeação |

Restrições:

- índice único `(owner_user_id, name_key)`;
- `CHECK (char_length(name) BETWEEN 1 AND 40)`, como última barreira;
- até 20 por `owner_user_id`, conferido no caso de uso sob `pg_advisory_xact_lock` da pessoa.

A categoria não é ligada a uma mensagem: não sai no expurgo e fica até o dono excluí-la. A inativação do colaborador não apaga nada (ADR-059, item 8).

## `message_category_marks` — marcação de categoria (nova)

| Coluna | Tipo | Regras |
| --- | --- | --- |
| `category_id` | uuid, PK (1), FK `message_categories(id)` `ON DELETE CASCADE` | Excluir a categoria tira as marcações (cenário 3.4) |
| `message_id` | uuid, PK (2), FK `messages(id)` `ON DELETE CASCADE` | |
| `owner_user_id` | texto | Cópia do dono da categoria, para filtrar e para a SPEC-033 |
| `conversation_id` | uuid | A conversa da mensagem |
| `created_at` | timestamptz | Quando foi marcada |

Índices: `(owner_user_id, message_id)` para as marcações de uma página; `(owner_user_id, category_id, message_id)` para a lista da categoria e o filtro da SPEC-033 ([pesquisa, R11](research.md#r11-o-que-a-spec-033-consome)); `message_id`, para o `ON DELETE CASCADE` do expurgo (decisão da Fase 2 do [plano](plan.md#decisões-técnicas-novas-mão-dupla-para-veto-do-tech-lead)).

`setMessageCategories` apaga as marcações da pessoa na mensagem que não estão no pedido e insere as que faltam, na mesma transação.

## Colunas calculadas na consulta — não persistidas

| Campo | Origem |
| --- | --- |
| `ConversationViewer.canPinMessages` | `can_pin_messages` do domínio: 1 pra 1, os dois; grupo, `role = owner`; canal manual, `role = owner` ou `chat.channels.manage`; canal geral e da propriedade, `chat.channels.manage` (ADR-063); falso em `readOnly` ([pesquisa, R2](research.md#r2-quem-fixa-e-o-que-é-recusado)) |
| `Conversation.pinnedMessages` | `pinned_messages` vigentes da conversa, filtradas pelo que a pessoa pode ler, de `pinned_at` mais recente para o mais antigo; ausente para quem não participa hoje ([pesquisa, R4](research.md#r4-quem-vê-cada-fixada)) |
| `PinnedMessage.message` | A `Message` atual, sem os campos só do autor e sem `viewerMarks` |
| `Message.viewerMarks` | `favorite_messages` e `message_category_marks` da pessoa, para os ids da página ([pesquisa, R7](research.md#r7-marcações-pessoais-na-mensagem-messageviewermarks)) |
| `MessageCategory.messagesCount` | `COUNT(*)` das marcações da categoria |
| `SavedMessagePage.totalCount` | `COUNT(*)` das favoritas da pessoa ou das marcações da categoria |
| `SavedMessageConversation` | `conversations` e, para `counterpart` e `property`, as mesmas resoluções da lista de conversas da SPEC-022 |

Depois do merge da SPEC-031, todas as leituras acima filtram `messages.deleted_at IS NULL`, e a exclusão apaga as linhas das três tabelas da mensagem ([pesquisa, R9](research.md#r9-mensagem-excluída-editada-e-expurgada)).

## Aviso entre instâncias — canal `chat_realtime` (SPEC-024)

Tipo novo, enviado com `pg_notify` na transação que muda as fixadas:

| Tipo | Campos | Origem |
| --- | --- | --- |
| `pinnedMessages` | `conversationId`, `correlationId` | `pinMessage`, `unpinMessage` com mudança, e a exclusão de uma fixada (SPEC-031) |

Destinatários do `conversation.pinnedMessagesUpdated`, em cada instância: os participantes com período vigente na conversa, entre os que têm conexão aberta e não vencida nela. A lista de cada um é filtrada pela entrada dele, como em `Conversation.pinnedMessages`. A instância sem nenhuma dessas conexões não consulta o banco.

## Domínio — regras puras

| Regra | Onde |
| --- | --- |
| `can_pin_messages(shape, context)` e `pin_refusal(...)` (`missingPermission`, `notAllowed`) | `domain/saved_messages.py`, chamado por `build_viewer` em `domain/conversation.py` ([plano, arquivos divididos com a SPEC-031](plan.md#arquivos-divididos-com-a-spec-031)) |
| `PinDuration`, `pin_expires_at(duration, now)`, limite `MAX_PINNED_MESSAGES = 3` | `domain/saved_messages.py` (novo) |
| `normalize_category_name`, `category_name_key`, `MAX_CATEGORIES_PER_USER = 20`, `MAX_CATEGORY_NAME_LENGTH = 40` | `domain/saved_messages.py` |
