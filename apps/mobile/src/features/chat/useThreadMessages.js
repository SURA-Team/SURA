import * as Crypto from "expo-crypto";
import { useCallback, useEffect, useRef, useState } from "react";
import { listThreadMessages, sendMessage } from "@/services/chat/chat-service";
import { REALTIME_EVENT } from "@/services/chat/chat-types";
import { MESSAGE_KIND } from "@/services/chat/message-change-types";
import { realtimeClient } from "@/services/chat/realtime/realtime-client";
import { sendFile } from "@/services/files/files-service";
import { isMessageRefusal, isSendableText, MESSAGE_STATUS, sendFailureOf } from "./message-model";
import { applyThreadCreated, applyThreadUpdated } from "./thread-model";
import { uploadAttachments } from "./useAttachmentUpload";
import { pendingAttachmentsOf, sendInputOf } from "./useConversationMessages";

// Thread de uma mensagem (SPEC-030, T053; cenário 3.4; CHAT 30.12 a 30.14).
//
// O armazém é separado da lista principal (N6): a raiz e as respostas vêm de
// `listThreadMessages`, por cursor, da mais antiga para a mais recente. As
// respostas novas chegam por `message.created` com `threadRootId` desta raiz, e
// a raiz e as respostas mudadas, por `message.updated`. O envio leva
// `threadRootId`; a resposta fica pendente até o servidor confirmar, e a falha
// que pode ser repetida mantém o mesmo `clientMessageId` (o servidor grava uma
// vez só).
//
// A figurinha e os anexos seguem o caminho da conversa (AJUSTE-010): os
// arquivos vão antes ao armazenamento, e a nova tentativa reaproveita os que já
// terminaram.

const DEFAULT_DEPS = Object.freeze({
  listThreadMessages: (...args) => listThreadMessages(...args),
  sendMessage: (...args) => sendMessage(...args),
  uploadFile: (...args) => sendFile(...args),
  randomUUID: () => Crypto.randomUUID(),
  subscribeEvents: (listener) => realtimeClient.subscribeEvents(listener),
  subscribeMessageUpdated: (listener) => realtimeClient.subscribeMessageUpdated(listener),
});

/**
 * @param {string} conversationId
 * @param {string | null} rootId `null` enquanto a thread está fechada.
 * @param {{ roles?: string[], userId?: string }} context
 * @param {{ deps?: object }} [options]
 */
export default function useThreadMessages(conversationId, rootId, context, { deps: overrides } = {}) {
  const depsRef = useRef({ ...DEFAULT_DEPS, ...overrides });
  const [attempt, setAttempt] = useState(0);
  const [state, setState] = useState({ key: null });
  const [pending, setPending] = useState([]);
  const [moreStatus, setMoreStatus] = useState("idle");
  const key = rootId ? `${conversationId}\u0000${rootId}\u0000${attempt}` : null;

  useEffect(() => {
    if (!key) return undefined;
    let active = true;
    const deps = depsRef.current;
    // Os eventos que chegam durante a carga esperam a página.
    const early = [];

    function apply(event) {
      setState((previous) => {
        if (previous.key !== key || previous.status !== "ready") return previous;
        if (event.type === "created") {
          const items = applyThreadCreated(previous.items, event.message, rootId);
          return items === previous.items ? previous : { ...previous, items };
        }
        const next = applyThreadUpdated(previous, event.message);
        return next.root === previous.root && next.items === previous.items
          ? previous
          : { ...previous, ...next };
      });
    }

    function receive(event) {
      if (event.message?.conversationId !== conversationId) return;
      if (event.type === "created") {
        // A confirmada sai da lista de pendentes.
        const clientMessageId = event.message.clientMessageId;
        if (clientMessageId) {
          setPending((list) => list.filter((item) => item.clientMessageId !== clientMessageId));
        }
      }
      if (early) early.push(event);
      apply(event);
    }

    const unsubscribers = [
      deps.subscribeEvents((event) => {
        if (event?.type === REALTIME_EVENT.MESSAGE_CREATED) {
          receive({ type: "created", message: event.data?.message });
        }
      }),
      deps.subscribeMessageUpdated((message) => receive({ type: "updated", message })),
    ];

    deps.listThreadMessages(conversationId, rootId, {}, context).then(
      (page) => {
        if (!active) return;
        let next = { root: page?.root ?? null, items: page?.items ?? [] };
        for (const event of early.splice(0)) {
          next =
            event.type === "created"
              ? { ...next, items: applyThreadCreated(next.items, event.message, rootId) }
              : applyThreadUpdated(next, event.message);
        }
        setState({ key, status: "ready", ...next, nextCursor: page?.nextCursor ?? null });
      },
      (error) => {
        if (active) setState({ key, status: "error", error });
      },
    );

    return () => {
      active = false;
      for (const unsubscribe of unsubscribers) unsubscribe();
    };
  }, [key, conversationId, rootId, context]);

  const current = state.key === key && key ? state : null;

  const reload = useCallback(() => setAttempt((value) => value + 1), []);

  const loadMore = useCallback(() => {
    if (!current || current.status !== "ready" || !current.nextCursor || moreStatus === "loading") return;

    setMoreStatus("loading");
    depsRef.current
      .listThreadMessages(conversationId, rootId, { cursor: current.nextCursor }, context)
      .then(
        (page) => {
          setMoreStatus("idle");
          setState((previous) => {
            if (previous.key !== key) return previous;
            let items = previous.items;
            for (const item of page?.items ?? []) items = applyThreadCreated(items, item, rootId);
            return { ...previous, items, nextCursor: page?.nextCursor ?? null };
          });
        },
        () => setMoreStatus("error"),
      );
  }, [current, moreStatus, conversationId, rootId, context, key]);

  const deliver = useCallback(
    (entry) => {
      const { clientMessageId } = entry;
      // `changes`: o que muda na pendente, ou a função que o calcula a partir dela.
      const change = (changes) =>
        setPending((list) =>
          list.map((item) =>
            item.clientMessageId === clientMessageId
              ? { ...item, ...(typeof changes === "function" ? changes(item) : changes) }
              : item,
          ),
        );
      const sendEntry = (ready) =>
        depsRef.current.sendMessage(conversationId, { ...sendInputOf(ready), threadRootId: rootId }, context).then(
          (message) => {
            setPending((list) => list.filter((item) => item.clientMessageId !== clientMessageId));
            setState((previous) =>
              previous.key === key && previous.status === "ready"
                ? { ...previous, items: applyThreadCreated(previous.items, message, rootId) }
                : previous,
            );
          },
          (error) => change({ status: MESSAGE_STATUS.FAILED, canRetry: sendFailureOf(error).canRetry }),
        );

      change({ status: MESSAGE_STATUS.SENDING, canRetry: false });
      if (!entry.attachments) {
        sendEntry(entry);
        return;
      }

      const changeFile = (index, changes) =>
        change((item) => ({
          attachments: item.attachments.map((file, position) => (position === index ? { ...file, ...changes } : file)),
        }));
      uploadAttachments(entry.attachments, context, { upload: depsRef.current.uploadFile, onItem: changeFile }).then(
        (fileIds) =>
          sendEntry({
            ...entry,
            attachments: entry.attachments.map((file, index) => ({ ...file, fileId: fileIds[index] })),
          }),
        // A recusa do arquivo (tipo, tamanho ou finalidade) não tem nova tentativa.
        (error) => change({ status: MESSAGE_STATUS.FAILED, canRetry: !isMessageRefusal(error) }),
      );
    },
    [conversationId, rootId, context, key],
  );

  /** Põe a resposta entre as pendentes e a envia, menos a recusada no aparelho. */
  const enqueue = useCallback(
    (content) => {
      const entry = {
        clientMessageId: depsRef.current.randomUUID(),
        threadRootId: rootId,
        createdAt: new Date().toISOString(),
        status: content.rejection ? MESSAGE_STATUS.FAILED : MESSAGE_STATUS.SENDING,
        canRetry: false,
        ...content,
      };
      setPending((list) => [...list, entry]);
      if (!entry.rejection) deliver(entry);

      return true;
    },
    [rootId, deliver],
  );

  /** Responde na thread. Devolve `false` quando o texto não pode ser enviado. */
  const send = useCallback(
    (body, { mentions } = {}) => {
      if (!rootId || !isSendableText(body)) return false;

      return enqueue({ body, ...(mentions?.length ? { mentions } : {}) });
    },
    [rootId, enqueue],
  );

  /** Responde com uma figurinha do pacote fixo. */
  const sendSticker = useCallback(
    (stickerId) => {
      if (!rootId || !stickerId) return false;

      return enqueue({ kind: MESSAGE_KIND.STICKER, body: null, sticker: { id: stickerId } });
    },
    [rootId, enqueue],
  );

  /** Responde com imagens, um documento ou um áudio, como `sendAttachments` da conversa. */
  const sendAttachments = useCallback(
    ({ kind, items, caption, rejection } = {}) => {
      if (!rootId || !kind || !items?.length) return false;

      return enqueue({
        kind,
        body: caption?.trim() ? caption : null,
        attachments: pendingAttachmentsOf(items),
        ...(rejection ? { rejection } : {}),
      });
    },
    [rootId, enqueue],
  );

  /** "Tentar novamente": o mesmo `clientMessageId`. */
  const retry = useCallback(
    (clientMessageId) => {
      const entry = pending.find((item) => item.clientMessageId === clientMessageId);
      if (entry?.canRetry) deliver(entry);
    },
    [pending, deliver],
  );

  return {
    status: current?.status ?? (key ? "loading" : "idle"),
    root: current?.root ?? null,
    items: current?.items ?? [],
    pending: pending.filter((item) => item.threadRootId === rootId),
    nextCursor: current?.nextCursor ?? null,
    moreStatus,
    error: current?.error ?? null,
    reload,
    loadMore,
    send,
    sendSticker,
    sendAttachments,
    retry,
  };
}
