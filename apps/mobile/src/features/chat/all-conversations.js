import { listConversations } from "@/services/chat/chat-service";
import { CHAT_MAX_PAGE_SIZE } from "@/services/chat/chat-types";

/**
 * Todas as conversas da pessoa, na ordem da API, em páginas de 100: para o filtro
 * "Conversa" da busca de mensagens (SPEC-033) e para achar uma conversa pelo nome na
 * lista (AJUSTE-038), porque o contrato não busca conversa pelo nome.
 *
 * @param {{ roles?: string[], userId?: string }} context quem pergunta; só o mock o usa.
 */
export async function fetchAllConversations(context, fetchPage = listConversations) {
  const conversations = [];
  let cursor;

  do {
    const page = await fetchPage({ cursor, limit: CHAT_MAX_PAGE_SIZE }, context);
    conversations.push(...(page?.items ?? []));
    cursor = page?.nextCursor ?? undefined;
  } while (cursor);

  return conversations;
}
