import { HISTORY_ACTION, VIEWER_LEFT_REASON } from "@/services/chat/chat-types";
import {
  CONVERSATION_KIND,
  conversationKindOf,
  dayLabelOf,
  DETAIL_SEPARATOR,
  describeConversation,
  formatLastActivity,
} from "./conversation-presentation";
import { conversationNounOf, historyNoticesOf } from "./group-model";
import { departureOf, showsJoinedAfterStartNotice, transferDestinationOf } from "./history-access";
import { openingPointOf } from "./message-model";

// Histórico e rolagem na tela da conversa (SPEC-026, história 1, T029 e T030):
// os textos dos CHAT 26.01, 26.04 e 26.05 e por onde a conversa abre. A regra
// de quem vê o quê fica no Serviço de Chat; aqui só se mostra o que ele devolve
// (constituição, princípio VIII). Nada é guardado no aparelho (DEC-017 q4).

/** Divisão de não lidas (CHAT 26.01): "3 mensagens não lidas". */
export function unreadLabelOf(count) {
  return count === 1 ? "1 mensagem não lida" : `${count} mensagens não lidas`;
}

/** Botão de ida ao fim (CHAT 26.05): "1 mensagem nova". */
export function newMessagesLabelOf(count) {
  return count === 1 ? "1 mensagem nova" : `${count} mensagens novas`;
}

/** Data do "desde" do início da conversa (CHAT 26.04): "03/03/2026". */
function formatDate(isoDate) {
  const date = new Date(isoDate);
  if (Number.isNaN(date.getTime())) return "";

  return new Intl.DateTimeFormat("pt-BR", { day: "2-digit", month: "2-digit", year: "numeric" }).format(date);
}

/**
 * O início da conversa (CHAT 26.04), quando não há mais mensagens antes:
 * `{ title, detail, presentation }` ou `null`.
 *
 * - 1 pra 1 (CHAT 26.04): "Início da conversa com Ana Souza" e
 *   "Recepcionista · Hotel Batel · desde 03/03/2026", com `createdAt`;
 * - grupo (CHAT 26.15): "Início do grupo Recepção — Turno da noite" e
 *   "Criado por Carlos Pereira em 12/11/2026";
 * - canal da propriedade (CHAT 26.16): "Início do canal Hotel Batel" e "Canal
 *   automático da propriedade Hotel Batel";
 * - canal geral (CHAT 26.19): "Início do canal Rede Andrade — Geral". A linha
 *   "Canal automático da rede {rede}" fica de fora: o contrato não traz o
 *   nome da rede;
 * - canal manual (CHAT 26.20): "Início do canal Gerentes regionais" e "Criado
 *   por Carlos Pereira em 12/11/2026".
 *
 * Quem criou é o autor do item `conversationCreated` do histórico (`items`)
 * ou, sem ele, o dono da conversa (`owner`); sem nenhum dos dois, o bloco vem
 * sem a segunda linha. Quem entrou depois do começo vê o aviso do CHAT 26.07
 * (T046), e não este bloco.
 */
export function historyStartOf(conversation, items, viewerId) {
  if (!conversation) return null;
  if (showsJoinedAfterStartNotice(conversation, { hasMoreBefore: false })) return null;

  const presentation = describeConversation(conversation);
  const created = formatDate(conversation.createdAt);

  switch (presentation.kind) {
    case CONVERSATION_KIND.DIRECT: {
      const detail = [presentation.detail, created ? `desde ${created}` : ""]
        .filter(Boolean)
        .join(DETAIL_SEPARATOR);

      return { title: `Início da conversa com ${presentation.title}`, detail, presentation };
    }
    case CONVERSATION_KIND.PROPERTY_CHANNEL: {
      const name = propertyNameOf(conversation);

      return {
        title: `Início do canal ${presentation.title}`,
        detail: name ? `Canal automático da propriedade ${name}` : "",
        presentation,
      };
    }
    case CONVERSATION_KIND.GENERAL_CHANNEL:
      return { title: `Início do canal ${presentation.title}`, detail: "", presentation };
    default: {
      const noun = conversationNounOf(conversation);
      const creator = creatorNameOf(conversation, items, viewerId);
      const detail = creator ? `Criado por ${creator}${created ? ` em ${created}` : ""}` : "";

      return { title: `Início do ${noun} ${presentation.title}`, detail, presentation };
    }
  }
}

/** Quem criou o grupo ou o canal manual: o autor de `conversationCreated` ou o dono. */
function creatorNameOf(conversation, items, viewerId) {
  const createdItem = (items ?? []).find((item) => item?.action === HISTORY_ACTION.CONVERSATION_CREATED);
  const profile = createdItem?.actor ?? conversation?.owner;
  if (isViewer(profile, viewerId)) return "você";

  return profile?.name?.trim() || "";
}

// --- Por onde a conversa abre (T030; D4 do plano; pesquisa, R6) ---------------

/** Valor do parâmetro `open` da rota da conversa. */
export const OPEN_AT = Object.freeze({
  LATEST: "latest",
  UNREAD: "unread",
  // Em volta de uma mensagem: fixada ou favorita (SPEC-034, T036 e T051).
  MESSAGE: "message",
});

function toSeq(value) {
  const text = Array.isArray(value) ? value[0] : value;
  if (typeof text !== "string" || !/^\d+$/.test(text)) return null;

  return Number(text);
}

/**
 * Parâmetros da rota da conversa a partir do item da lista, para ela abrir sem
 * esperar `getConversation`: `{ open: "unread", lastReadSeq, lastSeq }` com
 * `hasUnread` e `viewer.lastReadSeq`; senão, `{ open: "latest" }`.
 */
export function openingParamsOf(item) {
  const { aroundSeq } = openingPointOf(item);
  if (aroundSeq && Number.isInteger(item?.lastSeq)) {
    return {
      open: OPEN_AT.UNREAD,
      lastReadSeq: String(item.viewer.lastReadSeq),
      lastSeq: String(item.lastSeq),
    };
  }

  return { open: OPEN_AT.LATEST };
}

/**
 * Rota da conversa aberta em volta da mensagem de `seq` (SPEC-034, T036 e
 * T051; cenários 1.4 e 2.3), pelo `aroundSeq` da SPEC-026.
 */
export function messageRouteOf(conversationId, seq) {
  return `/chat/${encodeURIComponent(conversationId)}?open=${OPEN_AT.MESSAGE}&seq=${seq}`;
}

/** `seq` da mensagem procurada, quando a rota abre em volta dela; senão, `null`. */
export function targetSeqOf(params) {
  const open = Array.isArray(params?.open) ? params.open[0] : params?.open;
  if (open !== OPEN_AT.MESSAGE) return null;

  const seq = toSeq(params.seq);
  return seq !== null && seq >= 1 ? seq : null;
}

/**
 * Por onde a conversa abre: `{ aroundSeq, unread }`, com `unread` igual a
 * `{ lastReadSeq, lastSeq }` para a divisão do CHAT 26.01 ou `null`; com
 * `open=message`, também `targetSeq`, a mensagem procurada (SPEC-034). Usa os
 * parâmetros da rota, quando vieram da lista; senão, a conversa de
 * `getConversation` (aberta por outro caminho). Devolve `null` enquanto não
 * dá para saber: a tela espera a conversa antes de pedir as mensagens.
 */
export function openingOf(params, conversation) {
  const open = Array.isArray(params?.open) ? params.open[0] : params?.open;

  if (open === OPEN_AT.LATEST) return { aroundSeq: undefined, unread: null };
  const targetSeq = targetSeqOf(params);
  if (targetSeq !== null) return { aroundSeq: targetSeq, unread: null, targetSeq };
  if (open === OPEN_AT.UNREAD) {
    const lastReadSeq = toSeq(params.lastReadSeq);
    const lastSeq = toSeq(params.lastSeq);
    if (lastReadSeq !== null && lastSeq !== null && lastSeq > lastReadSeq) {
      return { aroundSeq: lastReadSeq + 1, unread: { lastReadSeq, lastSeq } };
    }
  }
  if (!conversation) return null;

  const { aroundSeq } = openingPointOf(conversation);
  if (!aroundSeq) return { aroundSeq: undefined, unread: null };

  return {
    aroundSeq,
    unread: { lastReadSeq: conversation.viewer.lastReadSeq, lastSeq: conversation.lastSeq },
  };
}

// --- Quem vê qual parte do histórico (T046; CHAT 26.07 a 26.10 e 22.19) -------

/** Aviso do CHAT 26.07, no topo do histórico de quem entrou depois do começo. */
export const JOINED_AFTER_START_NOTICE =
  "Você vê as mensagens a partir de quando entrou. As anteriores não aparecem.";

/**
 * O aviso do CHAT 26.07 no início do histórico (sem mensagens antes), quando
 * `viewer.joinedAt` é posterior a `createdAt` da conversa (decisão da Tech
 * Lead de 2026-12-14): o texto ou `null`. No lugar dele, sem o aviso, vem o
 * início da conversa do CHAT 26.04 (`historyStartOf`).
 */
export function joinedAfterStartNoticeOf(conversation) {
  return showsJoinedAfterStartNotice(conversation, { hasMoreBefore: false })
    ? JOINED_AFTER_START_NOTICE
    : null;
}

function isViewer(profile, viewerId) {
  return Boolean(viewerId) && String(profile?.id) === String(viewerId);
}

function propertyNameOf(conversation) {
  return conversation?.property?.name?.trim() || "";
}

function isInactiveProperty(conversation) {
  return (
    conversationKindOf(conversation) === CONVERSATION_KIND.PROPERTY_CHANNEL &&
    Boolean(conversation?.readOnly)
  );
}

/**
 * Texto dos avisos do sistema que só a pessoa vê sobre ela mesma e do aviso de
 * propriedade inativada; `null` nos demais itens, que ficam com
 * `historyNoticesOf` (SPEC-022).
 *
 * - CHAT 26.08: "Você saiu do grupo em 26/11/2026";
 * - CHAT 26.09: "Carlos Pereira removeu você do grupo em 26/11/2026";
 * - CHAT 26.10: "Sua transferência para o Hotel Centro foi em 28/11/2026", com
 *   `toProperty`; sem ele (CHAT 26.18), "Sua transferência foi em 28/11/2026"
 *   (D6 do plano; textos sem gênero, DEC-026 q7 e DEC-105 q4);
 * - CHAT 26.17 e 26.21: a inativação de qualquer participante, "Paulo Mendes
 *   saiu do grupo: conta inativada", e, quando era o dono, "Ana Souza agora
 *   cuida do grupo" (`ownerChanged` com `ownerInactivated`, FR-010b da
 *   SPEC-022);
 * - CHAT 22.19: "A propriedade Hotel Centro foi inativada. O histórico
 *   continua disponível." (D5 do plano).
 */
function accessNoticeOf(item, conversation, viewerId) {
  const noun = conversationNounOf(conversation);
  const date = formatDate(item.occurredAt);
  const on = date ? ` em ${date}` : "";

  switch (item.action) {
    case HISTORY_ACTION.PARTICIPANT_LEFT:
      return isViewer(item.subject, viewerId)
        ? { icon: "logout", text: `Você saiu do ${noun}${on}` }
        : null;
    case HISTORY_ACTION.PARTICIPANT_REMOVED: {
      if (!isViewer(item.subject, viewerId)) return null;
      const actor = item.actor?.name?.trim();

      return {
        icon: "user",
        text: actor ? `${actor} removeu você do ${noun}${on}` : `Sua participação no ${noun} foi encerrada${on}`,
      };
    }
    case HISTORY_ACTION.PARTICIPANT_DEPARTED: {
      if (item.reason === "inactivation") {
        const name = item.subject?.name?.trim() || "Um participante";

        return { icon: "logout", text: `${name} saiu do ${noun}: conta inativada` };
      }
      if (item.reason !== "transfer" || !isViewer(item.subject, viewerId)) return null;
      const destination = item.toProperty?.name?.trim();
      const when = date ? ` foi em ${date}` : "";

      return {
        icon: "building",
        text: destination
          ? `Sua transferência para o ${destination}${when}`
          : `Sua transferência${when}`,
      };
    }
    case HISTORY_ACTION.OWNER_CHANGED: {
      if (item.reason !== "ownerInactivated") return null;
      const name = isViewer(item.subject, viewerId) ? "Você" : item.subject?.name?.trim();
      if (!name) return null;

      return { icon: "users", text: `${name} agora cuida do ${noun}` };
    }
    case HISTORY_ACTION.PROPERTY_INACTIVATED: {
      const name = propertyNameOf(conversation);

      return {
        icon: "info",
        text: `A propriedade ${name ? `${name} ` : ""}foi inativada. O histórico continua disponível.`,
      };
    }
    default:
      return null;
  }
}

/**
 * Avisos do histórico na área das mensagens: os da SPEC-022
 * (`historyNoticesOf`: criação, adicionados e quem saiu) e, desta spec, os da
 * própria pessoa (CHAT 26.08 a 26.10) e o de propriedade inativada (CHAT
 * 22.19), a inativação (CHAT 26.17 e 26.21), no formato `{ id, icon, text,
 * time, day, occurredAt }`. O item da própria saída sai de `historyNoticesOf`,
 * para não repetir o aviso. Como em `historyNoticesOf`, os itens chegam do
 * mais recente ao mais antigo e saem do mais antigo ao mais recente: a saída
 * do dono inativado vem antes de "… agora cuida do grupo", no mesmo instante.
 */
export function conversationNoticesOf(items, conversation, now = new Date(), viewerId) {
  const shared = [];
  const own = [];

  for (const item of items ?? []) {
    const notice = item ? accessNoticeOf(item, conversation, viewerId) : null;
    if (!notice) {
      shared.push(item);
      continue;
    }
    own.push({
      id: item.id,
      ...notice,
      time: formatLastActivity(item.occurredAt, now),
      day: dayLabelOf(item.occurredAt, now),
      occurredAt: item.occurredAt,
    });
  }

  return [...historyNoticesOf(shared, conversation, now, viewerId), ...own.reverse()];
}

/**
 * Faixa no lugar do campo de escrever (`{ icon, text }`) de quem não participa
 * mais (CHAT 26.08 a 26.10) e do canal de propriedade inativada (CHAT 22.19);
 * `null` nos demais casos, que seguem o aviso do cadeado da SPEC-022
 * (`lockNoticeOf`). O canal inativado vem antes: nele ninguém participa, e a
 * faixa do frame é a do canal, não a da saída.
 *
 * Textos sem gênero (DEC-026 q7, DEC-105 q4): "Sua participação neste grupo
 * foi encerrada…" (26.09) e, na transferência sem `toProperty` (26.18), "O
 * canal da sua propriedade atual já está nas suas conversas.".
 *
 * Sem frame, ficam sem faixa: a saída pela inativação (`inactivated`) e a sem
 * motivo do contrato. A tela também não mostra o cadeado da SPEC-022 a quem
 * não participa mais (CHAT 26.17 e 26.21).
 */
export function readOnlyBarOf(conversation, items, viewerId) {
  if (isInactiveProperty(conversation)) {
    return { icon: "lock", text: "Canal só para leitura. Não há participantes nem mensagens novas." };
  }

  const departure = departureOf(conversation);
  const noun = conversationNounOf(conversation);

  switch (departure?.reason) {
    case VIEWER_LEFT_REASON.LEFT:
      return {
        icon: "logout",
        text: `Você saiu deste ${noun}. Vê o histórico até a sua saída e não pode enviar mensagens.`,
      };
    case VIEWER_LEFT_REASON.REMOVED:
      return {
        icon: "lock",
        text: `Sua participação neste ${noun} foi encerrada. Você vê o histórico até a remoção e não pode enviar mensagens.`,
      };
    case VIEWER_LEFT_REASON.TRANSFERRED: {
      const destination = transferDestinationOf(items, viewerId)?.name?.trim();
      const text = `Você vê o histórico deste ${noun} até a sua transferência.`;

      return {
        icon: "lock",
        text: destination
          ? `${text} O canal do ${destination} já está nas suas conversas.`
          : `${text} O canal da sua propriedade atual já está nas suas conversas.`,
      };
    }
    default:
      return null;
  }
}

/**
 * Linha abaixo do nome no cabeçalho de quem não participa mais: "Grupo · você
 * saiu" (CHAT 26.08), "Grupo · só leitura" (26.09) e "Canal · após a
 * transferência" (26.10 e 26.18), sem gênero (DEC-026 q7, DEC-105 q4).
 * `null` nos demais casos, inclusive no canal de
 * propriedade inativada, que fica com "Canal · somente leitura" (CHAT 22.19).
 */
export function departureSubtitleOf(conversation) {
  if (isInactiveProperty(conversation)) return null;

  const suffix = {
    [VIEWER_LEFT_REASON.LEFT]: "você saiu",
    [VIEWER_LEFT_REASON.REMOVED]: "só leitura",
    [VIEWER_LEFT_REASON.TRANSFERRED]: "após a transferência",
  }[departureOf(conversation)?.reason];
  if (!suffix) return null;

  return [describeConversation(conversation).badge, suffix].filter(Boolean).join(DETAIL_SEPARATOR);
}

/** Se a tela carrega `listConversationHistory`: grupos, canais manuais e o canal da propriedade (26.10 e 22.19). */
export function loadsHistoryOf(conversation) {
  const kind = conversationKindOf(conversation);

  return (
    kind === CONVERSATION_KIND.GROUP ||
    kind === CONVERSATION_KIND.MANUAL_CHANNEL ||
    kind === CONVERSATION_KIND.PROPERTY_CHANNEL
  );
}

/**
 * Prévia da linha da conversa de que a pessoa não participa mais na lista
 * (CHAT 26.14, `Estado=Só leitura`; DEC-086 q1): "Você saiu deste grupo",
 * "Participação encerrada" (removida) e "Transferência para outra
 * propriedade", sem gênero (DEC-026 q7, DEC-105 q4). `null` para quem
 * participa e para os motivos sem texto no frame (`inactivated` e o fora do
 * contrato): a linha fica com a prévia da última mensagem.
 */
export function readOnlyPreviewOf(conversation) {
  switch (departureOf(conversation)?.reason) {
    case VIEWER_LEFT_REASON.LEFT:
      return `Você saiu deste ${conversationNounOf(conversation)}`;
    case VIEWER_LEFT_REASON.REMOVED:
      return "Participação encerrada";
    case VIEWER_LEFT_REASON.TRANSFERRED:
      return "Transferência para outra propriedade";
    default:
      return null;
  }
}
