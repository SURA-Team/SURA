import { useRef, useState } from "react";
import { keepTaskPeople, TASK_CHANGE_FAILURE } from "@/features/tasks/task-actions-model";
import { requestTaskChange } from "@/features/tasks/task-change-request";
import { changeTaskStatus } from "@/services/tasks/tasks-service";

/**
 * Mudar o status de uma tarefa aberta no detalhe (SPEC-036, história 2): o
 * andamento, concluir e reabrir, um pedido por vez.
 *
 * Quando a tarefa mudou ou a ação deixou de caber (409, 412 e 428), consulta a
 * tarefa de novo e a entrega em `onRefused`, para a tela mostrar como ela está
 * agora (D25 e TAR 36.15). No 404, do pedido ou da nova consulta, chama
 * `onUnavailable`.
 *
 * @param {object} task `Task` na tela.
 * @param {(task: object) => void} onChanged a tarefa alterada, com as pessoas que
 * a tela já tinha (D18).
 * @param {(task: object) => void} onRefused a tarefa atualizada, sem a mudança.
 * @param {() => void} onUnavailable a tarefa saiu da vista de quem pede.
 * @param {(failure: string) => void} onFailure as demais falhas, um de
 * `TASK_CHANGE_FAILURE`; nada mudou na tela.
 * @returns {{ pendingStatus: string | null, changeStatus: (status: string) => Promise<void> }}
 */
export default function useTaskStatusChange({
  task,
  context,
  onChanged,
  onRefused,
  onUnavailable,
  onFailure,
}) {
  const [pendingStatus, setPendingStatus] = useState(null);
  // O estado do React só muda no próximo render: a trava do toque duplo é síncrona.
  const pendingRef = useRef(false);

  async function changeStatus(status) {
    if (pendingRef.current) return;

    pendingRef.current = true;
    setPendingStatus(status);
    const { failure, result, freshTask } = await requestTaskChange(task.id, context, () =>
      changeTaskStatus(task.id, status, task.version, context),
    );
    pendingRef.current = false;
    setPendingStatus(null);

    if (failure === null) onChanged(keepTaskPeople(task, result));
    else if (failure === TASK_CHANGE_FAILURE.CHANGED) onRefused(freshTask);
    else if (failure === TASK_CHANGE_FAILURE.UNAVAILABLE) onUnavailable();
    else onFailure(failure);
  }

  return { pendingStatus, changeStatus };
}
