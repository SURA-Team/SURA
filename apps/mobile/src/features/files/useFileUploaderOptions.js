import { useFocusEffect } from "expo-router";
import { useCallback, useState } from "react";
import { getFileUploaderOptions } from "@/services/files/files-service";

// Máximo de itens por página do contrato.
const PAGE_SIZE = 100;

/**
 * Opções do filtro "Responsável pelo envio" (ARQ 01.33; SPEC-001, FR-020): quem
 * enviou arquivos que a pessoa pode ver, em ordem alfabética. Fica de fora quem
 * vem sem nome, porque o Serviço de Usuários não respondeu ou a pessoa não existe
 * mais: não haveria como reconhecê-la na lista.
 *
 * As opções são recarregadas sempre que a tela ganha foco, junto com a lista: quem
 * acabou de enviar o primeiro arquivo e volta à lista já aparece no filtro
 * (US5-c2).
 *
 * Uma falha deixa as opções já carregadas: o filtro é complementar e não impede a
 * lista.
 */
export default function useFileUploaderOptions(context) {
  const [options, setOptions] = useState([]);

  const load = useCallback(() => {
    let isActive = true;

    async function loadAll() {
      const uploaders = [];
      let totalPages = 1;
      for (let page = 1; page <= totalPages && isActive; page += 1) {
        const response = await getFileUploaderOptions({ page, pageSize: PAGE_SIZE }, context);
        uploaders.push(...response.items);
        totalPages = response.pagination.totalPages;
        if (isActive) setOptions(toOptions(uploaders));
      }
    }

    loadAll().catch(() => {});
    return () => {
      isActive = false;
    };
  }, [context]);

  useFocusEffect(load);

  return options;
}

function toOptions(uploaders) {
  return uploaders
    .filter((uploader) => uploader.name)
    .map((uploader) => ({ value: uploader.id, label: uploader.name }))
    .sort((first, second) => first.label.localeCompare(second.label, "pt-BR"));
}
