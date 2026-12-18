# Pesquisa: Notificações e silenciar conversa

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-18 (substitui a de 2026-12-10)

## R1. Silêncio

- **Decisão (D1):** `conversation_mutes`, uma linha por período de participação, com `eightHours`, `oneWeek` ou `always`. O prazo é contado pelo relógio do servidor. A linha vencida não é apagada: a consulta só considera `duration = 'always' OR muted_until > now()`, e o próximo silêncio a substitui.
- **Motivo:** quem sai e volta à conversa começa sem silêncio, sem limpeza na saída.
- **Alternativas:** colunas em `conversation_participants`; rotina de expiração.

## R2. Contador e total

- **Decisão (D2):** `unreadCount = conversations.last_seq − conversation_participants.last_read_seq` do período vigente; 0 para quem não participa mais. `unreadTotal` soma as participações vigentes, sem silêncio vigente e só com `request_status` aceito ou nulo (SPEC-023, já na `dev`). O número da aba Solicitações continua sendo o `pendingCount` da SPEC-023.
- **Alternativa:** somar no aplicativo (só veria as conversas carregadas).

## R3. Evento aos aparelhos da própria pessoa

- **Decisão (D3):** `markConversationRead` que avança a marca, `muteConversation` e `unmuteConversation` mandam `pg_notify('chat_realtime', {type: 'notificationState', ...})` na mesma transação; cada instância entrega `notificationState.updated` só às conexões da pessoa. A mensagem nova não gera o evento: o aplicativo soma a partir de `message.created`, e o valor do servidor prevalece ao reconectar.

## R4. Publicação dos avisos (bloco B)

- **Decisão (D4):** na transação de `sendMessage`, o `chat-api` grava em `notification_outbox` os `NotificationEvent` prontos; depois do commit, tenta publicar com o cliente `sura_common.notifications`, fora da resposta ao autor; a rotina `publish_notifications` repete o que sobrou. É o desenho que a SPEC-040 pôs no `files-api`.
- **Motivo:** DEC-113 q2: a nova tentativa sai do pedido gravado no módulo.
- **Divisão:** um evento leva até 500 destinatários; acima disso, o `chat-api` divide, com `eventKey` `<messageId>:<tipo>:<parte>`.
- **Atraso:** o Serviço de Notificações não envia push de fato com mais de 15 minutos; o contador cobre quem abre o aplicativo.
- **Alternativa:** publicar sem gravar (perde o aviso se o processo cair).

## R5. Quem recebe e com que tipo (bloco B)

- **Decisão (D5 a D8):** a função de domínio decide, para cada participante vigente menos o autor:

  | Situação de quem recebe | Tipo publicado |
  | --- | --- |
  | Solicitação já aberta ou arquivada (`requestQuiet`) | Nenhum |
  | Solicitação nova (`requestOpened`) | `chat.request`, mesmo silenciada |
  | Mencionado | `chat.mention`, mesmo silenciada |
  | @todos | `chat.everyoneMention`, mesmo silenciada |
  | Silenciada, sem menção nem @todos | Nenhum |
  | Demais | `chat.message`, com `pendingCount` = não lidas |

  Menção e @todos entram com padrão falso e dados de teste até a SPEC-030. Quem está inativo, o autor e o aparelho sem registro são filtrados pelo Serviço de Notificações.
- **Textos (CHAT 28.03 e 28.04):**

  | Tipo | Título | Texto |
  | --- | --- | --- |
  | `chat.message`, 1 pra 1 | Remetente | "Nova mensagem" ou "`n` novas mensagens" |
  | `chat.message`, grupo ou canal, 1 não lida | "Remetente em Nome da conversa" | "Nova mensagem" |
  | `chat.message`, grupo ou canal, `n` não lidas | Nome da conversa | "`n` novas mensagens" |
  | `chat.mention` | "Remetente mencionou você" | "em Nome da conversa" (1 pra 1: "Nova mensagem") |
  | `chat.everyoneMention` | "Remetente em Nome da conversa" | "@todos · Nova mensagem" |
  | `chat.request` | "Nova solicitação de conversa" | "Remetente quer conversar com você" |

- **Nome da conversa:** grupo e canal manual, o gravado; canal da propriedade, o nome por `lookupPropertiesByIds`, e sem resposta o parâmetro não vai; canal geral, "Rede Andrade — Geral".
- **Na central:** título e resumo repetem o título e o texto do push. Os frames da SPEC-040 não desenham o Chat; se a UX/UI quiser outro texto, muda o catálogo.

## R6. Aplicativo com os avisos (bloco B)

- **Toque (D7):** tela `conversation` em `notification-targets.js`, com `conversationId`; confere o acesso e abre a conversa, que já vai à primeira não lida (SPEC-026). Depois do login, quando preciso, pelo que a SPEC-040 já faz.
- **Conversa aberta:** a tela usa `useOpenNotificationItem` com o módulo `chat`; o push não aparece, e o aviso da central fica lido (SPEC-040, D12).
- **Aviso do CHAT 28.02 (D9):** em primeiro plano, o push de `module: chat` de outra conversa vira o aviso no topo, com o remetente e "Nova mensagem · toque para abrir". Silêncio, menção e @todos já foram aplicados pelo servidor. Sem push (web, permissão negada ou sem as contas do fornecedor), não há aviso.
- **Alternativa descartada:** abrir a conexão em tempo real no aplicativo inteiro, o que mudaria o ADR-043 e a regra de inatividade da sessão.
