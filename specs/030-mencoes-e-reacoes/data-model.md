# Modelo de dados: Menções, reações, citações, threads, figurinhas e criar tarefa pelo Chat

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Banco**: `sura_chat` (ADR-001)

Migração `20261218_chat030_mencoes_reacoes`, sobre a ponta atual do `chat-api` (`alembic heads`; T3). O `tasks-api` não muda de banco. As tabelas existentes não perdem coluna nem mudam de tipo.

## Colunas novas em `messages`

| Coluna | Tipo | Regra |
| --- | --- | --- |
| `mentions` | `jsonb`, nulável | Lista de `{type, userId?, offset, length}`; nula quando não há menção. Só em `kind: text` |
| `reply_to_message_id` | `varchar`, nulável | Mensagem citada, da mesma conversa. Sem chave estrangeira (a citada pode ser expurgada) |
| `thread_root_id` | `varchar`, nulável | Mensagem que abre a thread, da mesma conversa e ela mesma sem `thread_root_id`. Sem chave estrangeira |
| `sticker_id` | `varchar(16)`, nulável | Só em `kind: sticker`; um dos 8 ids da lista fechada |
| `task_id` | `varchar(64)`, nulável | Só em `kind: taskCreated` |
| `task_title` | `varchar(200)`, nulável | Só em `kind: taskCreated`: título na criação do aviso, nunca atualizado ([R7](research.md#r7-criar-tarefa-pelo-chat-aviso-e-link-da-origem)) |

Restrições: `reply_to_message_id` e `thread_root_id` não podem estar os dois preenchidos (`CHECK`); `kind = 'sticker'` exige `sticker_id` e `body` nulo; `kind = 'taskCreated'` exige `task_id` e `task_title` e `body` nulo; `body` continua obrigatório em `kind = 'text'`.

Índices novos: `ix_messages_thread (conversation_id, thread_root_id, seq)` parcial em `thread_root_id IS NOT NULL`, para `listThreadMessages` e a contagem; e a lista principal passa a filtrar `thread_root_id IS NULL`, coberta pelo índice único `(conversation_id, seq)` que já existe, sem índice a mais.

## `message_reactions` (nova)

| Coluna | Tipo | Regra |
| --- | --- | --- |
| `message_id` | `varchar`, chave estrangeira para `messages.id` com `ON DELETE CASCADE` | Parte da chave |
| `user_id` | `varchar(64)` | Parte da chave; é só o identificador, o perfil vem do Serviço de Usuários |
| `emoji` | `varchar(32)` | Validado em `domain/reaction.py` |
| `created_at` | `timestamptz` | Hora da primeira reação da pessoa na mensagem; a troca atualiza o emoji e esta data, para a lista de quem reagiu |

Chave primária `(message_id, user_id)`: **uma reação por pessoa por mensagem** garantida pelo banco. Índice `ix_message_reactions_message_emoji (message_id, emoji)`, para a contagem e a lista por emoji; índice `(message_id, created_at DESC, user_id)`, para a página de quem reagiu.

## `task_notices` (nova)

| Coluna | Tipo | Regra |
| --- | --- | --- |
| `conversation_id` | `varchar` | Parte da chave única |
| `task_id` | `varchar(64)` | Parte da chave única |
| `message_id` | `varchar`, chave estrangeira para `messages.id` com `ON DELETE CASCADE` | O aviso gravado |
| `created_at` | `timestamptz` | |

Chave única `(conversation_id, task_id)`: o aviso é idempotente por tarefa. O expurgo da mensagem leva a linha.

## O que cada leitura lê

| Leitura | Fontes | Observação |
| --- | --- | --- |
| `listConversationMessages` | `messages` (`thread_root_id IS NULL`), agregado de `message_reactions`, lote de citadas, lote de contagem de threads | Quatro consultas por página, nunca uma por mensagem |
| `listThreadMessages` | `messages` pela raiz, com o mesmo período de quem lê | Cursor por `seq` |
| `listMessageReactions` | `message_reactions` | Perfis pelo cache de `lookupUserDirectory` |
| `getMessageReference` | `messages` e os períodos de quem pede (`visible_ranges`) | Sem corpo |
| Prévia, `hasUnread` e contador (028) | `messages` com `thread_root_id IS NULL` | Ajuste na SPEC-028 (N7) |

## Dados replicados e estratégia

| Dado | Origem | Estratégia |
| --- | --- | --- |
| `task_title` | `getTaskSummary` do `tasks-api` | Copiado uma vez, na criação do aviso; não atualiza |
| Perfil de quem reagiu, do autor da citação e das menções | `lookupUserDirectory` | Resolvido na leitura, no cache de perfis do Chat, sem guardar |

## Estados e transições

- **Reação:** inexistente → presente (`PUT`) → trocada (`PUT` com outro emoji) → retirada (`DELETE`). A mensagem excluída para de devolvê-la; o expurgo a apaga.
- **Aviso de tarefa:** não existe → gravado (`publishTaskNotice`); repetição devolve o mesmo. Não é editável; a exclusão segue a SPEC-031.
- **Thread:** a raiz sem resposta não tem `thread`; a primeira resposta cria a contagem; a resposta excluída sai da contagem.
