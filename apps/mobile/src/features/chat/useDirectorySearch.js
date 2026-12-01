import { useCallback } from "react";
import { searchChatDirectory } from "@/services/chat/chat-service";
import { isSearchable } from "./new-conversation-model";
import useNumberedPages from "./useNumberedPages";

/**
 * Busca de colegas (`searchChatDirectory`) paginada por número de página, na
 * ordem da API (pelo nome).
 *
 * Só pergunta ao servidor com um termo buscável (`isSearchable`); sem ele,
 * `isIdle` é verdadeiro e não há resultado. As páginas seguintes vêm com
 * `loadMore` e são descartadas quando a primeira página muda. Tudo fica só na
 * memória da tela: nada do Chat é guardado no aparelho (DEC-017 q4).
 *
 * @param {string} term trecho do nome, já sem os espaços das pontas.
 * @param {{ roles?: string[], userId?: string }} context quem pergunta; só o
 *   mock o usa.
 */
export default function useDirectorySearch(term, context) {
  const enabled = isSearchable(term);
  const fetchPage = useCallback(
    (page) => searchChatDirectory({ search: term, page }, context),
    [context, term],
  );

  return { isIdle: !enabled, ...useNumberedPages(fetchPage, { enabled }) };
}
