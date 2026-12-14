import { useCallback, useEffect, useRef, useState } from "react";
import { createLinkPreview } from "@/services/chat/chat-service";
import { LINK_PREVIEW_STATUS } from "@/services/chat/chat-types";
import { firstLink } from "./markdown";

// Prévia de link no campo de escrever (SPEC-032, T064 e T068; pesquisa, R5 e
// R14; N15 e N16 do plano).
//
// - O link é o primeiro do texto, pelo mesmo leitor do balão (`firstLink`); só
//   ele é pedido (cenário 2.6).
// - O pedido (`createLinkPreview`) sai 600 ms depois da última tecla, e só com
//   conexão (CHAT 32.09). Enquanto ele não volta, `status` é `loading`
//   (CHAT 32.05); depois, `ready` com `preview` (CHAT 32.06) ou `unavailable`,
//   só o link, sem erro (CHAT 32.08, cenário 2.2). Uma falha do pedido também
//   é `unavailable`: a prévia nunca impede o envio (ADR-051, item 4).
// - A resposta de um link que já não é o primeiro do texto é descartada.
// - `remove` tira a prévia, e ela não volta enquanto o link for o mesmo
//   (cenário 2.4, CHAT 32.06).
// - `takeForSend` diz que `linkPreviewId` vai no envio e limpa a prévia. Só a
//   prévia pronta, não removida e do primeiro link do texto enviado vai. Se
//   ela vence em menos de 60 segundos, é pedida de novo no toque (N15), e o
//   envio a espera no máximo o tempo da busca mais folga de rede (`LINK_PREVIEW_SEND_WAIT_MS`, 3 s):
//   se ela falha ou passa disso, a mensagem sai só com o link, e a resposta
//   tardia é descartada (decisão da Tech Lead de 2026-12-14; ADR-051, item
//   4). Com o
//   pedido em andamento, a mensagem sai na hora, sem `linkPreviewId`, e a
//   resposta que chegar depois é descartada, sem cancelar o pedido HTTP
//   (DEC-101 q1, N16).
//
// O servidor confere tudo de novo no envio (R9): a regra vale lá
// (constituição, princípio VIII). Nada fica guardado no aparelho (DEC-017 q4).

/** Espera depois da última tecla antes de pedir a prévia (N15). */
export const LINK_PREVIEW_DEBOUNCE_MS = 600;
/** Margem de validade: a prévia que vence antes disso é pedida de novo no envio (N15). */
export const LINK_PREVIEW_RENEW_MARGIN_MS = 60 * 1000;
/**
 * Teto da espera do envio pela prévia pedida de novo no toque: o tempo da
 * busca da página no servidor (N7, `CHAT_LINK_PREVIEW_PAGE_TIMEOUT_SECONDS`).
 */
export const LINK_PREVIEW_SEND_WAIT_MS = 3000;

/** Situação da prévia no campo de escrever. */
export const LINK_PREVIEW_DRAFT_STATUS = Object.freeze({
  /** Sem link, sem conexão, removida ou ainda na espera de 600 ms. */
  IDLE: "idle",
  LOADING: "loading",
  READY: "ready",
  UNAVAILABLE: "unavailable",
});

const IDLE_STATE = Object.freeze({
  url: null,
  status: LINK_PREVIEW_DRAFT_STATUS.IDLE,
  preview: null,
  expiresAt: null,
});

function stateFromResult(url, result) {
  if (result?.status === LINK_PREVIEW_STATUS.READY && result.preview?.id) {
    return {
      url,
      status: LINK_PREVIEW_DRAFT_STATUS.READY,
      preview: result.preview,
      expiresAt: result.expiresAt ?? null,
    };
  }

  return { ...IDLE_STATE, url, status: LINK_PREVIEW_DRAFT_STATUS.UNAVAILABLE };
}

function expiresSoon(expiresAt, now) {
  const time = Date.parse(expiresAt ?? "");

  return !Number.isFinite(time) || time - now < LINK_PREVIEW_RENEW_MARGIN_MS;
}

/**
 * @param {string} text o texto do campo de escrever, como foi escrito.
 * @param {{ isOffline?: boolean, context?: { roles?: string[], userId?: string },
 *   now?: () => number }} [options] `isOffline` da conexão em tempo real;
 *   `context`, quem pergunta, só para o mock.
 * @returns {{ link: string | null, status: string, preview: object | null,
 *   remove: () => void, takeForSend: (body: string) => Promise<string | null> }}
 */
export default function useLinkPreviewDraft(text, { isOffline = false, context, now = Date.now } = {}) {
  const link = firstLink(text ?? "");
  const [state, setState] = useState(IDLE_STATE);
  const [removedUrl, setRemovedUrl] = useState(null);
  // Cada toque em enviar muda este número: se o texto fica no campo (envio
  // recusado), o efeito abaixo volta a pedir a prévia do mesmo link.
  const [sendCount, setSendCount] = useState(0);
  // Cada pedido leva um número; a resposta só vale se ele ainda é o atual.
  const requestRef = useRef(0);
  // Os valores da última renderização, para os efeitos e os toques. Este
  // efeito vem antes dos outros, que o leem já atualizado.
  const stateRef = useRef(state);
  const contextRef = useRef(context);
  const nowRef = useRef(now);
  useEffect(() => {
    stateRef.current = state;
    contextRef.current = context;
    nowRef.current = now;
  });

  const request = useCallback((url) => {
    requestRef.current += 1;
    const requestId = requestRef.current;

    return createLinkPreview({ url }, contextRef.current).then(
      (result) => (requestRef.current === requestId ? stateFromResult(url, result) : null),
      () => (requestRef.current === requestId ? stateFromResult(url, null) : null),
    );
  }, []);

  // O link mudou ou sumiu: a prévia antiga sai, e a resposta dela é descartada.
  // A remoção vale só para o link removido.
  useEffect(() => {
    if (stateRef.current.url === link) return;

    requestRef.current += 1;
    setState(IDLE_STATE);
    setRemovedUrl((removed) => (removed === link ? removed : null));
  }, [link]);

  // 600 ms depois da última tecla, pede a prévia do link que ainda não tem.
  useEffect(() => {
    if (!link || isOffline || removedUrl === link) return undefined;
    if (stateRef.current.url === link) return undefined;

    const timer = setTimeout(() => {
      setState({ ...IDLE_STATE, url: link, status: LINK_PREVIEW_DRAFT_STATUS.LOADING });
      request(link).then((next) => {
        if (next) setState(next);
      });
    }, LINK_PREVIEW_DEBOUNCE_MS);

    return () => clearTimeout(timer);
  }, [isOffline, link, removedUrl, request, sendCount, text]);

  const remove = useCallback(() => {
    const { url } = stateRef.current;
    if (!url) return;

    requestRef.current += 1;
    setRemovedUrl(url);
    setState(IDLE_STATE);
  }, []);

  const takeForSend = useCallback(
    async (body) => {
      const current = stateRef.current;
      const sentLink = firstLink(body ?? "");
      // Descarta o pedido em andamento e a prévia: o campo fica limpo.
      requestRef.current += 1;
      setState(IDLE_STATE);
      setRemovedUrl(null);
      setSendCount((count) => count + 1);

      if (
        current.status !== LINK_PREVIEW_DRAFT_STATUS.READY ||
        !sentLink ||
        current.url !== sentLink
      ) {
        return null;
      }

      if (!expiresSoon(current.expiresAt, nowRef.current())) return current.preview.id;

      // Vence em menos de 60 segundos: pedida de novo no toque em enviar (N15).
      // O resultado é desta mensagem, e não do campo, que já pode ter outro texto.
      // A espera tem teto: passado ele, sai sem prévia, sem cancelar o pedido.
      let timer;
      const ceiling = new Promise((resolve) => {
        timer = setTimeout(() => resolve(null), LINK_PREVIEW_SEND_WAIT_MS);
      });
      try {
        const result = await Promise.race([
          createLinkPreview({ url: sentLink }, contextRef.current),
          ceiling,
        ]);
        const renewed = stateFromResult(sentLink, result);

        return renewed.status === LINK_PREVIEW_DRAFT_STATUS.READY ? renewed.preview.id : null;
      } catch {
        return null;
      } finally {
        clearTimeout(timer);
      }
    },
    [],
  );

  const visible = state.url === link ? state : IDLE_STATE;

  return { link, status: visible.status, preview: visible.preview, remove, takeForSend };
}
