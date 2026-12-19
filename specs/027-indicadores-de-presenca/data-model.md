# Modelo de dados: Indicadores de presença

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-10

Banco lógico `sura_chat`, do `chat-api` (ADR-001). Esta spec acrescenta uma tabela `UNLOGGED`, numa migração Alembic nova sobre a `chat002` da SPEC-024, com id de revisão `chat_s027_presenca` (T3 do mapa do G4: quem fizer o segundo merge refaz o `down_revision`). A coluna do ticket do [R6](research.md#r6-quando-a-permissão-de-quem-recebe-é-conferida) fica numa segunda migração, `chat_s027_permissao_no_ticket`, que só é criada depois do merge do #209 ([ADR-062](../../docs/02-arquitetura/adrs/ADR-062-mensagens-do-aparelho-na-conexao-e-permissao-da-presenca.md)).

Nada aqui guarda o "visto por último" (FR-002, SC-002): a única data é a validade de cada linha, e a linha vencida é apagada.

## `chat_presence_connections` — conexão aberta para a presença (`UNLOGGED`)

| Coluna | Tipo | Regras |
| --- | --- | --- |
| `connection_id` | uuid, PK | O `connection_id` que a instância gera na abertura (SPEC-024) |
| `user_id` | texto | Dono da conexão |
| `instance_id` | uuid | Instância do `chat-api` que mantém a conexão, gerado na partida |
| `is_open` | boolean | `true` enquanto a conexão está aberta; `false` na carência depois do fechamento |
| `expires_at` | timestamptz | Até quando a linha vale. Aberta: renovada pelo batimento (agora + `CHAT_PRESENCE_TTL_SECONDS`). Fechada: agora + `CHAT_PRESENCE_GRACE_SECONDS`, sem renovação |

Índices: `(user_id, expires_at)`, para a leitura da presença e a conferência da transição; `(expires_at)`, para a varredura.

Sem chave estrangeira: `user_id` é o identificador do Serviço de Usuários, como nas demais tabelas do Chat, e a tabela `UNLOGGED` não pode referenciar tabela com log.

### Transições de uma linha

```text
 abertura         batimento (aberta)          fechamento comum           validade vencida
─────────▶ aberta ──────────────────▶ aberta ─────────────────▶ carência ──────────────────▶ apagada (varredura)
             │                                                                 ▲
             └──────────── inativação: apagada na hora, sem carência ──────────┘
             └──────────── instância caiu: validade vence sem batimento ───────┘
```

| Evento | Efeito na linha | Aviso de presença |
| --- | --- | --- |
| Abertura da conexão | Gravada aberta, validade agora + TTL | Se o colaborador não tinha outra linha válida (passou a online) |
| Batimento da instância (a cada `CHAT_PRESENCE_HEARTBEAT_SECONDS`) | Regravada aberta com validade nova, para cada conexão aberta da instância (refaz a tabela depois de uma queda do banco) | Não |
| Fechamento comum (aparelho, rede, prazo, falha no envio, segundo plano) | `is_open = false`, validade agora + carência | Não |
| Desligamento ordenado da instância | Todas as linhas dela vão para a carência | Não |
| Validade vencida, achada pela varredura (a cada `CHAT_PRESENCE_SWEEP_SECONDS`) | Apagada | Se o colaborador ficou sem linha válida (passou a ausente) |
| `syncChatMember` com `status: inactive` | Todas as linhas do colaborador apagadas, na mesma transação | Sim |
| `syncChatMember` com `status: active` | Nenhuma | Sim (de "sem indicador" para ausente) |

## Presença de um colaborador — consulta, não tabela

| Estado | Regra |
| --- | --- |
| `hidden` | O colaborador não está em `chat_members` ou tem `status` diferente de `active` (FR-005); ou tem `chat.restrictedProfile.apply` e quem recebe não tem `chat.restrictedProfiles.contact` (FR-005a); ou o perfil dele não pôde ser conferido no Serviço de Usuários |
| `online` | Fora do caso acima, existe linha com `expires_at > now()` |
| `away` | Nos demais casos |

O `status` vem de `chat_members`, mantido pelo `syncChatMember` (ADR-042). A marcação de restrito vem de `chatPermissions` do diretório do Chat, pelo cache de perfis de 60 s (ADR-045, item 6; SPEC-023). A permissão de quem recebe é a da conexão, resolvida no ticket (ADR-062, itens 2 e 3; [R6](research.md#r6-quando-a-permissão-de-quem-recebe-é-conferida)).

## Coluna nova em `realtime_tickets` (SPEC-024) — espera o merge do #209 (ADR-062)

| Coluna | Tipo | Regras |
| --- | --- | --- |
| `can_contact_restricted` | boolean, padrão `false` | Se quem pediu o ticket tinha `chat.restrictedProfiles.contact`, pela Auth API, em `createRealtimeTicket`. Passa para a conexão aberta com o ticket |

O padrão `false` é o lado seguro: sem a coluna preenchida, a presença de quem tem perfil restrito não é enviada.

## Assinatura de presença — na memória da conexão, não persistida

Cada conexão aberta (o `RealtimeConnection` da SPEC-024) ganha:

| Campo | Regras |
| --- | --- |
| `can_contact_restricted` | Do ticket (acima) |
| `presence_sent` | Mapa do colaborador assinado para o último estado enviado a esta conexão. Substituído a cada `presence.subscribe`; até 100 entradas |

O registro da instância mantém também o índice inverso, do colaborador para as conexões que o assinam, para a entrega do aviso `presence` não percorrer todas as conexões.

## Aviso entre instâncias — canal `chat_realtime` (SPEC-024), tipo novo

| Tipo | Campos | Origem |
| --- | --- | --- |
| `presence` | `userId`, `correlationId` | Abertura que tornou o colaborador online; varredura que o tornou ausente; `syncChatMember` |

Leva só o identificador: cada instância relê o estado na entrega.

## Evento enviado — `presence.updated`

Formato no [Contrato WebSocket do Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml): lista de `{ userId, status }`, com `status` em `online`, `away` ou `hidden`. `occurredAt` é a hora do envio.
