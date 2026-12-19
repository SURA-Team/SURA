import { useEffect, useRef } from "react";
import PdfFrame from "./PdfFrame";
import usePdfDocument from "./usePdfDocument";

/**
 * Pré-visualização de PDF na web (ARQ 01.24; SPEC-001, pesquisa R10): a mesma
 * página local do Android e do iOS, num `iframe` isolado, sem acesso à sessão do
 * aplicativo, sem navegação, sem pop-up e sem "baixar" (FR-019).
 */
export default function PdfPreview({ url, label, onError }) {
  const frameRef = useRef(null);
  const { html, bytesRef, position, readMessage } = usePdfDocument(url, onError);

  useEffect(() => {
    function handleMessage(event) {
      const page = frameRef.current?.contentWindow;
      if (!page || event.source !== page) return;
      if (readMessage(event.data) !== "next" || !bytesRef.current) return;

      const { buffer } = bytesRef.current;
      bytesRef.current = null;
      // O `iframe` isolado não tem origem própria, então o destino é "*"; a
      // mensagem só chega a esta janela. Os bytes são transferidos, não copiados.
      page.postMessage(buffer, "*", [buffer]);
    }

    window.addEventListener("message", handleMessage);
    return () => window.removeEventListener("message", handleMessage);
  }, [bytesRef, readMessage]);

  return (
    <PdfFrame position={position}>
      {html ? (
        <iframe
          ref={frameRef}
          referrerPolicy="no-referrer"
          sandbox="allow-scripts"
          srcDoc={html}
          style={{ border: 0, width: "100%", height: "100%" }}
          title={label}
        />
      ) : null}
    </PdfFrame>
  );
}
