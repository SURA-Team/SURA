import { useEffect, useRef, useState } from "react";
import { createFileReadUrls } from "@/features/files/file-read-urls";
import { getFileReadUrls } from "@/services/files/files-service";

/**
 * URLs de leitura dos arquivos de uma lista, como as fotos de uma lista de
 * pessoas (SPEC-001, FR-022; ADR-049). Enquanto a foto não chega, o arquivo não
 * está no resultado, e o `Avatar` sem `uri` mostra as iniciais.
 *
 * @param {(string | null | undefined)[]} fileIds arquivos das linhas carregadas.
 * @param {object} context contexto de `useFileServiceContext`.
 * @returns {Record<string, string>} URL de cada `fileId` que tem acesso vigente.
 */
export default function useFileReadUrls(fileIds, context) {
  const [urls, setUrls] = useState({});
  const storeRef = useRef(null);
  // Pelo conteúdo: a lista costuma vir num array novo a cada renderização.
  const idsKey = JSON.stringify(fileIds.filter(Boolean));

  useEffect(() => {
    const store = createFileReadUrls({
      request: (ids) => getFileReadUrls(ids, context),
      onChange: setUrls,
    });
    storeRef.current = store;
    return () => store.dispose();
  }, [context]);

  useEffect(() => {
    storeRef.current.setIds(JSON.parse(idsKey));
  }, [context, idsKey]);

  return urls;
}
