import { useFocusEffect } from "expo-router";
import { useCallback, useEffect, useReducer, useRef } from "react";
import {
  createMyTasksState,
  hasMorePages,
  isReloading,
  isSettled,
  MY_TASKS_ACTIONS as ACTIONS,
  myTasksReducer,
  needsLoad,
} from "@/features/tasks/my-tasks-model";
import { listMyTasks, TASK_SECTIONS } from "@/services/tasks/tasks-service";

/**
 * As abas de Minhas tarefas (`listMyTasks`, SPEC-036). Cada aba é pedida ao ser
 * aberta pela primeira vez (D16), e as concluídas, só quando o grupo é aberto.
 *
 * Quando a tela volta ao foco, como na volta da criação (DEC-034 q2), o que já
 * foi carregado fica antigo: a aba aberta é recarregada na hora, com os itens na
 * tela, e as outras, quando forem abertas. A falha não é repetida sozinha: quem
 * usa chama `reload` ou `loadMore({ retry: true })`. A página seguinte pedida durante
 * a recarga espera por ela: a lista, com a mesma altura, não a pediria de novo.
 *
 * @param {string} box aba aberta, um de `TASK_BOXES`.
 * @param {boolean} enabled `false` enquanto não se sabe se há permissão.
 * @param {(error: Error) => void} onFailure chamado a cada falha de carga.
 * @param {(params: object, context: object) => Promise<object>} [listPage] outra
 * operação com o formato de `listMyTasks`, como `listTeamMemberTasks` (SPEC-038).
 * A referência não pode mudar a cada render.
 */
export default function useMyTasks({ box, context, enabled, onFailure, listPage }) {
  const [state, dispatch] = useReducer(myTasksReducer, undefined, createMyTasksState);
  const requestRef = useRef(0);
  const { open, completed, counts, isExpanded, wantsMore } = state[box];

  const load = useCallback(
    async (section, pages) => {
      requestRef.current += 1;
      const target = { box, section, request: requestRef.current };
      dispatch({ type: ACTIONS.LOAD_STARTED, ...target });
      try {
        // As páginas que já estavam na tela, uma a uma, enquanto existirem.
        const results = [];
        do {
          results.push(
            await (listPage ?? listMyTasks)({ box, section, page: results.length + 1 }, context),
          );
        } while (results.length < Math.min(pages, results.at(-1).pagination.totalPages));
        dispatch({ type: ACTIONS.LOAD_SUCCEEDED, ...target, results });
      } catch (error) {
        dispatch({ type: ACTIONS.LOAD_FAILED, ...target, error });
        onFailure(error);
      }
    },
    [box, context, listPage, onFailure],
  );

  const shouldLoadOpen = enabled && needsLoad(open);
  const shouldLoadCompleted = enabled && isExpanded && needsLoad(completed);

  useEffect(() => {
    if (shouldLoadOpen) load(TASK_SECTIONS.OPEN, open.page);
  }, [load, open.page, shouldLoadOpen]);

  useEffect(() => {
    if (shouldLoadCompleted) load(TASK_SECTIONS.COMPLETED, completed.page);
  }, [completed.page, load, shouldLoadCompleted]);

  useFocusEffect(useCallback(() => dispatch({ type: ACTIONS.MARKED_STALE }), []));

  const reload = useCallback(() => dispatch({ type: ACTIONS.MARKED_STALE, box }), [box]);

  /** Marca uma aba como antiga: a aberta recarrega na hora; as outras, ao abrir. */
  const markStale = useCallback(
    (name) => dispatch({ type: ACTIONS.MARKED_STALE, box: name }),
    [],
  );

  /** Leva ao item aberto de uma aba a resposta da mudança de status. */
  const changeItem = useCallback(
    (name, task) => dispatch({ type: ACTIONS.ITEM_CHANGED, box: name, task }),
    [],
  );

  const setExpanded = useCallback(
    (value) => dispatch({ type: ACTIONS.EXPANDED_CHANGED, box, isExpanded: value }),
    [box],
  );

  /** Página seguinte das abertas e, depois delas, das concluídas, com o grupo aberto. */
  const loadMore = useCallback(
    async ({ retry = false } = {}) => {
      const isOpenNext = hasMorePages(open);
      if (isReloading(open) || (!isOpenNext && isExpanded && isReloading(completed))) {
        dispatch({ type: ACTIONS.MORE_WANTED, box, wantsMore: true });
        return;
      }

      let section = null;
      if (isOpenNext) section = TASK_SECTIONS.OPEN;
      else if (isExpanded && hasMorePages(completed)) section = TASK_SECTIONS.COMPLETED;
      if (!section) return;

      const current = section === TASK_SECTIONS.OPEN ? open : completed;
      if (current.isLoading || current.isLoadingMore || (current.moreError && !retry)) return;

      requestRef.current += 1;
      const target = { box, section, request: requestRef.current };
      dispatch({ type: ACTIONS.MORE_STARTED, ...target });
      try {
        const result = await (listPage ?? listMyTasks)(
          { box, section, page: current.page + 1 },
          context,
        );
        dispatch({ type: ACTIONS.MORE_SUCCEEDED, ...target, result });
      } catch (error) {
        dispatch({ type: ACTIONS.MORE_FAILED, ...target, error });
        onFailure(error);
      }
    },
    [box, completed, context, isExpanded, listPage, onFailure, open],
  );

  // Com falha na recarga, a página continua esperando, até a nova tentativa dar certo.
  const shouldLoadMore =
    enabled &&
    wantsMore &&
    isSettled(open) &&
    (hasMorePages(open) || !isExpanded || isSettled(completed));

  useEffect(() => {
    if (!shouldLoadMore) return;

    dispatch({ type: ACTIONS.MORE_WANTED, box, wantsMore: false });
    loadMore();
  }, [box, loadMore, shouldLoadMore]);

  return {
    open,
    completed,
    counts,
    isExpanded,
    setExpanded,
    reload,
    markStale,
    changeItem,
    loadMore,
  };
}
