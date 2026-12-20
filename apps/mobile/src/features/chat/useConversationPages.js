import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import useServiceLoad from "@/hooks/useServiceLoad";
import { getConversation, listConversations } from "@/services/chat/chat-service";
import { CHAT_MESSAGE_PREVIEW_MAX_LENGTH, REALTIME_EVENT } from "@/services/chat/chat-types";
import { realtimeClient } from "@/services/chat/realtime/realtime-client";
import {
  hasRecentInteraction,
  subscribeUserInteraction,
} from "@/services/chat/realtime/user-activity";
import { mergeConversationPages } from "./conversation-presentation";
import { plainText } from "./markdown";
import { applyUpdatedPreviews } from "./message-change-model";
import { isThreadReply } from "./reply-model";
import { isConversationOpen } from "./open-conversation";
import useUnreadCounters from "./useUnreadCounters";

/**
 * `MessagePreview` a partir do `Message` do evento, como o servidor a monta:
 * sem os símbolos de marcação, com o corte de 200 depois da limpeza (SPEC-032,
 * T086; cenário 1.7).
 */
function previewFromMessage(message) {
  return {
    id: message.id,
    seq: message.seq,
    authorId: message.author?.id,
    authorName: message.author?.name,
    // SPEC-030: o tipo vai junto, para a prévia da figurinha (`previewOf`).
    ...(message.kind ? { kind: message.kind } : {}),
    // SPEC-029: o evento já traz só os anexos que quem lê recebe.
    ...(message.attachments?.length ? { attachmentCount: message.attachments.length } : {}),
    body: Array.from(plainText(message.body ?? "")).slice(0, CHAT_MESSAGE_PREVIEW_MAX_LENGTH).join(""),
    createdAt: message.createdAt,
  };
}

/**
 * Aplica o que chegou em tempo real sobre a lista do servidor e a ordena pela
 * última atividade, da mais recente para a mais antiga. A atualização vale só
 * enquanto é mais nova que a resposta do servidor (`lastSeq`).
 */
function applyRealtime(items, updates, arrivals) {
  const known = new Set(items.map((item) => item.id));
  const merged = [...arrivals.filter((item) => !known.has(item.id)), ...items].map((item) => {
    const update = updates.get(item.id);

    return update && update.lastSeq > (item.lastSeq ?? 0) ? { ...item, ...update } : item;
  });

  if (updates.size === 0 && arrivals.length === 0) return merged;

  // `sort` é estável: conversas com a mesma atividade mantêm a ordem da API.
  return merged.sort(
    (a, b) => (Date.parse(b.lastActivityAt) || 0) - (Date.parse(a.lastActivityAt) || 0),
  );
}

/**
 * Lista de conversas paginada por cursor (`listConversations`), na ordem da
 * API: da atividade mais recente para a mais antiga.
 *
 * A primeira página é pedida de novo a cada foco, e as páginas seguintes vêm
 * com `loadMore`. Quando a primeira página muda, as seguintes são descartadas,
 * porque o cursor pertence à lista que a gerou. Tudo fica só na memória da
 * tela: nada do Chat é guardado no aparelho (DEC-017 q4).
 *
 * Em tempo real (SPEC-024, cenário 1.2; pesquisa, R5 e R9): `message.created`
 * sobe a conversa ao topo, com a prévia, e marca não lida, sem consultar o
 * servidor, menos na conversa aberta e na mensagem do próprio colaborador. A
 * conversa que ainda não estava na lista é buscada (`getConversation`) só com
 * interação dentro de `sessionInactivityTimeout`; senão, na próxima interação.
 * Ao reconectar e ao voltar ao primeiro plano, a primeira página é buscada de
 * novo.
 *
 * @param {{ roles?: string[], userId?: string }} context quem pergunta; só o
 *   mock o usa.
 */
export default function useConversationPages(context) {
  // SPEC-031 (T021): ordem de chegada dos `message.updated` e, por página, a
  // ordem do último que chegou antes de o pedido sair.
  const updateOrderRef = useRef({ last: 0, byMessage: new Map(), byPage: new WeakMap() });
  const { data: firstPage, error, isLoading, reload } = useServiceLoad(
    useCallback(() => {
      const order = updateOrderRef.current;
      const before = order.last;

      return listConversations({}, context).then((page) => {
        if (page && typeof page === "object") order.byPage.set(page, before);
        return page;
      });
    }, [context]),
    { onFocus: true },
  );
  const [more, setMore] = useState({ base: null, items: [], nextCursor: null, isLoading: false, error: null });
  const [updates, setUpdates] = useState(() => new Map());
  const [arrivals, setArrivals] = useState([]);

  const current = more.base === firstPage ? more : null;
  const pagedItems = useMemo(
    () => (firstPage ? mergeConversationPages(firstPage.items ?? [], current?.items ?? []) : []),
    [current?.items, firstPage],
  );
  // SPEC-028 (T014): `unreadCount` e `mute` de cada linha, com o que chegou
  // em tempo real, e o total da aba (`useUnreadCounters`).
  const { items: countedItems, unreadTotal } = useUnreadCounters(context, pagedItems);
  // SPEC-031 (T021): as mensagens editadas ou excluídas, pelo `id`.
  const [updatedMessages, setUpdatedMessages] = useState(() => new Map());
  const items = useMemo(
    () =>
      firstPage
        ? applyUpdatedPreviews(applyRealtime(countedItems, updates, arrivals), updatedMessages)
        : [],
    [arrivals, countedItems, firstPage, updates, updatedMessages],
  );
  const nextCursor = current?.nextCursor ?? (current ? null : firstPage?.nextCursor ?? null);
  const isLoadingMore = Boolean(current?.isLoading);

  // Os assinantes dos eventos leem a lista mais recente por aqui.
  const knownIdsRef = useRef(new Set());
  useEffect(() => {
    knownIdsRef.current = new Set(items.map((item) => item.id));
  }, [items]);

  useEffect(() => {
    const viewerId = context?.userId;
    const requested = new Set();
    let deferred = new Set();
    let active = true;

    function fetchArrival(conversationId) {
      if (requested.has(conversationId)) return;
      if (!hasRecentInteraction()) {
        deferred.add(conversationId);
        return;
      }

      requested.add(conversationId);
      getConversation(conversationId, context).then(
        (conversation) => {
          if (active) {
            setArrivals((list) => [...list.filter((item) => item.id !== conversation.id), conversation]);
          }
        },
        () => requested.delete(conversationId),
      );
    }

    function handleEvent(event) {
      if (event?.type !== REALTIME_EVENT.MESSAGE_CREATED) return;

      const message = event.data?.message;
      if (!message?.conversationId) return;
      // SPEC-030 (N7): a resposta em thread não entra na prévia nem no `hasUnread`.
      if (isThreadReply(message)) return;

      const update = {
        lastSeq: message.seq,
        lastActivityAt: message.createdAt,
        lastMessage: previewFromMessage(message),
        hasUnread: message.author?.id !== viewerId && !isConversationOpen(message.conversationId),
      };
      setUpdates((latest) => {
        const previous = latest.get(message.conversationId);
        if (previous && previous.lastSeq >= update.lastSeq) return latest;

        const next = new Map(latest);
        next.set(message.conversationId, update);
        return next;
      });

      if (!knownIdsRef.current.has(message.conversationId)) fetchArrival(message.conversationId);
    }

    function handleInteraction() {
      if (deferred.size === 0) return;

      const pending = deferred;
      deferred = new Set();
      for (const conversationId of pending) fetchArrival(conversationId);
    }

    const unsubscribers = [
      realtimeClient.subscribeEvents(handleEvent),
      realtimeClient.subscribeResync(reload),
      subscribeUserInteraction(handleInteraction),
    ];

    return () => {
      active = false;
      for (const unsubscribe of unsubscribers) unsubscribe();
    };
  }, [context, reload]);

  // SPEC-031 (T021; pesquisa, R12): `message.updated` da última mensagem troca
  // a prévia, sem consultar o servidor. A lista nova do servidor já vem com a
  // prévia certa, então saem as trocas que chegaram antes de o pedido dela
  // sair; as que chegaram durante o pedido podem ser mais novas que ela e ficam.
  useEffect(() => {
    const order = updateOrderRef.current;
    const before = order.byPage.get(firstPage) ?? Infinity;

    setUpdatedMessages((latest) => {
      const kept = new Map([...latest].filter(([id]) => (order.byMessage.get(id) ?? 0) > before));
      return kept.size === latest.size ? latest : kept;
    });
  }, [firstPage]);
  useEffect(
    () =>
      realtimeClient.subscribeMessageUpdated((message) => {
        const order = updateOrderRef.current;
        order.last += 1;
        order.byMessage.set(message.id, order.last);
        setUpdatedMessages((latest) => new Map(latest).set(message.id, message));
      }),
    [],
  );

  const loadMore = useCallback(async () => {
    const base = firstPage;
    const pending = more.base === base ? more : { base, items: [], nextCursor: base?.nextCursor ?? null };
    const cursor = pending.nextCursor;

    if (!base || !cursor || pending.isLoading) return;

    setMore({ ...pending, base, isLoading: true, error: null });

    try {
      const page = await listConversations({ cursor }, context);

      // Se a lista recarregou enquanto a página chegava, `base` deixa de ser a
      // primeira página: o resultado não substitui o estado da lista nova e,
      // se ficar, é ignorado na renderização.
      setMore((latest) =>
        latest.base === base
          ? {
              base,
              items: mergeConversationPages(pending.items, page.items ?? []),
              nextCursor: page.nextCursor ?? null,
              isLoading: false,
              error: null,
            }
          : latest,
      );
    } catch (caught) {
      setMore((latest) =>
        latest.base === base ? { ...pending, base, isLoading: false, error: caught } : latest,
      );
    }
  }, [context, firstPage, more]);

  return {
    items,
    error,
    isLoading,
    reload,
    hasMore: Boolean(nextCursor),
    isLoadingMore,
    loadMoreError: current?.error ?? null,
    loadMore,
    unreadTotal,
  };
}
