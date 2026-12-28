import { TASK_CHANGE_FAILURE, taskChangeFailureOf } from "@/features/tasks/task-actions-model";
import { getTask } from "@/services/tasks/tasks-service";

/**
 * Faz uma alteração da tarefa aberta no detalhe e classifica o resultado, sem
 * lançar erro. Quando a tarefa mudou ou a ação deixou de caber (409, 412 e 428),
 * consulta a tarefa de novo, para a tela mostrar como ela está agora (D25).
 *
 * @param {() => Promise<object | void>} send o pedido da alteração.
 * @returns {Promise<{ failure: string | null, result?: object, freshTask?: object,
 *   error?: Error }>} `failure` é um de `TASK_CHANGE_FAILURE`, ou `null` no sucesso,
 *   com a resposta em `result`. `freshTask` só vem com `CHANGED`; se a nova consulta
 *   falhar, `failure` é a falha dela.
 */
export async function requestTaskChange(taskId, context, send) {
  try {
    return { failure: null, result: await send() };
  } catch (error) {
    const failure = taskChangeFailureOf(error);
    if (failure !== TASK_CHANGE_FAILURE.CHANGED) return { failure, error };
  }

  try {
    return {
      failure: TASK_CHANGE_FAILURE.CHANGED,
      freshTask: await getTask(taskId, context),
    };
  } catch (error) {
    return { failure: taskChangeFailureOf(error), error };
  }
}
