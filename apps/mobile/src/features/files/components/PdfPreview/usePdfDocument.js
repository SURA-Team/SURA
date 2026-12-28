import { useCallback, useEffect, useRef, useState } from "react";
import { downloadFileBytes } from "@/services/files/files-service";
import { loadViewerPage } from "./viewer-page";

/**
 * Parte comum do visualizador de PDF: baixa o documento para a memória, carrega a
 * página local e interpreta as mensagens dela. Os bytes saem da memória ao serem
 * entregues ou quando o componente sai da tela, como ao expirar o acesso (FR-016).
 *
 * @param {string} url URL assinada de leitura.
 * @param {() => void} onError falha ao baixar ou ao abrir o documento.
 * @returns {{ html: string | null, bytesRef: { current: Uint8Array | null },
 *   position: { page: number, pages: number } | null, fail: () => void,
 *   readMessage: (text: unknown) => string | null }} `position` é `null` até o
 *   documento abrir; `readMessage` devolve o tipo da mensagem da página.
 */
export default function usePdfDocument(url, onError) {
  const [html, setHtml] = useState(null);
  const [position, setPosition] = useState(null);
  const bytesRef = useRef(null);
  const onErrorRef = useRef(onError);

  useEffect(() => {
    onErrorRef.current = onError;
  }, [onError]);

  const fail = useCallback(() => {
    bytesRef.current = null;
    onErrorRef.current?.();
  }, []);

  useEffect(() => {
    let isCurrent = true;
    const controller = new AbortController();

    Promise.all([loadViewerPage(), downloadFileBytes(url, { signal: controller.signal })])
      .then(([page, bytes]) => {
        if (!isCurrent) return;
        bytesRef.current = bytes;
        setHtml(page);
      })
      .catch(() => {
        if (isCurrent) fail();
      });

    return () => {
      isCurrent = false;
      controller.abort();
      bytesRef.current = null;
    };
  }, [fail, url]);

  const readMessage = useCallback(
    (text) => {
      let message;
      try {
        message = JSON.parse(text);
      } catch {
        return null;
      }
      if (message?.type === "failed") fail();
      if (message?.type === "page" && message.page > 0 && message.pages >= message.page) {
        setPosition({ page: message.page, pages: message.pages });
      }
      return message?.type ?? null;
    },
    [fail],
  );

  return { html, bytesRef, position, fail, readMessage };
}
