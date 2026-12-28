import { useCallback, useEffect, useState } from "react";
import { getMessageAttachmentUrl } from "@/services/chat/chat-service";
import { FILE_IN_QUARANTINE, MESSAGE_ATTACHMENT_STATUS } from "@/services/chat/chat-types";

// Endereço de leitura de um anexo do Chat (SPEC-029, T029; pesquisa, R8): a
// URL de 15 minutos de `getMessageAttachmentUrl`, pedida só para o anexo
// disponível e renovada quando vence. Fica só na memória, com o aplicativo
// aberto: nada do Chat é guardado no aparelho (DEC-017 q4). Sem conexão, o
// anexo já carregado continua visível enquanto a URL vale (CHAT 29.14).

// Margem antes do vencimento para pedir outra URL.
const RENEW_MARGIN_MS = 30 * 1000;

/** `messageId:attachmentId` → `{ url, expiresAt }`, só na memória. */
const cache = new Map();
/** Pedidos em andamento, para dois balões iguais não pedirem duas vezes. */
const inflight = new Map();

function keyOf(messageId, attachmentId) {
  return `${messageId}:${attachmentId}`;
}

function isValid(entry, now = Date.now()) {
  return Boolean(entry) && new Date(entry.expiresAt).getTime() - RENEW_MARGIN_MS > now;
}

/** Esquece as URLs guardadas na memória. Usado pelos testes e na saída da sessão. */
export function clearAttachmentUrls() {
  cache.clear();
  inflight.clear();
}

/**
 * A URL válida guardada na memória, ou `null`. Sem conexão, a URL vencida não
 * serve: a imagem some até a conexão voltar (pesquisa, R8).
 */
export function cachedAttachmentUrl(messageId, attachmentId, now = Date.now()) {
  const entry = cache.get(keyOf(messageId, attachmentId));
  return isValid(entry, now) ? entry.url : null;
}

/**
 * Pede a URL do anexo, ou devolve a guardada ainda válida.
 *
 * @returns {Promise<string>}
 */
export async function loadAttachmentUrl(conversationId, messageId, attachmentId, context, { fetchUrl } = {}) {
  const key = keyOf(messageId, attachmentId);
  const cached = cache.get(key);
  if (isValid(cached)) return cached.url;
  if (inflight.has(key)) return inflight.get(key);

  const request = (fetchUrl ?? getMessageAttachmentUrl)(conversationId, messageId, attachmentId, context)
    .then((result) => {
      cache.set(key, { url: result.url, expiresAt: result.expiresAt });
      return result.url;
    })
    .finally(() => inflight.delete(key));
  inflight.set(key, request);

  return request;
}

/**
 * Hook do balão: `{ url, status, reload }`, com `status` `idle`, `loading`,
 * `ready`, `verifying` (409 `FILE_IN_QUARANTINE`) ou `error`. Só pede para o
 * anexo `available`; `enabled` falso (sem conexão) não pede e usa só o que já
 * está na memória.
 *
 * A URL vem sempre do estado, nunca de uma leitura da memória durante o
 * render: o React Compiler (`reactCompiler` no `app.json`) memoriza chamadas
 * no render pelos argumentos, e a leitura da memória ficaria presa ao
 * primeiro resultado.
 */
export default function useAttachmentUrl({ conversationId, messageId, attachment, context, enabled = true }) {
  const attachmentId = attachment?.id;
  const available = attachment?.status === MESSAGE_ATTACHMENT_STATUS.AVAILABLE;
  const key = attachmentId && messageId ? keyOf(messageId, attachmentId) : null;
  // Resultado do último pedido, deste anexo: `{ key, url, status, expiresAt }`.
  // Começa pela URL ainda válida na memória, que vale mesmo sem conexão (CHAT 29.14).
  const [result, setResult] = useState(() => readyFromCache(key, available));
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    if (!key || !available) return undefined;

    let active = true;
    let timer = null;
    const schedule = (expiresAt) => {
      // Com conexão, renova antes de vencer; sem conexão, a URL vencida some
      // até a conexão voltar (pesquisa, R8).
      const wait = new Date(expiresAt).getTime() - RENEW_MARGIN_MS - Date.now();
      if (!Number.isFinite(wait) || wait <= 0) return;
      timer = setTimeout(() => {
        if (!active) return;
        if (enabled) load();
        else setResult(null);
      }, wait + 1000);
    };
    const load = () =>
      loadAttachmentUrl(conversationId, messageId, attachmentId, context).then(
        (url) => {
          if (!active) return;
          const expiresAt = cache.get(key)?.expiresAt ?? null;
          setResult({ key, url, status: "ready", expiresAt });
          schedule(expiresAt);
        },
        (error) => {
          if (!active) return;
          setResult({ key, url: null, status: error?.code === FILE_IN_QUARANTINE ? "verifying" : "error", expiresAt: null });
        },
      );

    if (enabled) {
      load();
    } else {
      const cached = readyFromCache(key, available);
      if (cached) schedule(cached.expiresAt);
    }

    return () => {
      active = false;
      if (timer) clearTimeout(timer);
    };
  }, [key, conversationId, messageId, attachmentId, available, context, enabled, attempt]);

  const reload = useCallback(() => setAttempt((value) => value + 1), []);

  if (result?.key === key && result.status === "ready" && result.url) return { url: result.url, status: "ready", reload };
  if (result?.key === key && result.status !== "ready") return { url: null, status: result.status, reload };
  if (!key || !available || !enabled) return { url: null, status: "idle", reload };

  return { url: null, status: "loading", reload };
}

/** O resultado pronto da URL ainda válida na memória, ou `null`. */
function readyFromCache(key, available) {
  if (!key || !available) return null;
  const entry = cache.get(key);
  return isValid(entry) ? { key, url: entry.url, status: "ready", expiresAt: entry.expiresAt } : null;
}
