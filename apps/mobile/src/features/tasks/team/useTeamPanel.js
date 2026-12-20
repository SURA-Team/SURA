import { useFocusEffect } from "expo-router";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  filterParamsOf,
  hasFilter,
  NO_FILTER,
  TEAM_FAILURE,
  teamFailureOf,
} from "@/features/tasks/team/team-panel-model";
import { getTeamPanel } from "@/services/tasks/tasks-service";

const INITIAL_STATE = Object.freeze({
  panel: null,
  filter: NO_FILTER,
  requestedFilter: NO_FILTER,
  failure: null,
  isLoading: false,
});

/**
 * O painel da equipe (`getTeamPanel`, SPEC-038), para o painel e a pessoa. É pedido
 * toda vez que a tela ganha o foco, como na volta da criação (cenário 3.2), com os
 * dados anteriores na tela. Com a tela aberta, os números não mudam sozinhos (spec.md,
 * "Premissas").
 *
 * `filter` é o dos dados na tela, e `requestedFilter`, o do último pedido: se ele
 * falha, ficam os números e o filtro anteriores, e `reload` tenta o pedido de novo. A
 * unidade que deixou de ser do gestor é recusada pelo servidor (400), e o painel volta
 * a todas.
 *
 * @param {boolean} enabled `false` enquanto não se sabe se há permissão.
 * @param {(failure: string) => void} onFailure chamado a cada falha de carga, com um de
 * `TEAM_FAILURE`.
 * @returns {{ panel: object | null, filter: object, requestedFilter: object,
 *   failure: string | null, isLoading: boolean, isFiltering: boolean,
 *   reload: () => Promise<void>, applyFilter: (filter: object) => Promise<void> }}
 */
export default function useTeamPanel({ context, enabled, onFailure }) {
  const [state, setState] = useState(INITIAL_STATE);
  // Só vale a resposta do último pedido.
  const requestRef = useRef(0);
  const filterRef = useRef(NO_FILTER);
  // A renovação do token traz o mesmo contexto noutra referência: não é outra carga.
  const contextRef = useRef(context);
  useEffect(() => {
    contextRef.current = context;
  }, [context]);

  const applyFilter = useCallback(
    async (requestedFilter) => {
      requestRef.current += 1;
      const request = requestRef.current;
      let filter = requestedFilter;
      filterRef.current = filter;
      setState((current) => ({ ...current, requestedFilter, failure: null, isLoading: true }));
      try {
        let panel;
        try {
          panel = await getTeamPanel(filterParamsOf(filter), contextRef.current);
        } catch (error) {
          if (!hasFilter(filter) || teamFailureOf(error) !== TEAM_FAILURE.VALIDATION) throw error;
          filter = NO_FILTER;
          panel = await getTeamPanel({}, contextRef.current);
        }
        if (request !== requestRef.current) return;
        filterRef.current = filter;
        setState({ panel, filter, requestedFilter: filter, failure: null, isLoading: false });
      } catch (error) {
        if (request !== requestRef.current) return;
        const failure = teamFailureOf(error);
        setState((current) => ({ ...current, failure, isLoading: false }));
        onFailure(failure);
      }
    },
    [onFailure],
  );

  const reload = useCallback(() => applyFilter(filterRef.current), [applyFilter]);

  useFocusEffect(
    useCallback(() => {
      if (enabled) reload();
    }, [enabled, reload]),
  );

  return {
    ...state,
    isFiltering: state.isLoading && state.requestedFilter !== state.filter,
    reload,
    applyFilter,
  };
}
