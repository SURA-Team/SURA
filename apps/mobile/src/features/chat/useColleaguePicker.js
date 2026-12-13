import { useCallback, useMemo, useState } from "react";
import useDebouncedValue from "@/hooks/useDebouncedValue";
import { isSearchable } from "./new-conversation-model";
import useDirectorySearch from "./useDirectorySearch";

/**
 * Escolha de colegas pela busca (`searchChatDirectory`), para criar o grupo
 * (CHAT 22.07) e para adicionar participantes (CHAT 22.23).
 *
 * Guarda o termo, o resultado e os colegas escolhidos, na ordem em que foram
 * escolhidos. Os colegas escolhidos ficam mesmo quando a busca muda. Tudo fica
 * só na memória da tela: nada do Chat é guardado no aparelho (DEC-017 q4).
 *
 * @param {{ roles?: string[], userId?: string }} context quem pergunta; só o
 *   mock o usa.
 * @param {{ excludeRestricted?: boolean }} [options] no grupo, a busca vem sem as
 *   pessoas de perfil restrito, se quem escolhe não tem a permissão (SPEC-023,
 *   cenário 4.1; CHAT 23.19). O servidor recusa mesmo assim.
 */
export default function useColleaguePicker(context, { excludeRestricted = false } = {}) {
  const [search, setSearch] = useState("");
  // O termo curto vale na hora: apagar a busca não mostra, por um instante, o
  // resultado anterior.
  const term = useDebouncedValue(search.trim(), 300, { isImmediate: (value) => !isSearchable(value) });
  const results = useDirectorySearch(term, context, { excludeRestricted });
  const [selected, setSelected] = useState([]);

  const selectedIds = useMemo(() => selected.map((profile) => profile.id), [selected]);

  const toggle = useCallback((profile) => {
    setSelected((current) =>
      current.some((item) => item.id === profile.id)
        ? current.filter((item) => item.id !== profile.id)
        : [...current, profile],
    );
  }, []);

  const remove = useCallback((profileId) => {
    setSelected((current) => current.filter((item) => item.id !== profileId));
  }, []);

  /** Retira os colegas recusados pelo servidor e devolve quem saiu da seleção. */
  const removeIds = useCallback(
    (ids) => {
      const refused = new Set(ids.map(String));
      const removed = selected.filter((item) => refused.has(String(item.id)));

      setSelected((current) => current.filter((item) => !refused.has(String(item.id))));

      return removed;
    },
    [selected],
  );

  return { search, setSearch, results, selected, selectedIds, toggle, remove, removeIds };
}
