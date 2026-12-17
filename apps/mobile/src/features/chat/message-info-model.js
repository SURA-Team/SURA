import { CONVERSATION_TYPE } from "@/services/chat/chat-types";
import { dayLabelOf, firstNameOf, formatMessageTime } from "./conversation-presentation";

// "Informações da mensagem" (SPEC-025, história 2; CHAT 25.04, 25.05 e 25.07;
// pesquisa, R8 e R10). O servidor devolve a lista dos participantes do envio
// (`getMessageInfo`) e as contagens do resumo (`readCount` e
// `recipientsCount`); o aplicativo só os separa nas seções do frame e os
// mostra (princípio VIII).

/** Rodapé da tela (CHAT 25.05). */
export const MESSAGE_INFO_FOOTER = "Só quem enviou a mensagem vê estas informações.";

/** Nota da folha de ações na mensagem de outra pessoa no grupo (CHAT 25.07). */
export const MESSAGE_INFO_ONLY_OWN_NOTE = "“Informações da mensagem” aparece só nas suas mensagens em grupos.";

/** Aviso com a lista já carregada e sem conexão (CHAT 25.11, DEC-054 q2). */
export const MESSAGE_INFO_OFFLINE_NOTICE =
  "Sem conexão. Você está vendo as últimas informações carregadas. Elas se atualizam quando a conexão voltar.";

/**
 * Pode abrir "Informações da mensagem": a própria mensagem, já confirmada e
 * não excluída, num grupo (CHAT 25.07: "aparece só nas suas mensagens em
 * grupos"). Na conversa 1 pra 1 e no canal, não (pesquisa, R8; DEC-006 q1).
 *
 * @param {object | null} message
 * @param {{ conversation?: object, viewerId?: string }} options
 */
export function canOpenMessageInfo(message, { conversation, viewerId } = {}) {
  if (!message?.id || message.deletion || !viewerId) return false;
  if (conversation?.type !== CONVERSATION_TYPE.GROUP) return false;

  return message.author?.id === viewerId;
}

/**
 * Resumo abaixo da mensagem própria no grupo (DEC-085 q1; CHAT 25.04): "Lida
 * por 2 de 4 · toque para ver", ou `null` sem as contagens do servidor.
 */
export function readSummaryOf(message) {
  const { readCount, recipientsCount } = message ?? {};
  if (!Number.isInteger(readCount) || !Number.isInteger(recipientsCount) || recipientsCount <= 0) return null;

  return `Lida por ${readCount} de ${recipientsCount} · toque para ver`;
}

/**
 * Seções da tela (CHAT 25.05; DEC-085 q2): "Lida por", "Entregue a" e, abaixo,
 * "Ainda não recebeu", cada uma na ordem em que o servidor devolveu.
 *
 * @param {{ recipients?: object[] } | null} info
 * @returns {{ read: object[], delivered: object[], notReceived: object[] }}
 */
export function messageInfoSectionsOf(info) {
  const sections = { read: [], delivered: [], notReceived: [] };

  for (const recipient of info?.recipients ?? []) {
    if (recipient.readAt) sections.read.push(recipient);
    else if (recipient.deliveredAt) sections.delivered.push(recipient);
    else sections.notReceived.push(recipient);
  }

  return sections;
}

/**
 * Aviso do sistema no fim das mensagens da conversa 1 pra 1 que o colega ainda
 * não aceitou (CHAT 25.09; decisão D10): "A leitura aparece depois que Mariana
 * aceitar a conversa." Vem de `viewer.awaitingCounterpartAcceptance`, que o
 * servidor manda só a quem enviou; `null` nos demais casos ou sem o nome do
 * colega.
 *
 * @param {object | null} conversation
 * @returns {{ icon: string, text: string } | null}
 */
export function awaitingAcceptanceNoticeOf(conversation) {
  if (conversation?.type !== CONVERSATION_TYPE.DIRECT) return null;
  if (conversation.viewer?.awaitingCounterpartAcceptance !== true) return null;

  const firstName = firstNameOf(conversation.counterpart?.name);
  if (!firstName) return null;

  return { icon: "info", text: `A leitura aparece depois que ${firstName} aceitar a conversa.` };
}

/**
 * "Hoje, 21:13" (CHAT 25.05). Nos outros dias, a divisão de data da conversa
 * ("Ontem" ou "20/11/2026") no lugar de "Hoje".
 */
export function formatReceiptTime(isoDate, now = new Date()) {
  const day = dayLabelOf(isoDate, now);
  const time = formatMessageTime(isoDate);
  if (!day || !time) return "";

  return `${day}, ${time}`;
}

/** Ordem de `recipients` do contrato (`getMessageInfo`): lidos, entregues e, por nome, os demais. */
function compareRecipients(a, b) {
  if (a.readAt || b.readAt) {
    if (!a.readAt) return 1;
    if (!b.readAt) return -1;
    return b.readAt.localeCompare(a.readAt);
  }
  if (a.deliveredAt || b.deliveredAt) {
    if (!a.deliveredAt) return 1;
    if (!b.deliveredAt) return -1;
    return b.deliveredAt.localeCompare(a.deliveredAt);
  }

  return (a.profile?.name ?? "").localeCompare(b.profile?.name ?? "", "pt-BR");
}

/**
 * Aplica `receipt.updated` (`{ conversationId, recipientId, items }`) à lista
 * já carregada (cenário 2.2): a linha de `recipientId` ganha a entrega e a
 * leitura do item desta mensagem, e o resumo, o `deliveryStatus` novo. Devolve
 * o mesmo objeto quando nada muda.
 */
export function applyReceiptToMessageInfo(info, receipt) {
  if (!info || receipt?.conversationId !== info.conversationId) return info;

  const item = (receipt.items ?? []).find((entry) => entry?.messageId === info.messageId);
  if (!item) return info;

  let changed = false;
  const recipients = (info.recipients ?? []).map((recipient) => {
    if (recipient.profile?.id !== receipt.recipientId) return recipient;

    const next = { ...recipient };
    if (item.deliveredAt && !next.deliveredAt) next.deliveredAt = item.deliveredAt;
    if (item.readAt && !next.readAt) next.readAt = item.readAt;
    if (next.deliveredAt === recipient.deliveredAt && next.readAt === recipient.readAt) return recipient;

    changed = true;
    return next;
  });
  const deliveryStatus = item.deliveryStatus ?? info.deliveryStatus;
  if (!changed && deliveryStatus === info.deliveryStatus) return info;

  return {
    ...info,
    deliveryStatus,
    recipients: changed ? [...recipients].sort(compareRecipients) : recipients,
  };
}

// A mensagem cuja informação foi aberta, para a tela mostrar o balão no topo
// (CHAT 25.05): `getMessageInfo` não traz o texto. Fica só na memória (DEC-017
// q4); sem ela (link direto, recarga na web), a tela aparece sem o balão.
let messageForInfo = null;

/** Guarda a mensagem antes de abrir "Informações da mensagem". */
export function rememberMessageForInfo(message) {
  messageForInfo = message ?? null;
}

/** A mensagem guardada, se for a de `messageId`; senão `null`. */
export function rememberedMessageOf(messageId) {
  return messageForInfo?.id === messageId ? messageForInfo : null;
}
