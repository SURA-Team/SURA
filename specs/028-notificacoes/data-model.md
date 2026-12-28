# Modelo de dados: Notificações e silenciar conversa

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-18

Banco `sura_chat` (ADR-001). Duas tabelas novas, em duas migrações; nenhuma existente muda. A primeira migração parte da ponta atual da `dev` (`20261217_chat033`); se outra entrar antes, o `down_revision` é refeito.

## `conversation_mutes` (bloco A, migração `chat_s028_silencio`)

| Coluna | Tipo | Regras |
| --- | --- | --- |
| `participant_id` | uuid, PK, FK `conversation_participants.id` `ON DELETE CASCADE` | O período silenciado |
| `duration` | texto (16) | `eightHours`, `oneWeek` ou `always` (`CHECK`) |
| `muted_until` | timestamptz, nulo | Nulo só em `always` (`CHECK`) |
| `muted_at` | timestamptz | Relógio do servidor |

Silenciar grava ou substitui a linha (período vigente obrigatório); tirar o silêncio apaga; o prazo vencido só deixa de valer.

## `notification_outbox` (bloco B, migração `chat_s028_avisos`)

Mesma forma das tabelas de `users-api` e `files-api` na SPEC-040: `id`, `event_key` (único), `event` (JSONB, o `NotificationEvent` do contrato), `attempts`, `next_attempt_at` (indexado), `last_error` (código, sem conteúdo) e `created_at`. Gravada na transação da mensagem, apagada quando o Serviço de Notificações aceita; o pedido com mais de 30 dias é apagado. Guarda identificadores e o nome da conversa, nunca o texto da mensagem.

## Calculado, não persistido

| Campo | Cálculo |
| --- | --- |
| `unreadCount` | `last_seq − last_read_seq` do período vigente; 0 para quem não participa mais |
| `unreadTotal` | Soma de `unreadCount`, sem silêncio vigente e só com solicitação aceita ou sem solicitação |
| `mute` | A linha do período vigente, se o silêncio vale agora |

## Aviso entre instâncias

Tipo novo `notificationState` no canal `chat_realtime`, com `userId`, `conversationId` e `correlationId`.
