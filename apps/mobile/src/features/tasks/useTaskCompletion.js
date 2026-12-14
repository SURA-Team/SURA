import { useCallback, useRef, useState } from "react";
import { FLOATING_NOTICE_TONES } from "@/features/chat/components/ChatParts";
import {
  TASK_CHANGE_FAILURE,
  TASK_CHANGE_MESSAGES,
  taskChangeFailureOf,
} from "@/features/tasks/task-actions-model";
import { showTaskNotice } from "@/features/tasks/task-notice";
import { changeTaskStatus, TASK_STATUS } from "@/services/tasks/tasks-service";

const TEXTS = Object.freeze({
  completed: "Tarefa concluída.",
  undo: "Desfazer",
  // PENDENTE (UX/UI): as falhas ao concluir e ao desfazer não estão nos frames.
  completeError: "Não foi possível concluir a tarefa. Tente novamente.",
  undoError: "Não foi possível desfazer. Para reabrir, abra a tarefa em Concluídas.",
});

/**
 * Concluir pelo círculo da lista (SPEC-036, história 2; TAR 36.10). No sucesso, o
 * item fica riscado no lugar enquanto o aviso com "Desfazer" está na tela; quando
 * o aviso sai, a aba é recarregada, e o item vai para Concluídas. Em conclusões
 * seguidas, as anteriores esperam o último aviso, para a lista não se mexer sob o
 * dedo.
 *
 * "Desfazer" reabre a tarefa com a versão devolvida pela conclusão (D14). Como o
 * aviso já saiu da tela, toda falha dele avisa, também sem conexão: a tarefa
 * continua concluída. A recusa por 404, 409 ou 412 avisa e recarrega a aba (D25).
 *
 * @param {(box: string, task: object) => void} changeItem de `useMyTasks`.
 * @param {(box: string) => void} markStale de `useMyTasks`.
 * @param {() => void} onOffline chamado quando o pedido não sai do aparelho.
 * @param {number} noticeBottom distância do aviso até a base da tela.
 * @returns {{ complete: (item: object, box: string) => Promise<void>, isCompleting: (id: string) => boolean }}
 */
export default function useTaskCompletion({
  context,
  changeItem,
  markStale,
  onOffline,
  noticeBottom,
}) {
  const [pendingIds, setPendingIds] = useState([]);
  // O estado do React só muda no próximo render: a trava do toque duplo é síncrona.
  const pendingRef = useRef(new Set());
  const heldBoxesRef = useRef(new Set());
  const lastCompletionRef = useRef(null);

  async function runOnce(taskId, change) {
    if (pendingRef.current.has(taskId)) return;

    pendingRef.current.add(taskId);
    setPendingIds([...pendingRef.current]);
    try {
      await change();
    } finally {
      pendingRef.current.delete(taskId);
      setPendingIds([...pendingRef.current]);
    }
  }

  /** Recarrega as abas com itens concluídos ainda no lugar. */
  function releaseHeld() {
    const boxes = [...heldBoxesRef.current];
    heldBoxesRef.current.clear();
    boxes.forEach(markStale);
  }

  function handleFailure(error, box, fallbackMessage, { warnsOffline = false } = {}) {
    const failure = taskChangeFailureOf(error);
    // Sem conexão, a faixa da tela já avisa; sem sessão, o app já foi para o login.
    if (failure === TASK_CHANGE_FAILURE.OFFLINE) {
      onOffline();
      if (!warnsOffline) return;
    }
    if (failure === TASK_CHANGE_FAILURE.SESSION_ENDED) return;

    if (TASK_CHANGE_MESSAGES[failure]) markStale(box);
    showTaskNotice(TASK_CHANGE_MESSAGES[failure] ?? fallbackMessage, {
      bottom: noticeBottom,
      tone: FLOATING_NOTICE_TONES.ATTENTION,
    });
  }

  function undo(task, box) {
    return runOnce(task.id, async () => {
      try {
        changeItem(box, await changeTaskStatus(task.id, TASK_STATUS.TODO, task.version, context));
      } catch (error) {
        handleFailure(error, box, TEXTS.undoError, { warnsOffline: true });
      }
      releaseHeld();
    });
  }

  function complete(item, box) {
    return runOnce(item.id, async () => {
      let task;
      try {
        task = await changeTaskStatus(item.id, TASK_STATUS.DONE, item.version, context);
      } catch (error) {
        handleFailure(error, box, TEXTS.completeError);
        return;
      }

      const completion = {};
      lastCompletionRef.current = completion;
      heldBoxesRef.current.add(box);
      changeItem(box, task);
      showTaskNotice(TEXTS.completed, {
        action: { label: TEXTS.undo, onPress: () => undo(task, box) },
        bottom: noticeBottom,
        onHide: () => {
          if (lastCompletionRef.current === completion) releaseHeld();
        },
      });
    });
  }

  const isCompleting = useCallback((taskId) => pendingIds.includes(taskId), [pendingIds]);

  return { complete, isCompleting };
}
