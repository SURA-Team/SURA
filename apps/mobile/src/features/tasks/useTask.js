import { useCallback, useEffect, useRef, useState } from "react";
import { TASK_CHANGE_FAILURE, taskChangeFailureOf } from "@/features/tasks/task-actions-model";
import { forgetTask, rememberedTask, rememberTask } from "@/features/tasks/task-cache";
import { isNetworkFailure } from "@/services/http/network-failure";
import { getTask } from "@/services/tasks/tasks-service";

/**
 * Na leitura do detalhe, o tempo esgotado também é falta de conexão: ler não muda nada
 * no servidor, e a tela mostra os últimos dados (TAR 37.06), como a central de avisos.
 * Nas alterações, ele continua erro com "Tentar novamente" (SPEC-036, D8).
 */
function readFailureOf(error, keepLastData) {
  const failure = taskChangeFailureOf(error);
  if (keepLastData && failure === TASK_CHANGE_FAILURE.SERVER && isNetworkFailure(error)) {
    return TASK_CHANGE_FAILURE.OFFLINE;
  }
  return failure;
}

/**
 * Uma tarefa (`getTask`), para o detalhe e a edição (SPEC-036, história 3). Quem
 * usa chama `load` ao abrir; a tarefa da carga anterior continua disponível até a
 * resposta. `load` não muda quando o contexto muda: a renovação do token traz os
 * mesmos papéis noutra referência, e a tela seria recarregada no meio do uso.
 *
 * Com `keepLastData` (o detalhe), a tarefa lida fica guardada na memória: sem
 * conexão, a tela que ainda não tem a tarefa mostra os últimos dados dela, com a
 * falha `offline` (SPEC-037, TAR 37.06). Essa falha continua durante a nova leitura e
 * só sai com a resposta: os dados antigos não aparecem como atuais nesse intervalo.
 *
 * `refresh` lê de novo sem a pessoa pedir (push da tarefa, volta do aplicativo): a
 * falha do servidor deixa a tela como estava, e só a falta de conexão e a perda de
 * acesso mudam o que ela mostra.
 *
 * @param {(failure: string) => void} onFailure chamado a cada falha de carga, com um
 * de `TASK_CHANGE_FAILURE`.
 * @returns {{ task: object | null, failure: string | null, isLoading: boolean,
 *   load: () => Promise<void>, refresh: () => Promise<void>,
 *   setTask: (task: object) => void }}
 */
export default function useTask({ taskId, context, onFailure, keepLastData = false }) {
  const [state, setState] = useState({ task: null, failure: null, isLoading: false });
  // Só vale a resposta do último pedido.
  const requestRef = useRef(0);
  const contextRef = useRef(context);
  useEffect(() => {
    contextRef.current = context;
  }, [context]);

  // A resposta que chega depois de a tela sair não volta a guardar a tarefa (logout).
  useEffect(
    () => () => {
      requestRef.current += 1;
    },
    [],
  );

  const read = useCallback(async (isBackground) => {
    requestRef.current += 1;
    const request = requestRef.current;
    const keepsFailure = (failure) =>
      isBackground || (keepLastData && failure === TASK_CHANGE_FAILURE.OFFLINE);
    setState((current) => ({
      ...current,
      failure: keepsFailure(current.failure) ? current.failure : null,
      isLoading: true,
    }));
    try {
      const task = await getTask(taskId, contextRef.current);
      if (request !== requestRef.current) return;
      if (keepLastData) rememberTask(contextRef.current?.userId, task);
      setState({ task, failure: null, isLoading: false });
    } catch (error) {
      if (request !== requestRef.current) return;
      const failure = readFailureOf(error, keepLastData);
      if (isBackground && failure === TASK_CHANGE_FAILURE.SERVER) {
        setState((current) => ({ ...current, isLoading: false }));
        return;
      }
      const userId = contextRef.current?.userId;
      if (keepLastData && failure === TASK_CHANGE_FAILURE.UNAVAILABLE) forgetTask(userId, taskId);
      const lastData =
        keepLastData && failure === TASK_CHANGE_FAILURE.OFFLINE
          ? rememberedTask(userId, taskId)
          : null;
      setState((current) => ({
        task: current.task ?? lastData,
        failure,
        isLoading: false,
      }));
      onFailure(failure);
    }
  }, [keepLastData, onFailure, taskId]);
  const load = useCallback(() => read(false), [read]);
  const refresh = useCallback(() => read(true), [read]);

  /** Troca a tarefa pela resposta de uma alteração e descarta a carga em curso. */
  const setTask = useCallback(
    (task) => {
      requestRef.current += 1;
      if (keepLastData) rememberTask(contextRef.current?.userId, task);
      setState({ task, failure: null, isLoading: false });
    },
    [keepLastData],
  );

  return { ...state, load, refresh, setTask };
}
