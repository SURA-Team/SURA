import { useRef } from "react";
import { StyleSheet } from "react-native";
import { WebView } from "react-native-webview";
import PdfFrame from "./PdfFrame";
import usePdfDocument from "./usePdfDocument";

// Bytes por parte entregue à página. Múltiplo de 3: cada parte vira base64 sem
// preenchimento no meio.
export const CHUNK_BYTES = 3 * 256 * 1024;
const ENCODE_STEP = 0x8000;

function toBase64(bytes) {
  let binary = "";
  for (let start = 0; start < bytes.length; start += ENCODE_STEP) {
    binary += String.fromCharCode.apply(null, bytes.subarray(start, start + ENCODE_STEP));
  }
  return btoa(binary);
}

/** Só a página local abre: link nenhum sai dela, nem para o navegador do aparelho. */
export function isViewerRequest({ url }) {
  return url === "about:blank";
}

/**
 * Pré-visualização de PDF no Android e no iOS (ARQ 01.24; SPEC-001, FR-018 e
 * pesquisa R10): o PDF.js numa página local dentro da WebView, sem cache, sem
 * navegação e sem "baixar" (FR-019). Na web, `index.web.jsx`.
 *
 * @param {string} url URL assinada de leitura.
 * @param {string} label nome lido pelo leitor de tela.
 * @param {() => void} onError falha ao baixar ou ao abrir o documento.
 */
export default function PdfPreview({ url, label, onError }) {
  const webViewRef = useRef(null);
  const offsetRef = useRef(0);
  const { html, bytesRef, position, fail, readMessage } = usePdfDocument(url, onError);

  // A página pede cada parte depois de guardar a anterior, para 25 MB não
  // irem de uma vez pela ponte.
  function sendNextChunk() {
    const bytes = bytesRef.current;
    if (!bytes) return;

    if (offsetRef.current >= bytes.length) {
      bytesRef.current = null;
      webViewRef.current?.injectJavaScript("window.suraPdf.open(); true;");
      return;
    }
    const chunk = bytes.subarray(offsetRef.current, offsetRef.current + CHUNK_BYTES);
    offsetRef.current += chunk.length;
    webViewRef.current?.injectJavaScript(`window.suraPdf.append("${toBase64(chunk)}"); true;`);
  }

  return (
    <PdfFrame position={position}>
      {html ? (
        <WebView
          ref={webViewRef}
          accessibilityLabel={label}
          allowFileAccess={false}
          allowFileAccessFromFileURLs={false}
          allowUniversalAccessFromFileURLs={false}
          allowsLinkPreview={false}
          cacheEnabled={false}
          cacheMode="LOAD_NO_CACHE"
          domStorageEnabled={false}
          incognito
          nestedScrollEnabled
          onContentProcessDidTerminate={fail}
          onError={fail}
          onMessage={(event) => {
            if (readMessage(event.nativeEvent.data) === "next") sendNextChunk();
          }}
          onRenderProcessGone={fail}
          onShouldStartLoadWithRequest={isViewerRequest}
          // Com outra lista, a WebView abriria o endereço recusado no navegador do
          // aparelho; quem recusa é o `onShouldStartLoadWithRequest`.
          originWhitelist={["*"]}
          setSupportMultipleWindows={false}
          source={{ html }}
          style={styles.webView}
        />
      ) : null}
    </PdfFrame>
  );
}

const styles = StyleSheet.create({
  webView: { flex: 1, backgroundColor: "transparent" },
});
