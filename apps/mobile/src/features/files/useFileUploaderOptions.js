import { useEffect, useState } from "react";
import { getFileUploaderOptions } from "@/services/files/files-service";

// Máximo de itens por página do contrato.
const PAGE_SIZE = 100;

/**
 * Opções do filtro "Responsável pelo envio" (ARQ 01.33; SPEC-001, FR-020): quem
 * enviou arquivos que a pessoa pode ver, em ordem alfabética. Fica de fora quem
 * vem sem nome, porque o Serviço de Usuários não respondeu ou a pessoa não existe
 * mais: não haveria como reconhecê-la na lista.
 *
 * Uma falha deixa as opções já carregadas: o filtro é complementar e não impede a
 * lista.
 */
export default function useFileUploaderOptions(context) {
  const [options, setOptions] = useState([]);

  useEffect(() => {
    let isMounted = true;

    async function load() {
      const uploaders = [];
      let totalPages = 1;
      for (let page = 1; page <= totalPages && isMounted; page += 1) {
        const response = await getFileUploaderOptions({ page, pageSize: PAGE_SIZE }, context);
        uploaders.push(...response.items);
        totalPages = response.pagination.totalPages;
        if (isMounted) setOptions(toOptions(uploaders));
      }
    }

    load().catch(() => {});
    return () => {
      isMounted = false;
    };
  }, [context]);

  return options;
}

function toOptions(uploaders) {
  return uploaders
    .filter((uploader) => uploader.name)
    .map((uploader) => ({ value: uploader.id, label: uploader.name }))
    .sort((first, second) => first.label.localeCompare(second.label, "pt-BR"));
}
