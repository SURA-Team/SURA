import { useCallback, useEffect, useRef, useState } from "react";
import { taskChangeFailureOf } from "@/features/tasks/task-actions-model";
import { getTask } from "@/services/tasks/tasks-service";

/**
 * Uma tarefa (`getTask`), para o detalhe e a edição (SPEC-036, história 3). Quem
 * usa chama `load` ao abrir; a tarefa da carga anterior continua disponível até a
 * resposta. `load` não muda quando o contexto muda: a renovação do token traz os
 * mesmos papéis noutra referência, e a tela seria recarregada no meio do uso.
 *
 * @param {(failure: string) => void} onFailure chamado a cada falha de carga, com um
 * de `TASK_CHANGE_FAILURE`.
 * @returns {{ task: object | null, failure: string | null, isLoading: boolean,
 *   load: () => Promise<void>, setTask: (task: object) => void }}
 */
export default function useTask({ taskId, context, onFailure }) {
  const [state, setState] = useState({ task: null, failure: null, isLoading: false });
  // Só vale a resposta do último pedido.
  const requestRef = useRef(0);
  const contextRef = useRef(context);
  useEffect(() => {
    contextRef.current = context;
  }, [context]);

  const load = useCallback(async () => {
    requestRef.current += 1;
    const request = requestRef.current;
    setState((current) => ({ ...current, failure: null, isLoading: true }));
    try {
      const task = await getTask(taskId, contextRef.current);
      if (request === requestRef.current) setState({ task, failure: null, isLoading: false });
    } catch (error) {
      if (request !== requestRef.current) return;
      const failure = taskChangeFailureOf(error);
      setState((current) => ({ ...current, failure, isLoading: false }));
      onFailure(failure);
    }
  }, [onFailure, taskId]);

  /** Troca a tarefa pela resposta de uma alteração e descarta a carga em curso. */
  const setTask = useCallback((task) => {
    requestRef.current += 1;
    setState({ task, failure: null, isLoading: false });
  }, []);

  return { ...state, load, setTask };
}
