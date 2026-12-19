import { useEffect, useMemo, useSyncExternalStore } from "react";
import { realtimeClient } from "@/services/chat/realtime/realtime-client";
import {
  createMessageCategory,
  deleteMessageCategory,
  listMessageCategories,
  renameMessageCategory,
  setMessageCategories,
} from "@/services/chat/saved-messages-service";
import {
  CATEGORY_REFUSAL,
  categoryIdsOf,
  categoryRefsFor,
  categoryRefusalOf,
  validateCategoryName,
  withCategories,
  withCategoryAdded,
  withCategoryReplaced,
  withMessagesCountAdjusted,
  withoutCategory,
} from "./message-categories-model";
import { LOAD_STATUS } from "./useConversationMessages";
import useRealtimeStatus from "./useRealtimeStatus";

// Categorias pessoais (SPEC-034, história 3, T062; cenários 3.1 a 3.6): a lista
// (`listMessageCategories`, com `maxCategories` do servidor para o "de 20"),
// criar, renomear, excluir e categorizar uma mensagem (`setMessageCategories`).
//
// - Cada operação resolve `{ ok: true, ... }` quando foi gravada ou
//   `{ ok: false, refusal, problem?, error? }` quando não foi, com `refusal` em
//   `CATEGORY_REFUSAL`: nome inválido pelo contrato (sem chamar o servidor),
//   nome repetido, limite de 20, categoria, conversa ou mensagem inexistente
//   (D-034-3 e D-034-4), sem conexão ou a mesma operação ainda em curso. As
//   telas escolhem o aviso pela recusa (T063 a T066). Outras falhas (rede,
//   503) rejeitam com o erro do serviço.
// - Sem conexão, nada é enviado e nada fica em fila (CHAT 34.18, DEC-017 q4);
//   a lista já carregada continua visível.
// - A lista muda depois da resposta do servidor, que dá o `id` e o nome
//   gravado. Categoria que sumiu (404, excluída em outro aparelho, N4) sai da
//   lista. Categorizar ajusta o `messagesCount` das categorias pela diferença
//   ao `viewerMarks` conhecido; sem ele, a lista é buscada de novo.
// - A lista é buscada ao abrir e de novo com `reload` e ao reconectar ou
//   voltar ao primeiro plano (`subscribeResync`). Nada fica guardado no
//   aparelho.

const DEFAULT_DEPS = Object.freeze({
  listMessageCategories: (...args) => listMessageCategories(...args),
  createMessageCategory: (...args) => createMessageCategory(...args),
  renameMessageCategory: (...args) => renameMessageCategory(...args),
  deleteMessageCategory: (...args) => deleteMessageCategory(...args),
  setMessageCategories: (...args) => setMessageCategories(...args),
  isOffline: () => Boolean(realtimeClient.getSnapshot()?.isOffline),
  subscribeResync: (listener) => realtimeClient.subscribeResync(listener),
});

const OFFLINE = Object.freeze({ ok: false, refusal: CATEGORY_REFUSAL.OFFLINE });
const BUSY = Object.freeze({ ok: false, refusal: CATEGORY_REFUSAL.BUSY });

/**
 * O estado das categorias da pessoa, fora do React.
 *
 * @param {{ roles?: string[], userId?: string }} context quem pergunta.
 * @param {{ deps?: object }} [options]
 */
export function createMessageCategoriesStore(context, options = {}) {
  const deps = { ...DEFAULT_DEPS, ...options.deps };
  const listeners = new Set();
  // Chaves das operações em curso: `create`, `category:<id>` e `message:<id>`.
  const inFlight = new Set();

  let state = {
    status: LOAD_STATUS.LOADING,
    error: null,
    // `MessageCategory[]`, da mais antiga para a mais nova (N10).
    items: [],
    // `maxCategories` do servidor; `null` antes da primeira resposta.
    maxCategories: null,
  };
  let started = false;
  // Invalida as respostas de cargas anteriores.
  let generation = 0;

  function setState(changes) {
    state = { ...state, ...changes };
    for (const listener of [...listeners]) listener();
  }

  function setItems(items) {
    if (items !== state.items) setState({ items });
  }

  function load() {
    generation += 1;
    const current = generation;
    if (state.status !== LOAD_STATUS.READY) setState({ status: LOAD_STATUS.LOADING, error: null });

    deps.listMessageCategories(context).then(
      (page) => {
        if (!started || current !== generation) return;
        setState({
          status: LOAD_STATUS.READY,
          error: null,
          items: page?.items ?? [],
          maxCategories: page?.maxCategories ?? null,
        });
      },
      (error) => {
        if (!started || current !== generation) return;
        if (state.status !== LOAD_STATUS.READY) setState({ status: LOAD_STATUS.ERROR, error });
      },
    );
  }

  /**
   * Roda `request` com as guardas comuns: sem conexão ou com a mesma chave em
   * curso, não chama. A recusa conhecida vira `{ ok: false, refusal, error }`,
   * depois de `onRefusal`; o resto rejeita.
   */
  async function guarded(key, request, onRefusal) {
    if (deps.isOffline()) return OFFLINE;
    if (inFlight.has(key)) return BUSY;

    inFlight.add(key);
    try {
      return await request();
    } catch (error) {
      const refusal = categoryRefusalOf(error);
      if (!refusal) throw error;

      onRefusal?.(refusal);
      return { ok: false, refusal, error };
    } finally {
      inFlight.delete(key);
    }
  }

  function dropIfGone(categoryId) {
    return (refusal) => {
      if (refusal === CATEGORY_REFUSAL.CATEGORY_NOT_FOUND) {
        setItems(withoutCategory(state.items, categoryId));
      }
    };
  }

  /** Cria a categoria (cenário 3.1). Recusas: nome inválido, repetido (3.5) e a 21ª (3.6). */
  function createCategory(name) {
    const checked = validateCategoryName(name);
    if (checked.problem) {
      return Promise.resolve({
        ok: false,
        refusal: CATEGORY_REFUSAL.INVALID_NAME,
        problem: checked.problem,
      });
    }

    return guarded("create", async () => {
      const category = await deps.createMessageCategory({ name: checked.name }, context);
      setItems(withCategoryAdded(state.items, category));

      return { ok: true, category };
    });
  }

  /** Renomeia a categoria (cenário 3.3). Recusas: nome inválido, repetido e categoria que sumiu. */
  function renameCategory(categoryId, name) {
    const checked = validateCategoryName(name);
    if (checked.problem) {
      return Promise.resolve({
        ok: false,
        refusal: CATEGORY_REFUSAL.INVALID_NAME,
        problem: checked.problem,
      });
    }

    return guarded(
      `category:${categoryId}`,
      async () => {
        const category = await deps.renameMessageCategory(
          categoryId,
          { name: checked.name },
          context,
        );
        setItems(withCategoryReplaced(state.items, category));

        return { ok: true, category };
      },
      dropIfGone(categoryId),
    );
  }

  /**
   * Exclui a categoria, depois da confirmação na tela (cenário 3.4, CHAT
   * 34.14): ela sai da lista; as mensagens só perdem a marcação. Categoria que
   * já sumiu também sai, com a recusa `CATEGORY_NOT_FOUND`.
   */
  function deleteCategory(categoryId) {
    return guarded(
      `category:${categoryId}`,
      async () => {
        await deps.deleteMessageCategory(categoryId, context);
        setItems(withoutCategory(state.items, categoryId));

        return { ok: true };
      },
      dropIfGone(categoryId),
    );
  }

  /**
   * Troca as categorias da mensagem pelas escolhidas (cenário 3.2, CHAT 34.15,
   * "Salvar"). Resolve `{ ok: true, message }`, com a mensagem de `viewerMarks`
   * atualizado, para quem chamou trocar na lista (`patchMessage`). Recusas:
   * categoria que sumiu (a lista é buscada de novo), quem saiu da conversa
   * (D-034-3) e mensagem excluída (D-034-4).
   *
   * @param {{ id: string, conversationId: string, viewerMarks?: object }} message
   * @param {string[]} categoryIds
   */
  function setCategoriesOf(message, categoryIds) {
    const ids = [...new Set(categoryIds ?? [])];
    const previousIds = message?.viewerMarks ? categoryIdsOf(message) : null;

    return guarded(
      `message:${message?.id}`,
      async () => {
        await deps.setMessageCategories(
          message.conversationId,
          message.id,
          { categoryIds: ids },
          context,
        );
        if (previousIds) setItems(withMessagesCountAdjusted(state.items, previousIds, ids));
        else if (started) load();

        return { ok: true, message: withCategories(message, categoryRefsFor(state.items, ids)) };
      },
      (refusal) => {
        if (refusal === CATEGORY_REFUSAL.CATEGORY_NOT_FOUND && started) load();
      },
    );
  }

  let unsubscribe = null;

  function start() {
    if (started) return;

    started = true;
    unsubscribe = deps.subscribeResync(load);
    load();
  }

  function dispose() {
    started = false;
    generation += 1;
    unsubscribe?.();
    unsubscribe = null;
  }

  return {
    start,
    dispose,
    load,
    createCategory,
    renameCategory,
    deleteCategory,
    setMessageCategories: setCategoriesOf,
    getSnapshot: () => state,
    subscribe(listener) {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
  };
}

/**
 * Hook das categorias pessoais: `{ status, error, items, maxCategories,
 * isLoading, isEmpty, canEdit, reload, createCategory, renameCategory,
 * deleteCategory, setMessageCategories }`. `canEdit` é falso sem conexão
 * (CHAT 34.18). As operações seguem `createMessageCategoriesStore`.
 *
 * @param {{ roles?: string[], userId?: string }} context quem pergunta.
 */
export default function useMessageCategories(context) {
  const store = useMemo(() => createMessageCategoriesStore(context), [context]);
  const { isOffline } = useRealtimeStatus();

  useEffect(() => {
    store.start();

    return () => store.dispose();
  }, [store]);

  const state = useSyncExternalStore(store.subscribe, store.getSnapshot, store.getSnapshot);

  return {
    ...state,
    isLoading: state.status === LOAD_STATUS.LOADING,
    isEmpty: state.status === LOAD_STATUS.READY && state.items.length === 0,
    canEdit: !isOffline,
    reload: store.load,
    createCategory: store.createCategory,
    renameCategory: store.renameCategory,
    deleteCategory: store.deleteCategory,
    setMessageCategories: store.setMessageCategories,
  };
}
