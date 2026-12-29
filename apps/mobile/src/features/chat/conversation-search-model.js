import { CONVERSATION_TYPE } from "@/services/chat/chat-types";
import { describeConversation } from "./conversation-presentation";

// Regras puras da busca na lista de conversas (AJUSTE-038; CHAT 22.01). O contrato não
// busca conversa pelo nome, então a comparação é aqui, só sobre as conversas que a pessoa
// já vê na lista. O colega vem do servidor (`searchChatDirectory`).

/**
 * O nome sem acento e sem caixa, como o servidor compara o dos colegas: lá, "ß" também é
 * "ss". Pontuação vira espaço: "recepcao turno" acha "Recepção — Turno da noite".
 */
function foldName(text) {
  return String(text ?? "")
    .normalize("NFKD")
    .replace(/\p{M}/gu, "")
    .replace(/[^\p{L}\p{N}]+/gu, " ")
    .trim()
    .toLowerCase()
    .replace(/ß/g, "ss");
}

/** O nome do colega, sem o "(inativo)" que a lista acrescenta, ou o do grupo ou canal. */
function searchNameOf(conversation) {
  return conversation.type === CONVERSATION_TYPE.DIRECT
    ? conversation.counterpart?.name
    : describeConversation(conversation).title;
}

/** As conversas com `term` no nome, na ordem recebida. */
export function conversationsNamed(conversations, term) {
  const searched = foldName(term);
  if (!searched) return [];

  return conversations.filter((conversation) => foldName(searchNameOf(conversation)).includes(searched));
}

/** Os colegas que não estão em nenhuma conversa 1 pra 1 da lista. */
export function colleaguesWithoutConversation(colleagues, conversations) {
  const known = new Set(conversations.map((conversation) => conversation.counterpart?.id).filter(Boolean));

  return colleagues.filter((profile) => !known.has(profile.id));
}
