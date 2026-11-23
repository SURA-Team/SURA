import { useEffect, useState } from "react";
import { getFileUploaderOptions } from "@/services/files/files-service";

/**
 * Opções de "Responsável pelo envio", usadas no filtro da lista e no nome do
 * responsável. Uma falha deixa a lista vazia: o nome é complementar e não
 * impede a lista nem a pré-visualização.
 */
export default function useFileUploaderOptions(context) {
  const [options, setOptions] = useState([]);

  useEffect(() => {
    let isMounted = true;
    getFileUploaderOptions(context)
      .then((nextOptions) => {
        if (isMounted) setOptions(nextOptions);
      })
      .catch(() => {});
    return () => {
      isMounted = false;
    };
  }, [context]);

  return options;
}
