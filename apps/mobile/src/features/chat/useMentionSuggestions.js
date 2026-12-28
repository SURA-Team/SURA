import { useEffect, useRef, useState } from "react";
import { listConversationParticipants } from "@/services/chat/chat-service";

// Participantes para a lista de menções (SPEC-030, T038; pesquisa R3): a
// primeira vez que um `@` é digitado na conversa, as páginas de
// `listConversationParticipants` são pedidas de 100 em 100, até 10 páginas, e
// a lista é filtrada no aparelho (`mentionSuggestions`). A regra de quem pode
// ser mencionado vale no servidor.

export const MENTION_PARTICIPANTS_PAGE_SIZE = 100;
export const MENTION_PARTICIPANTS_MAX_PAGES = 10;

async function loadParticipants(list, conversationId, context) {
  const items = [];
  let totalItems = 0;
  for (let page = 1; page <= MENTION_PARTICIPANTS_MAX_PAGES; page += 1) {
    const result = await list(
      conversationId,
      { page, pageSize: MENTION_PARTICIPANTS_PAGE_SIZE },
      context,
    );
    items.push(...(result?.items ?? []));
    totalItems = result?.pagination?.totalItems ?? items.length;
    if (!result?.pagination || page >= (result.pagination.totalPages ?? 1)) break;
  }

  return { items, totalItems };
}

/**
 * @param {string} conversationId
 * @param {{ active: boolean, context?: object, deps?: { listConversationParticipants?: Function } }} options
 *   `active`: um `@` está sendo digitado; antes disso, nada é pedido.
 * @returns {{ status: "idle" | "loading" | "ready" | "error", participants: object[], totalItems: number }}
 */
export default function useMentionSuggestions(conversationId, { active, context, deps } = {}) {
  const list = deps?.listConversationParticipants ?? listConversationParticipants;
  const [requested, setRequested] = useState(null);
  const [result, setResult] = useState({ conversationId: null });
  // O contexto mais recente, sem refazer a busca a cada render da tela.
  const contextRef = useRef(context);
  useEffect(() => {
    contextRef.current = context;
  });

  // Pede uma vez por conversa, na primeira menção digitada.
  if (active && conversationId && requested !== conversationId) setRequested(conversationId);

  useEffect(() => {
    if (!requested) return undefined;
    let current = true;

    loadParticipants(list, requested, contextRef.current).then(
      (loaded) => {
        if (current) setResult({ conversationId: requested, status: "ready", ...loaded });
      },
      () => {
        if (current) setResult({ conversationId: requested, status: "error" });
      },
    );

    return () => {
      current = false;
    };
  }, [requested, list]);

  if (requested !== conversationId) return { status: "idle", participants: [], totalItems: 0 };
  if (result.conversationId !== conversationId) {
    return { status: "loading", participants: [], totalItems: 0 };
  }

  return {
    status: result.status,
    participants: result.items ?? [],
    totalItems: result.totalItems ?? 0,
  };
}
