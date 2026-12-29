import { listConversationRequests } from "@/services/chat/chat-service";
import { CHAT_SEARCH_MAX_LENGTH, REQUEST_FOLDER } from "@/services/chat/chat-types";
import { fetchAllConversations } from "./all-conversations";

/**
 * A conversa 1 pra 1 que já existe com `profile`, na lista ou em Solicitações, mesmo
 * arquivada: `{ id }`, ou `null` se não há.
 *
 * É para a pessoa de perfil restrito (SPEC-023). Sem conversa com ela, o servidor recusaria
 * `openDirectConversation`, e a recusa entra na auditoria como acesso negado (RN-AUTH-28).
 * Tocar num colega não é uma tentativa de acesso; por isso, o aplicativo procura em vez de
 * tentar abrir. Ficam fora das listas, e levam à orientação, a conversa que ela abriu e em
 * que ninguém escreveu e a solicitação que quem toca excluiu.
 *
 * @param {{ id: string, name: string }} profile
 * @param {{ roles?: string[], userId?: string }} context quem abre; só o mock o usa.
 */
export async function findConversationWith(profile, context) {
  const search = profile.name.slice(0, CHAT_SEARCH_MAX_LENGTH);
  const [conversations, inbox, archived] = await Promise.all([
    fetchAllConversations(context),
    listConversationRequests({ folder: REQUEST_FOLDER.INBOX, search }, context),
    listConversationRequests({ folder: REQUEST_FOLDER.ARCHIVED, search }, context),
  ]);
  const conversation = conversations.find(({ counterpart }) => counterpart?.id === profile.id);
  const request = [...inbox.items, ...archived.items].find(({ sender }) => sender?.id === profile.id);
  const id = conversation?.id ?? request?.conversationId;

  return id ? { id } : null;
}
