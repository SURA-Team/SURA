# Modelo de dados: Notificações e silenciar conversa

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-10

Banco lógico `sura_chat`, do `chat-api` (ADR-001). Esta spec cria três tabelas e não altera as existentes, numa migração Alembic nova, `chat_s028_notificacoes`, com `down_revision = "20261202_chat002"` (T3 do mapa de contrato do Chat: quem fizer o segundo merge entre esta, a `chat003` da SPEC-023 e as migrações das SPEC-025, 026 e 027 refaz o `down_revision`). Identificadores são UUID gerados pelo serviço; datas em `timestamptz`, UTC. As decisões estão na [pesquisa](research.md).

Nenhuma tabela desta spec aponta para `messages`: o expurgo de 5 anos do ADR-059 (SPEC-026) não precisa de extensão para elas.

## `push_devices` — aparelho registrado para push

([pesquisa, R4](research.md#r4-registro-do-aparelho); ADR-060, itens 4 e 5)

| Coluna | Tipo | Regras |
| --- | --- | --- |
| `id` | uuid, PK | Gerado pelo servidor |
| `device_key` | texto (64), único | SHA-256 em hexadecimal do `deviceIdentifier` do ADR-005; o valor bruto nunca é gravado |
| `user_id` | texto (64) | Colaborador autenticado no registro |
| `platform` | texto (8) | `android` ou `ios` (`CHECK`) |
| `push_token` | texto | Token nativo do FCM ou do APNs, até 4.096 caracteres (`PushDeviceInput.pushToken`). Dado pessoal: só aqui, sem histórico, nunca em log completo |
| `push_token_hash` | texto (64), único | SHA-256 em hexadecimal do `push_token`. A unicidade fica no resumo porque o índice B-tree do PostgreSQL não aceita chave acima de cerca de 2.700 bytes; também é o resumo usado nos logs (8 primeiros caracteres) |
| `registered_at` | timestamptz | Primeiro registro deste aparelho para este usuário |
| `renewed_at` | timestamptz | Última chamada de `registerPushDevice` |
| `expires_at` | timestamptz | `renewed_at` + 7 dias |

Índice em `(user_id, expires_at)`, para o envio e a limpeza.

**Gravação (`registerPushDevice`)**, numa transação:

1. apaga a linha com o mesmo `push_token_hash` e `device_key` diferente (o token mudou de aparelho);
2. `INSERT … ON CONFLICT (device_key) DO UPDATE` com o `user_id`, a plataforma, o token, `renewed_at` e `expires_at` novos; `registered_at` só muda quando o `user_id` muda (outra pessoa no mesmo aparelho).

### Ciclo de vida

```text
 registerPushDevice              registerPushDevice (abertura, troca de token)
 ─────────────────▶ registrado ◀──────────────────────────────────────────────
                        │
                        ├── removePushDevice (saída do aplicativo, permissão retirada) ─▶ apagado
                        ├── syncChatMember com status inactive ──────────────────────────▶ apagado
                        ├── FCM ou APNs recusa o token ──────────────────────────────────▶ apagado
                        ├── outro usuário registra o mesmo aparelho ─────────────────────▶ substituído
                        └── expires_at vencido ──▶ ignorado no envio ──▶ apagado na reconciliação
```

## `conversation_mutes` — silêncio da conversa

([pesquisa, R7](research.md#r7-silêncio); DEC-006 q3)

| Coluna | Tipo | Regras |
| --- | --- | --- |
| `participant_id` | uuid, PK, FK `conversation_participants.id` `ON DELETE CASCADE` | O período de participação silenciado. Período novo começa sem silêncio |
| `duration` | texto (16) | `eightHours`, `oneWeek` ou `always` (`CHECK`) |
| `muted_until` | timestamptz, nulo | `muted_at` + 8 horas ou + 7 dias; nulo só em `always` (`CHECK`) |
| `muted_at` | timestamptz | Relógio do servidor no pedido |

**Silêncio vigente:** `duration = 'always' OR muted_until > now()`. Para o push de mensagem, a comparação usa o `created_at` da mensagem no lugar de `now()`.

| Evento | Efeito |
| --- | --- |
| `muteConversation` | `INSERT … ON CONFLICT (participant_id) DO UPDATE`; período vigente obrigatório (404 sem ele) |
| `unmuteConversation` | `DELETE` da linha; sem linha, nada muda |
| Prazo vencido | Nada é apagado; a linha deixa de valer e é substituída no próximo silêncio |
| Fim do período (saída, remoção, transferência, inativação) | A linha fica, mas só vale para o período encerrado, que não recebe push nem conta no total |

## `push_notification_requests` — pedidos da operação interna

([pesquisa, R6](research.md#r6-operação-interna-de-envio); ADR-060, item 8)

| Coluna | Tipo | Regras |
| --- | --- | --- |
| `caller` | texto (64) | Serviço chamador, do token de serviço (`tarefas`) |
| `notification_id` | uuid | Gerado por quem chama |
| `recipient_user_id` | texto (64) | Destinatário |
| `outcome` | texto (24) | `pending`, `sent`, `noDevice` ou `recipientUnavailable` (`CHECK`) |
| `devices_count` | integer | Aparelhos que receberam o pedido do fornecedor |
| `created_at` | timestamptz | |

PK em `(caller, notification_id)`. Título, texto e alvo não são guardados. As linhas com mais de 7 dias são apagadas na reconciliação ([R10](research.md#r10-inativação-vencimento-e-limpeza)).

| Momento | Efeito |
| --- | --- |
| Chamada nova | `INSERT … ON CONFLICT DO NOTHING` com `pending`; envio; `UPDATE` com o resultado |
| Mesma chave, linha com resultado | Devolve o resultado gravado com `repeated: true`, sem enviar |
| Mesma chave, linha `pending` | HTTP 503, sem mexer na linha |
| Fornecedor sem resposta ou envio desligado | HTTP 503 e `DELETE` da linha `pending` |

## Calculado, não persistido

### Contador e total ([pesquisa, R8](research.md#r8-contador-e-total))

| Campo | Cálculo |
| --- | --- |
| `unreadCount` (lista e detalhe) | `conversations.last_seq − conversation_participants.last_read_seq` do período vigente; 0 para quem não participa mais (SPEC-026) |
| `unreadTotal` (`getChatUnreadSummary`) | Soma de `unreadCount` nos períodos vigentes, sem silêncio vigente e, depois do merge da SPEC-023, só com `request_status = 'accepted'` ou nulo (grupos e canais) |
| `mute` | A linha de `conversation_mutes` do período vigente, se o silêncio está vigente |

### Destinatários do push de mensagem ([pesquisa, R2](research.md#r2-quem-recebe-o-push-de-mensagem))

Uma consulta, depois do commit do envio: participantes com período vigente na conversa, menos o autor, com `chat_members.status = 'active'`, junto com os `push_devices` não vencidos de cada um, o silêncio vigente no `created_at` da mensagem e o `unreadCount` de cada um. Quem não tem aparelho não entra.

### Decisão do push (`decide_message_push`, domínio)

| Entrada | Origem |
| --- | --- |
| Tipo e nome da conversa | `conversations`; nome do canal da propriedade por `lookupPropertiesByIds`; canal geral pela constante "Rede Andrade — Geral" |
| Nome de quem enviou | `ChatProfile` do autor, já resolvido pelo envio (SPEC-024) |
| `muted` | Silêncio vigente no `created_at` |
| `unread_count` | Depois da mensagem |
| `mentioned` e `mentions_everyone` | Resultado do envio, preenchido pela SPEC-030; padrão falso |
| `request_effect` | Resultado do envio, preenchido pela SPEC-023 (#160); padrão `none` |

| Saída (`MessagePush`) | Valor |
| --- | --- |
| `title`, `body` | Tabela de [R3](research.md#r3-conteúdo-agrupamento-e-som) |
| `collapse_key` | `chat:<conversationId>` no comum; `chat:<conversationId>:<seq>` em menção, @todos e solicitação |
| `thread_key` | `conversationId` |
| `sound` | Verdadeiro no comum com `unread_count = 1` e em menção, @todos e solicitação |
| `data` | `type: chat.message`, `conversationId`, `seq` — só identificadores |

### Aviso entre instâncias — tipo novo no canal `chat_realtime`

| Tipo | Campos | Origem |
| --- | --- | --- |
| `notificationState` | `userId`, `conversationId`, `correlationId` | `markConversationRead` que avança a marca, `muteConversation` e `unmuteConversation`, na mesma transação |

Cada instância com conexões do `userId` calcula `unreadCount`, `lastReadSeq`, `mute` e `unreadTotal` e envia `notificationState.updated` só a elas ([pesquisa, R9](research.md#r9-evento-aos-aparelhos-da-própria-pessoa)).
