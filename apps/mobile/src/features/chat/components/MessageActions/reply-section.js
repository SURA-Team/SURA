import { isKnownMessageKind } from "@/features/chat/message-change-model";
import { isThreadReply } from "@/features/chat/reply-model";

/** Id da seção da SPEC-030 (história 3) no menu de ações. */
export const REPLY_SECTION_ID = "reply";

/**
 * Seção "Responder citando" e "Responder em tópico" (SPEC-030, T054; CHAT
 * 30.01), no formato de seções do menu de ações. Aparece só para quem escreve
 * na conversa (`canWrite`, o mesmo do campo de escrever), o que deixa de fora
 * quem só lê o canal geral (cenário 3.6). A mensagem excluída, a de `kind`
 * desconhecido e a resposta em thread não têm a seção. O servidor recusa de
 * novo o que não vale (princípio VIII).
 *
 * @param {object | null} message
 * @param {{ canWrite?: boolean, onQuote?: (message: object) => void,
 *   onOpenThread?: (message: object) => void }} options
 */
export function replySectionOf(message, { canWrite = false, onQuote, onOpenThread } = {}) {
  const section = { id: REPLY_SECTION_ID, items: [] };
  if (!canWrite || !message || message.deletion || !isKnownMessageKind(message) || isThreadReply(message)) {
    return section;
  }
  if (onQuote) section.items.push({ id: "quote", icon: "reply", label: "Responder citando", onPress: onQuote });
  if (onOpenThread) {
    section.items.push({ id: "thread", icon: "thread", label: "Responder em tópico", onPress: onOpenThread });
  }

  return section;
}
