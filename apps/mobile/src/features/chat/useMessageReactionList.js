import { useCallback, useEffect, useState } from "react";
import { listMessageReactions } from "@/services/chat/reactions-service";

// Quem reagiu a uma mensagem (SPEC-030, T026; cenário 1.3; CHAT 30.04): a aba
// "Todas" ou a de um emoji, por cursor, da reação mais recente para a mais
// antiga.
//
// Cada busca tem uma chave (mensagem, aba, `version` e o pedido de "tentar de
// novo"). Trocar de aba ou mudar `version` (as reações mudaram pelo evento em
// tempo real) começa uma lista nova; a resposta de uma chave antiga é
// descartada, e enquanto a chave atual não responde a lista está carregando.

/**
 * @param {string} conversationId
 * @param {string | null} messageId `null` enquanto a folha está fechada.
 * @param {{ roles?: string[], userId?: string }} context
 * @param {{ emoji?: string | null, version?: string, deps?: { listMessageReactions?: Function } }} [options]
 * @returns {{ status: "idle" | "loading" | "loadingMore" | "ready" | "error", summary: object[],
 *   items: object[], nextCursor: string | null, error: Error | null, reload: () => void, loadMore: () => void }}
 */
export default function useMessageReactionList(
  conversationId,
  messageId,
  context,
  { emoji = null, version = "", deps } = {},
) {
  const list = deps?.listMessageReactions ?? listMessageReactions;
  const [attempt, setAttempt] = useState(0);
  const [result, setResult] = useState({ key: null });
  const [moreKey, setMoreKey] = useState(null);
  const key = messageId ? [messageId, emoji ?? "", version, attempt].join("\u0000") : null;

  useEffect(() => {
    if (!key) return undefined;
    let active = true;

    list(conversationId, messageId, { emoji: emoji ?? undefined }, context).then(
      (page) => {
        if (active) {
          setResult({
            key,
            status: "ready",
            summary: page?.summary ?? [],
            items: page?.items ?? [],
            nextCursor: page?.nextCursor ?? null,
          });
        }
      },
      (error) => {
        if (active) setResult({ key, status: "error", error });
      },
    );

    return () => {
      active = false;
    };
  }, [key, list, conversationId, messageId, emoji, context]);

  const current = result.key === key && key ? result : null;

  const loadMore = useCallback(() => {
    if (!current || current.status !== "ready" || !current.nextCursor || moreKey === key) return;

    setMoreKey(key);
    list(conversationId, messageId, { emoji: emoji ?? undefined, cursor: current.nextCursor }, context).then(
      (page) => {
        setMoreKey(null);
        setResult((previous) =>
          previous.key === key
            ? {
                ...previous,
                summary: page?.summary ?? previous.summary,
                items: [...previous.items, ...(page?.items ?? [])],
                nextCursor: page?.nextCursor ?? null,
              }
            : previous,
        );
      },
      () => setMoreKey(null),
    );
  }, [current, moreKey, key, list, conversationId, messageId, emoji, context]);

  const reload = useCallback(() => setAttempt((value) => value + 1), []);

  let status = "idle";
  if (key) status = current ? (moreKey === key ? "loadingMore" : current.status) : "loading";

  return {
    status,
    summary: current?.summary ?? [],
    items: current?.items ?? [],
    nextCursor: current?.nextCursor ?? null,
    error: current?.status === "error" ? current.error : null,
    reload,
    loadMore,
  };
}
