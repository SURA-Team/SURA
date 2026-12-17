import { isKnownMessageKind } from "@/features/chat/message-change-model";
import { canOpenMessageInfo, MESSAGE_INFO_ONLY_OWN_NOTE } from "@/features/chat/message-info-model";
import { CONVERSATION_TYPE } from "@/services/chat/chat-types";

/** Id da seção da SPEC-025 no menu de ações (plano da SPEC-034, N15; decisão D9). */
export const MESSAGE_INFO_SECTION_ID = "message-info";

/**
 * A seção "Informações da mensagem" (SPEC-025, T047; CHAT 25.07), no formato de
 * seções do menu de ações:
 *
 * - a própria mensagem no grupo: o item "Informações da mensagem", que chama
 *   `onOpenInfo` com a mensagem;
 * - a mensagem de outra pessoa no grupo: só a nota do CHAT 25.07;
 * - a conversa 1 pra 1, o canal, a mensagem excluída e a de `kind`
 *   desconhecido: nada.
 *
 * Quem vê a lista é conferido de novo pelo servidor (FR-007).
 *
 * @param {object | null} message
 * @param {{ conversation?: object, viewerId?: string, onOpenInfo?: (message: object) => void }} options
 */
export function messageInfoSectionOf(message, { conversation, viewerId, onOpenInfo } = {}) {
  const section = { id: MESSAGE_INFO_SECTION_ID, items: [] };
  if (!message || message.deletion || !isKnownMessageKind(message)) return section;
  if (conversation?.type !== CONVERSATION_TYPE.GROUP) return section;

  if (canOpenMessageInfo(message, { conversation, viewerId })) {
    if (onOpenInfo) {
      section.items.push({ id: "info", icon: "info", label: "Informações da mensagem", onPress: onOpenInfo });
    }
  } else {
    section.note = MESSAGE_INFO_ONLY_OWN_NOTE;
  }

  return section;
}
