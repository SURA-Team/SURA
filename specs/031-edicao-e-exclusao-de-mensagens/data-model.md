# Modelo de dados: Edição e exclusão de mensagens

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-10

Banco lógico `sura_chat`, do `chat-api` (ADR-001). Esta spec acrescenta colunas em `messages`, da [SPEC-024](../024-mensagens-em-tempo-real/data-model.md), e a tabela `message_versions`, numa migração Alembic nova sobre a `chat002` ([pesquisa, R11](research.md#r11-migração)). Datas em `timestamptz`, UTC. As decisões estão na [pesquisa](research.md); a retenção e a exclusão seguem o ADR-059 (PR #206).

Nada aqui é cópia de outro serviço: quem editou, excluiu ou removeu é identificador de usuário.

## Colunas novas e alteradas em `messages` (SPEC-024)

| Coluna | Tipo | Regras |
| --- | --- | --- |
| `kind` | texto, não nulo, padrão `'text'` | Tipo da mensagem (`MessageKind`). Hoje só `text`; o domínio recusa outro valor. Sem `CHECK` da lista, para que as specs que acrescentam tipos não disputem a mesma restrição |
| `body` | texto, **passa a aceitar nulo** | Texto atual. Obrigatório em `kind = 'text'`. Na exclusão, **continua gravado** até o expurgo (ADR-059, item 5) |
| `edited_at` | timestamptz, nulo | Hora da última edição, pelo relógio do banco |
| `deleted_at` | timestamptz, nulo | Hora da exclusão, pelo relógio do banco |
| `deleted_by_user_id` | texto, nulo | Quem excluiu: o autor ou quem moderou. Fica só no banco e na auditoria; a API não devolve |
| `deletion_reason` | texto, nulo | `author` ou `moderation` |

Restrições (as da SPEC-024 continuam):

- `CHECK (char_length(body) BETWEEN 1 AND 4000)` passa a `CHECK (body IS NULL OR char_length(body) BETWEEN 1 AND 4000)`;
- `CHECK (kind <> 'text' OR body IS NOT NULL)`;
- `CHECK ((deleted_at IS NULL) = (deleted_by_user_id IS NULL) AND (deleted_at IS NULL) = (deletion_reason IS NULL))`;
- `CHECK (deletion_reason IS NULL OR deletion_reason IN ('author', 'moderation'))`;
- `CHECK (deletion_reason <> 'author' OR deleted_by_user_id = author_user_id)`.

A migração preenche `kind = 'text'` nas mensagens que já existem, pelo padrão da coluna.

### Situação da mensagem

A spec fala em quatro situações (normal, editada, apagada pelo autor, removida pela moderação). Elas não são uma coluna: saem das colunas acima.

| Situação | `edited_at` | `deleted_at` | `deletion_reason` | O que a API devolve |
| --- | --- | --- | --- | --- |
| Normal | nulo | nulo | nulo | `body` |
| Editada | preenchido | nulo | nulo | `body` atual e `editedAt` |
| Apagada pelo autor | qualquer | preenchido | `author` | `deletion { by: author, deletedAt }`, sem `body` nem `editedAt` |
| Removida pela moderação | qualquer | preenchido | `moderation` | `deletion { by: moderation, deletedAt }`, sem `body` nem `editedAt` |

### Transições

```text
            editar (autor, até o prazo, canPublish)
  normal ───────────────────────────────────────────▶ editada ──┐ editar de novo (até o prazo)
    │                                                     ▲      │
    │                                                     └──────┘
    │ excluir (autor, até o prazo)            excluir (autor, até o prazo)
    │ remover (dono ou chat.messages.moderate, grupo ou canal, a qualquer tempo)
    ▼                                                      │
  excluída (author | moderation) ◀─────────────────────────┘
    │
    │ expurgo aos 5 anos do envio (SPEC-026, ADR-059, item 2)
    ▼
  (linha apagada, com as versões)
```

A mensagem excluída não volta e não é editada. Excluir de novo responde com o aviso como está.

## `message_versions` — versão anterior (nova)

Uma linha por edição, com o texto que foi substituído. Só inclusão para a aplicação; nenhuma rota lê (ADR-059, item 6).

| Coluna | Tipo | Regras |
| --- | --- | --- |
| `id` | uuid, PK | Gerado pelo servidor |
| `message_id` | uuid, FK `messages(id)` `ON DELETE CASCADE` | O expurgo da mensagem leva as versões na mesma transação (ADR-059, item 3) |
| `version` | integer | 1 para o texto original, 2 para o da primeira edição, e assim por diante |
| `body` | texto, não nulo | O texto substituído, como estava |
| `replaced_at` | timestamptz | Hora da edição que o substituiu, igual ao `edited_at` gravado nela |
| `edited_by_user_id` | texto | Quem editou (sempre o autor; guardado para a conferência do DPO) |

Restrições: índice único em `(message_id, version)`.

O prazo de guarda é o da mensagem, contado do envio dela (ADR-059, item 1): a versão sai junto com a mensagem, e não 5 anos depois da edição.

## Colunas calculadas na consulta — não persistidas

| Campo | Origem |
| --- | --- |
| `Message.editableUntil` | `created_at + CHAT_MESSAGE_EDIT_WINDOW_SECONDS`, só para o autor e só na mensagem não excluída |
| `ConversationViewer.canModerateMessages` | Tipo da conversa (`group` ou `channel`) e, no grupo e no canal manual, `role = owner` do período vigente; ou a permissão `chat.messages.moderate` do colaborador (Auth API) |
| `MessagePreview.deletion` e `body` | A última mensagem da conversa: com `deleted_at`, só o aviso |

## Aviso entre instâncias — canal `chat_realtime` (SPEC-024)

Tipo novo, enviado com `pg_notify` na transação da edição e da exclusão:

| Tipo | Campos | Origem |
| --- | --- | --- |
| `messageUpdated` | `conversationId`, `messageId`, `correlationId` | `editMessage` e `deleteMessage`, quando há mudança |

Destinatários do `message.updated`, em cada instância: os participantes com período vigente na conversa e `joined_at <= created_at` da mensagem, entre os que têm conexão aberta e não vencida nela, inclusive quem fez a mudança.

## Auditoria — não é tabela do Chat

Eventos no `AuditTrail` do serviço (log estruturado), categoria "Alterações de cadastro" ([pesquisa, R7](research.md#r7-auditoria-só-do-fato)):

| Ação | `user_id` | `resource_type` / `resource_id` | `metadata` |
| --- | --- | --- | --- |
| `ChatMessageEdited` | autor | `chatMessage` / id da mensagem | `conversationId` |
| `ChatMessageDeleted` | autor | `chatMessage` / id da mensagem | `conversationId` |
| `ChatMessageRemovedByModeration` | quem removeu | `chatMessage` / id da mensagem | `conversationId`, `messageAuthorId` |

Nunca o texto.

## Permissão registrada (nova)

| Código | Escopos aceitos | Descrição no catálogo |
| --- | --- | --- |
| `chat.messages.moderate` | nenhum | Remover mensagens de outras pessoas em grupos e canais do Chat |
