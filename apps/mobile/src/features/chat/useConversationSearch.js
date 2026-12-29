import { useCallback, useMemo, useState } from "react";
import useServiceLoad from "@/hooks/useServiceLoad";
import { fetchAllConversations } from "./all-conversations";
import { LOAD_FAILURE, loadFailureOf, mergeConversationPages } from "./conversation-presentation";
import { colleaguesWithoutConversation, conversationsNamed } from "./conversation-search-model";
import useDirectorySearch from "./useDirectorySearch";

const NONE = Object.freeze([]);

/**
 * Busca na lista de conversas (AJUSTE-038): as conversas da pessoa com `term` no nome e
 * os colegas que não estão nelas.
 *
 * Com páginas da lista por carregar (`hasMore`), pede todas as conversas ao começar a
 * busca e a cada foco, como a lista. A conversa que está nas duas vale pela da lista, que
 * recebe o que chega em tempo real. Os colegas só aparecem com todas as conversas
 * conhecidas: antes disso, algum deles pode estar numa que ainda não chegou.
 *
 * A solicitação fica fora da lista de conversas (SPEC-023): quem a mandou aparece entre os
 * colegas, como em "Nova conversa", e o toque abre a solicitação.
 *
 * Sem conexão, nada é pedido: valem as conversas já carregadas. Tudo fica só na memória da
 * tela (DEC-017 q4).
 *
 * @param {string} term texto da busca, com 2 caracteres ou mais.
 * @param {{ roles?: string[], userId?: string }} context quem pergunta; só o mock o usa.
 * @param {{ items: object[], hasMore: boolean, isOffline: boolean }} list a lista na tela
 *   (`useConversationPages`).
 */
export default function useConversationSearch(term, context, { items, hasMore, isOffline }) {
  const needsAll = hasMore && !isOffline;
  const all = useServiceLoad(
    useCallback(() => fetchAllConversations(context), [context]),
    { enabled: needsAll, onFocus: true },
  );
  const directory = useDirectorySearch(term, context, { enabled: !isOffline });

  // Ajuste durante a renderização: no foco e na reconexão, a lista volta à primeira página.
  // A última completa vale até a busca ter todas, para o resultado não sumir da tela.
  const [lastComplete, setLastComplete] = useState(null);
  if (!hasMore && lastComplete !== items) setLastComplete(items);

  const others = all.data ?? lastComplete;
  const knowsAll = !hasMore || Boolean(others);
  const everyConversation = useMemo(
    () => (hasMore ? mergeConversationPages(items, others ?? NONE) : items),
    [hasMore, items, others],
  );
  const conversations = useMemo(
    () => conversationsNamed(everyConversation, term),
    [everyConversation, term],
  );

  const allError = needsAll && !knowsAll ? all.error : null;
  const isLoading = (needsAll && !knowsAll && all.isLoading) || directory.isLoading;
  const failures = [allError, directory.error].map(loadFailureOf).filter(Boolean);
  const showsColleagues = !isOffline && !isLoading && !directory.error && knowsAll;

  function failureOf() {
    if (isLoading || failures.length === 0) return null;

    return failures.includes(LOAD_FAILURE.OFFLINE) ? LOAD_FAILURE.OFFLINE : LOAD_FAILURE.ERROR;
  }

  function reload() {
    if (allError) all.reload();
    if (directory.error) directory.reload();
  }

  return {
    conversations,
    // Como na lista, o total só se conhece com todas as conversas.
    hasAllConversations: knowsAll,
    colleagues: showsColleagues ? colleaguesWithoutConversation(directory.items, everyConversation) : NONE,
    hasMoreColleagues: showsColleagues && directory.hasMore,
    directory,
    isLoading,
    failure: failureOf(),
    reload,
  };
}
