import { useFocusEffect } from "expo-router";
import { useCallback, useState } from "react";
import { RECENT_HISTORY_SIZE } from "@/features/history/components/RecentHistory";

const LOADING = Object.freeze({ entries: undefined, isLoading: true });

/**
 * Itens do bloco "Histórico recente" do setor e do cargo (SPEC-012, história 3;
 * T060 e T061). Diferente da propriedade, que recebe `history` no próprio
 * detalhe (pesquisa D10), o setor e o cargo consultam a primeira página do
 * histórico com `pageSize` igual a `RECENT_HISTORY_SIZE`. A consulta se repete a
 * cada foco, para mostrar o que acabou de ser alterado.
 *
 * @param {(query: object) => Promise<{ items: object[] }>} listHistory consulta do
 *   histórico do registro; estável entre renderizações (`useCallback`).
 * @param {boolean} enabled quem consulta tem `structures.history.read` sem
 *   escopo. Sem ela, nada é consultado e o bloco não aparece (HIST 12.07).
 * @returns {{ entries?: object[], isLoading: boolean, retry: () => void }}
 *   `entries` ausente, sem `isLoading`, é o erro do HIST 12.06.
 */
export default function useRecentHistory(listHistory, enabled) {
  const [state, setState] = useState(LOADING);

  const load = useCallback(() => {
    if (!enabled) return undefined;

    let isMounted = true;
    setState((current) => ({ ...current, isLoading: true }));

    listHistory({ page: 1, pageSize: RECENT_HISTORY_SIZE })
      .then((result) => {
        if (isMounted) setState({ entries: result.items, isLoading: false });
      })
      .catch(() => {
        if (isMounted) setState({ entries: undefined, isLoading: false });
      });

    return () => {
      isMounted = false;
    };
  }, [enabled, listHistory]);

  useFocusEffect(load);

  return { entries: state.entries, isLoading: state.isLoading, retry: load };
}
