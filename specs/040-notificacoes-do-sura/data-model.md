# Modelo de dados: Notificações do SURA

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Pesquisa**: [research.md](research.md)

As decisões são citadas por D1 a D20, da pesquisa. Datas e horas são `timestamptz`, em UTC.

## Serviço de Notificações (`notifications-api`, banco `sura_notificacoes`)

Um papel de banco só, o dono `sura_notificacoes`, como no `chat-api`: não há histórico imutável a proteger. A migração inicial é `20261214_notif001a_create_notifications.py`.

### `notification_events`

Um registro por evento publicado. Guarda a idempotência e a espera do despacho (D3 e D4).

| Coluna | Tipo | Regra |
| --- | --- | --- |
| `id` | UUID (v4, como nos outros serviços), chave primária | — |
| `module` | texto até 16 | Módulo do tipo, do catálogo |
| `event_key` | texto até 128 | Única com `module` (`uq_notification_events_module_key`) |
| `type` | texto até 64 | Um tipo do catálogo |
| `occurred_at` | data e hora | Data do fato; até 5 minutos no futuro |
| `payload` | JSONB, anulável | `actorId`, `recipients`, `itemId`, `groupKey` e `params`, como recebidos. **Apagado (nulo) quando `processed_at` é preenchido** |
| `attempts` | inteiro, padrão 0 | Tentativas de processar |
| `next_attempt_at` | data e hora | Quando pode ser reservado; nasce igual a `received_at` |
| `lease_until` | data e hora, anulável | Reserva de 60 segundos de quem está processando |
| `received_at` | data e hora | — |
| `processed_at` | data e hora, anulável | Fim do processamento |

- `check`: `processed_at` nulo exige `payload`; `processed_at` preenchido exige `payload` nulo.
- Índice parcial `ix_notification_events_pending` em `next_attempt_at`, onde `processed_at` é nulo.
- Índice em `occurred_at`, para a rotina de guarda.

```text
recebido ──(202)──► pendente ──reserva──► em processamento ──► processado (payload nulo)
                       ▲                        │
                       └── Usuários fora ou ────┘
                           reserva vencida: espera de 5 s a 5 min
pendente com mais de 30 dias ──► apagado pela rotina
```

### `notifications`

Um aviso por destinatário e evento, só dos tipos que entram na central.

| Coluna | Tipo | Regra |
| --- | --- | --- |
| `id` | UUID (v4, como nos outros serviços), chave primária | — |
| `event_id` | UUID | Chave estrangeira para `notification_events`; única com `recipient_id` (`uq_notifications_event_recipient`) |
| `recipient_id` | texto até 64 | Usuário que recebe |
| `module`, `type` | texto | Do catálogo |
| `item_id` | texto até 64 | O item do módulo |
| `group_key` | texto até 160 | `groupKey` recebido ou, sem ele, tipo com item (D7) |
| `title` | texto até 120 | Montado pelo catálogo |
| `summary` | texto até 500 | Montado pelo catálogo; pode ter nome de arquivo ou e-mail do convidado |
| `actor_id`, `actor_name` | texto, anuláveis | Quem fez a ação; o nome é o do momento do aviso |
| `target_screen` | texto até 32 | `NotificationScreen` |
| `target_params` | JSONB | Só identificadores |
| `occurred_at` | data e hora | Ordena a central e conta os 30 dias |
| `read_at` | data e hora, anulável | Primeira leitura; não muda depois |
| `created_at` | data e hora | — |

Índices:

- `ix_notifications_center`: `recipient_id`, `occurred_at` decrescente, `id` decrescente — lista por cursor;
- `ix_notifications_unread`, parcial onde `read_at` é nulo: `recipient_id`, `module`, `item_id` — contador, itens não lidos e marca por item;
- `ix_notifications_group`: `recipient_id`, `module`, `group_key` — quantidade do push agrupado;
- `ix_notifications_occurred_at` — rotina de guarda.

Toda leitura filtra `occurred_at` pelos últimos 30 dias, mesmo que a rotina atrase (FR-019).

### `push_devices`

Um registro por aparelho (D9).

| Coluna | Tipo | Regra |
| --- | --- | --- |
| `id` | UUID (v4, como nos outros serviços), chave primária | — |
| `device_key` | texto de 64 | SHA-256 do `deviceIdentifier`; único (`uq_push_devices_device_key`). O identificador bruto não é gravado |
| `user_id` | texto até 64, indexado | De quem está com o aparelho |
| `platform` | texto | `android` ou `ios` |
| `push_token` | texto até 4096 | Token nativo; nunca vai a log completo |
| `push_token_hash` | texto de 64 | SHA-256 do token; único (`uq_push_devices_token_hash`) |
| `registered_at` | data e hora | Última renovação |
| `expires_at` | data e hora, indexado | `registered_at` mais 7 dias |

- O registro do mesmo aparelho ou do mesmo token substitui o anterior, na mesma transação.
- `removePushDevice` só apaga o registro de quem pede.

### Catálogo (domínio, sem tabela)

Os campos estão na pesquisa, D6. Entradas desta spec:

| Tipo | Título | Resumo na central | Push | Push agrupado | Destino |
| --- | --- | --- | --- | --- | --- |
| `users.invitationCancelled` | Convite cancelado | O convite de {e-mail} para {propriedade} foi cancelado porque {autor} inativou o setor {nome}. Demais motivos, pela DEC-115 q5: "…porque {autor} inativou a propriedade", "…inativou o cargo {nome}", "…retirou o setor {nome} do tipo de propriedade" e "…retirou o cargo {nome} do setor" | Convite cancelado / Um convite que você enviou foi cancelado. | {n} convites cancelados / Convites que você enviou foram cancelados. | `notificationCenter`: a pessoa fica na central, e o aviso fica lido (DEC-115 q1) |
| `files.fileReleased` | Arquivo liberado | "{arquivo}" já aparece em Ver arquivos. | Arquivo liberado / Um arquivo que você enviou foi liberado. | {n} arquivos verificados / {x} liberados e {y} recusado(s). | `file`, com `fileId` |
| `files.fileRejected` | Arquivo recusado | "{arquivo}" não foi liberado. | Arquivo recusado / Um arquivo que você enviou foi recusado. | O mesmo do liberado | `rejectedFile`, com `fileId` |
| `profile.photoRejected` | Foto de perfil recusada | Sua foto não foi aprovada. Envie outra no seu perfil. | Foto de perfil recusada / Envie outra foto no seu perfil. | Não agrupa | `profilePhoto` |

- Sem `propertyName`, o resumo do convite omite "para {propriedade}".
- Sem o autor ou sem o nome que o motivo usa, o resumo do convite termina em "foi cancelado.".
- O destino do push agrupado de itens diferentes é `notificationCenter`, com `groupId` (a chave do cartão), e a central mostra os avisos do grupo no topo (DEC-115 q2). Cada aviso da lista traz o mesmo `groupId`.

### Conteúdo do push

Não é contrato do SURA: é o que o servidor manda ao FCM e ao APNs e o aplicativo lê.

| Campo dos dados | Valor |
| --- | --- |
| `notificationId` | O aviso, quando entra na central e o push é de um só |
| `type`, `module`, `itemId` | Do evento; `itemId` ausente no push agrupado de itens diferentes |
| `screen` e parâmetros | Destino do toque, só identificadores |

Título e texto vêm do catálogo. Nenhum valor de `params` entra nos dados.

## Serviços emissores

### `notification_outbox` (nova em `users-api` e em `files-api`)

Mesma forma nos dois bancos, com migração em cada serviço (D3).

| Coluna | Tipo | Regra |
| --- | --- | --- |
| `id` | UUID, chave primária | — |
| `event_key` | texto até 128, único | A mesma em toda repetição |
| `event` | JSONB | O `NotificationEvent` pronto, conforme o contrato |
| `attempts` | inteiro, padrão 0 | — |
| `next_attempt_at` | data e hora, indexado | Espera de 5 segundos a 5 minutos |
| `last_error` | texto até 64, anulável | Código do erro, sem conteúdo |
| `created_at` | data e hora | O pedido com mais de 30 dias é apagado |

- Gravada na transação do fato. Apagada quando o 202 chega.
- Guarda dado pessoal (e-mail do convidado, nome do arquivo) só enquanto o pedido não é aceito.

### Campos novos nos contratos dos emissores

| Contrato | Campo | Onde fica | Espera |
| --- | --- | --- | --- |
| Arquivos, `CreateFileInput` | `uploadBatchId`, UUID opcional | `files.upload_batch_id`, anulável | #191 |
| Usuários, `cancelPendingInvitations` | `origin.resourceName`, texto opcional até 255 | Não é gravado na tabela de cancelamentos; vai só no pedido de envio | #189 |

O `resourceName` é recebido e usado na mesma chamada. Na retomada pela mesma `operation_key`, o `org-api` o manda de novo.

## Aplicativo

Nada é gravado no aparelho além do que o sistema guarda da permissão (DEC-017 q4).

| Estado em memória | Conteúdo | Quando zera |
| --- | --- | --- |
| Resumo | Total e contagem por módulo, hora da última consulta | Logout |
| Lista | Últimas páginas carregadas, para o estado sem conexão (40.06) | Logout ou fechamento do aplicativo |
| Itens abertos | Módulo e itens da tela atual, lidos pelo tratador do push | Saída da tela |
| Destino pendente | Toque recebido sem sessão, aberto depois do login | Depois de aberto, ou no login de outra pessoa |
