import { useCallback } from "react";
import { searchChatDirectory } from "@/services/chat/chat-service";
import { isSearchable } from "./new-conversation-model";
import useNumberedPages from "./useNumberedPages";

/**
 * Busca de colegas (`searchChatDirectory`) paginada por número de página, na
 * ordem da API (pelo nome).
 *
 * Com um termo buscável (`isSearchable`), pergunta pelo nome; sem ele, pede a
 * lista sem `search`, que o contrato devolve com todos os colegas ativos: são
 * as sugestões do CHAT 22.06 e a lista do CHAT 22.07, antes de digitar.
 * `isSuggestion` diz qual das duas está na tela. As páginas seguintes vêm com
 * `loadMore` e são descartadas quando a primeira página muda. Tudo fica só na
 * memória da tela: nada do Chat é guardado no aparelho (DEC-017 q4).
 *
 * @param {string} term trecho do nome, já sem os espaços das pontas.
 * @param {{ roles?: string[], userId?: string }} context quem pergunta; só o
 *   mock o usa.
 * @param {{ enabled?: boolean, excludeRestricted?: boolean }} [options] sem
 *   `enabled`, nada é pedido, nem as sugestões (AJUSTE-038); com
 *   `excludeRestricted`, sem as pessoas de perfil restrito, quando quem busca não
 *   tem a permissão (SPEC-023, CHAT 23.19).
 */
export default function useDirectorySearch(
  term,
  context,
  { enabled = true, excludeRestricted = false } = {},
) {
  const search = isSearchable(term) ? term : "";
  const fetchPage = useCallback(
    (page) =>
      searchChatDirectory({ search, page, ...(excludeRestricted ? { excludeRestricted } : {}) }, context),
    [context, excludeRestricted, search],
  );

  return { isSuggestion: !search, ...useNumberedPages(fetchPage, { enabled }) };
}
