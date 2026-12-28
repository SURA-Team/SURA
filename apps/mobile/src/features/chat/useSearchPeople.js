import { useCallback, useEffect, useRef, useState } from "react";
import { listConversations } from "@/services/chat/chat-service";
import { CHAT_MAX_PAGE_SIZE, SEARCH_QUERY_MIN_LENGTH } from "@/services/chat/chat-types";
import { listMessageCategories } from "@/services/chat/saved-messages-service";
import { listSearchPeople } from "@/services/chat/search-service";
import { describeConversation } from "./conversation-presentation";
import { normalizeSearchText } from "./search-model";

// Opções da folha de filtros da busca (SPEC-033, T040; CHAT 33.05; plano, N9):
//
// - "Pessoa": `listSearchPeople`, só quem esteve nas conversas da pessoa
//   enquanto ela podia lê-las (cenário 3.6). Com 2 caracteres ou mais,
//   pergunta pelo nome; sem eles, a lista toda, pelo nome. A resposta de um
//   termo que já mudou é descartada.
// - "Conversa": as conversas de `listConversations`, inclusive as de que a
//   pessoa saiu (SPEC-026). A solicitação ainda não aceita não é opção
//   (pesquisa, R10).
// - "Categoria": as categorias pessoais de `GET /chat/categories` (SPEC-034).
//   Fixadas e favoritas ficam fora enquanto a PO não responde a pendência 2
//   do plano.
//
// Tudo fica só na memória da folha (DEC-017 q4).

/** O termo que vai ao servidor: vazio com menos de 2 caracteres. */
export function peopleSearchTermOf(text) {
  const term = normalizeSearchText(text);

  return Array.from(term).length >= SEARCH_QUERY_MIN_LENGTH ? term : "";
}

/**
 * Pessoas do filtro: `{ items, isLoading, error, hasMore, loadMore, reload }`.
 *
 * @param {string} text o que a pessoa digitou na busca do campo "Pessoa".
 * @param {{ roles?: string[], userId?: string }} context quem pergunta.
 * @param {{ enabled?: boolean, deps?: object }} [options]
 */
export default function useSearchPeople(text, context, { enabled = true, deps } = {}) {
  const fetchPeople = deps?.listSearchPeople ?? listSearchPeople;
  const term = peopleSearchTermOf(text);
  const [attempt, setAttempt] = useState(0);
  const key = `${attempt}|${term}`;
  // A primeira página do termo `key`; com outra chave, ela ainda está chegando.
  const [first, setFirst] = useState({ key: null, items: [], nextCursor: null, error: null });
  const [more, setMore] = useState({ key: null, items: [], nextCursor: null, isLoading: false, error: null });
  const generation = useRef(0);

  useEffect(() => {
    if (!enabled) return undefined;

    generation.current += 1;
    const current = generation.current;
    fetchPeople({ search: term || undefined }, context).then(
      (page) => {
        if (current === generation.current) {
          setFirst({ key, items: page?.items ?? [], nextCursor: page?.nextCursor ?? null, error: null });
        }
      },
      (error) => {
        if (current === generation.current) setFirst({ key, items: [], nextCursor: null, error });
      },
    );

    return () => {
      generation.current += 1;
    };
  }, [context, enabled, fetchPeople, key, term]);

  const isCurrent = first.key === key;
  const extra = isCurrent && more.key === key ? more : null;
  const items = isCurrent ? [...first.items, ...(extra?.items ?? [])] : [];
  const nextCursor = isCurrent ? (extra ? extra.nextCursor : first.nextCursor) : null;
  const isLoadingMore = Boolean(extra?.isLoading);

  const loadMore = useCallback(async () => {
    if (!nextCursor || isLoadingMore) return;

    const current = generation.current;
    const loaded = extra?.items ?? [];
    setMore({ key, items: loaded, nextCursor, isLoading: true, error: null });
    try {
      const page = await fetchPeople({ search: term || undefined, cursor: nextCursor }, context);
      if (current !== generation.current) return;
      const seen = new Set([...first.items, ...loaded].map((person) => person.id));
      setMore({
        key,
        items: [...loaded, ...(page?.items ?? []).filter((person) => !seen.has(person.id))],
        nextCursor: page?.nextCursor ?? null,
        isLoading: false,
        error: null,
      });
    } catch (error) {
      if (current !== generation.current) return;
      setMore({ key, items: loaded, nextCursor, isLoading: false, error });
    }
  }, [context, extra, fetchPeople, first.items, isLoadingMore, key, nextCursor, term]);

  return {
    items,
    nextCursor,
    isLoading: enabled && (!isCurrent || isLoadingMore),
    error: isCurrent ? (extra?.error ?? first.error) : null,
    hasMore: Boolean(nextCursor),
    loadMore,
    reload: () => setAttempt((value) => value + 1),
  };
}

/**
 * Conversas e categorias da folha: `{ conversations, categories, isLoading,
 * error }`, com `conversations` como `{ id, title }` e `categories` como
 * `{ id, name }`. Busca uma vez por abertura da folha.
 */
export function useSearchFilterChoices(context, { enabled = true, deps } = {}) {
  const fetchConversations = deps?.listConversations ?? listConversations;
  const fetchCategories = deps?.listMessageCategories ?? listMessageCategories;
  const [state, setState] = useState({ conversations: [], categories: [], loaded: false, error: null });

  useEffect(() => {
    if (!enabled) return undefined;

    let isCurrent = true;

    async function load() {
      const conversations = [];
      let cursor;
      do {
        const page = await fetchConversations({ cursor, limit: CHAT_MAX_PAGE_SIZE }, context);
        conversations.push(...(page?.items ?? []));
        cursor = page?.nextCursor ?? undefined;
      } while (cursor);
      const categories = await fetchCategories(context);

      return {
        conversations: conversations.map((conversation) => ({
          id: conversation.id,
          title: describeConversation(conversation).title,
        })),
        categories: (categories?.items ?? []).map(({ id, name }) => ({ id, name })),
      };
    }

    load().then(
      (choices) => {
        if (isCurrent) setState({ ...choices, loaded: true, error: null });
      },
      (error) => {
        if (isCurrent) setState({ conversations: [], categories: [], loaded: true, error });
      },
    );

    return () => {
      isCurrent = false;
    };
  }, [context, enabled, fetchCategories, fetchConversations]);

  const { loaded, ...choices } = state;
  return { ...choices, isLoading: enabled && !loaded };
}
