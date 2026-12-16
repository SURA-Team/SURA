# Modelo de dados: Solicitações de conversa e perfil restrito

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-04

Banco `sura_chat`, do `chat-api` (ADR-001), sobre o [modelo de dados da SPEC-022](../022-conversas/data-model.md) e o [modelo de dados da SPEC-024](../024-mensagens-em-tempo-real/data-model.md). Uma migração nova, depois das duas, só com acréscimos. Nenhuma tabela nova e nenhum dado novo copiado de outro serviço: as permissões dos colegas são lidas na consulta ([pesquisa, R3](research.md#r3-como-o-chat-sabe-as-permissões-de-outro-colaborador)). As decisões estão na [pesquisa](research.md).

## `conversation_participants` — colunas novas

Só têm valor nas conversas 1 pra 1 (`conversations.type = 'direct'`); nos grupos e canais ficam `NULL`.

| Coluna | Tipo | Regras |
| --- | --- | --- |
| `request_status` | texto, nulo | `accepted`, `pending`, `archived` ou `deleted`: o estado da conversa para este participante ([pesquisa, R4](research.md#r4-estado-da-solicitação-na-participação-da-conversa-1-pra-1)) |
| `request_status_changed_at` | timestamptz, nulo | Última mudança de `request_status`; preenchida junto com ele |
| `request_first_seq` | bigint, nulo | `seq` (SPEC-024) da primeira mensagem da solicitação atual; vazio até ela chegar. Volta a ser preenchido quando a solicitação reabre depois de excluída. Base do `excerpt` e do efeito `requestOpened` |
| `continuation_authorized_at` | timestamptz, nulo | Na participação da pessoa restrita: quando ela autorizou o outro lado a escrever ([pesquisa, R8](research.md#r8-autorização-de-continuação)). Uma vez preenchida, não volta a ficar vazia |

Restrições:

- `CHECK`: `request_status` só aceita os quatro valores, e `request_status` e `request_status_changed_at` são ambos nulos ou ambos preenchidos. A coerência com `conversations.type` é garantida pelo serviço, porque o `CHECK` não alcança outra tabela;
- índice parcial em `(user_id, request_status, conversation_id)` onde `left_at IS NULL AND request_status IN ('pending', 'archived')`, para as pastas de Solicitações e o contador.

### Migração

- Acrescenta as quatro colunas e o índice.
- Preenche `request_status = 'accepted'` e `request_status_changed_at = now()` nas participações das conversas 1 pra 1 que já existem, para nenhuma sair da lista principal.
- Não muda grupos nem canais.

### Transições de `request_status`

```text
 pending  ── aceitar ──▶ accepted        archived ── aceitar ──▶ accepted
 pending  ── arquivar ─▶ archived        archived ── excluir ──▶ deleted
 pending  ── excluir ──▶ deleted         deleted  ── aceitar ──▶ accepted
 deleted  ── arquivar ─▶ archived        deleted  ── mensagem do colega ──▶ pending
 qualquer ── mensagem do próprio participante ──▶ accepted
```

| Evento | Quem recebe (`request_status` do colega) | Quem age |
| --- | --- | --- |
| `openDirectConversation` cria | `pending` | `accepted` |
| Quem recebe aceita (`pending`, `archived` ou `deleted`) | — | `accepted`; grava `continuation_authorized_at` se quem aceita tem `chat.restrictedProfile.apply` |
| Quem recebe arquiva (`pending` ou `deleted`) | — | `archived` |
| Quem recebe exclui (`pending` ou `archived`) | — | `deleted` |
| Envio de mensagem pelo colega, estado `deleted` | `pending`, com `request_first_seq` = `seq` da mensagem | — |
| Envio pelo colega, estado `pending` sem `request_first_seq` | `pending`, com `request_first_seq` = `seq` da mensagem | — |
| Envio pelo colega, estado `pending` com `request_first_seq` ou `archived` | sem mudança | — |
| Envio pelo próprio participante, em qualquer estado | — | `accepted`; grava `continuation_authorized_at` se tem `chat.restrictedProfile.apply` |
| Arquivar ou excluir com `accepted` | — | recusado: HTTP 409 `CONVERSATION_ACTION_NOT_ALLOWED` |

Todas as transições do envio acontecem na mesma transação da gravação da mensagem (SPEC-024, trava da linha da conversa), e as das ações, numa transação com trava da participação de quem age.

### Efeito do envio para o push (`request_effect`)

Calculado no domínio a partir do estado de quem recebe antes e depois da mensagem, e devolvido pelo caso de uso de envio, sem ser gravado ([pesquisa, R11](research.md#r11-push-e-entregue-enquanto-está-em-solicitações)):

| Antes | Depois | Efeito |
| --- | --- | --- |
| `deleted`, ou `pending` sem `request_first_seq` | `pending` | `requestOpened` |
| `pending` com `request_first_seq`, ou `archived` | sem mudança | `requestQuiet` |
| `accepted` | `accepted` | `none` |

## Regras calculadas, não persistidas

### Quem escreve na conversa 1 pra 1 (`can_publish`)

Acrescentada à função de domínio da SPEC-022 ([pesquisa, R7](research.md#r7-quem-escreve-a-uma-pessoa-de-perfil-restrito)). Para quem consulta (**A**) e o colega (**B**):

```text
restrito_para_A = B tem chat.restrictedProfile.apply
                  e A não tem chat.restrictedProfiles.contact
                  e a participação de B não tem continuation_authorized_at

canPublish(A) = não readOnly (SPEC-022) e não restrito_para_A
```

| Campo de `ConversationViewer` (`viewer`) | Valor |
| --- | --- |
| `canPublish` | Como acima |
| `publishRestriction` | `restrictedCounterpart` quando `restrito_para_A`; ausente nos demais casos |
| `canAuthorizeContinuation` | Verdadeiro quando A tem `chat.restrictedProfile.apply`, B não tem `chat.restrictedProfiles.contact` e a participação de A não tem `continuation_authorized_at` |
| `requestStatus` | O `request_status` de A, quando diferente de `accepted`; ausente com `accepted` e nos grupos e canais |

As permissões de A vêm da Auth API (SPEC-022, R12). As de B vêm de `chatPermissions` do diretório: do cache de perfis nas telas e sem cache nas ações que recusam ([pesquisa, R3](research.md#r3-como-o-chat-sabe-as-permissões-de-outro-colaborador)).

### Item de Solicitações (`ConversationRequest`)

Montado na consulta ([pesquisa, R10](research.md#r10-solicitações-lista-busca-e-filtro)):

| Campo | Origem |
| --- | --- |
| `conversationId` | `conversations.id` |
| `status` | `request_status` de quem consulta: `pending` ou `archived` |
| `sender` | `ChatProfile` do colega, resolvido como na SPEC-022, com `status` `inactive` para o remetente inativo |
| `requestedAt` | `created_at` da mensagem de `request_first_seq` |
| `lastActivityAt` | `conversations.last_activity_at` |
| `excerpt` | Os primeiros 120 caracteres do texto da mensagem de `request_first_seq` (SPEC-024, `messages`), contados em pontos de código Unicode, como o texto da mensagem (SPEC-024, R10) |

Só entram as conversas com `last_message_at` preenchido e `request_first_seq` preenchido.

## `ChatProfile` — campo novo, só no diretório

| Campo | Origem |
| --- | --- |
| `contactRestricted` | Verdadeiro quando o colega tem `chat.restrictedProfile.apply` em `chatPermissions` e quem busca não tem `chat.restrictedProfiles.contact`. Só em `searchChatDirectory` |

## Dado lido de outro serviço: `chatPermissions`

| Campo | Origem | Atualização |
| --- | --- | --- |
| `UserDirectoryEntry.chatPermissions` | `users-api`, `listUserDirectory` e `lookupUserDirectory`: os códigos `chat.*` concedidos sem escopo pela união dos perfis; todos os registrados para o `admin` | Não é guardado no banco do Chat. Fica no cache de perfis da SPEC-022 (60 segundos) para as telas; as ações que recusam consultam sem cache |

## Permissões registradas

Acrescentadas ao catálogo da SPEC-022 (`chat_api.domain.permissions`):

| Código | Escopos aceitos | Descrição no catálogo |
| --- | --- | --- |
| `chat.restrictedProfile.apply` | nenhum | Ter perfil restrito no Chat: só recebe conversa nova de quem pode conversar com perfis restritos |
| `chat.restrictedProfiles.contact` | nenhum | Conversar com perfis restritos no Chat e adicioná-los a grupos e canais |
