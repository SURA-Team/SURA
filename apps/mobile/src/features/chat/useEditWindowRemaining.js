import { useEffect, useMemo, useSyncExternalStore } from "react";
import { remainingEditMsOf } from "./message-change-model";

// Contagem do tempo restante para editar e excluir a própria mensagem (SPEC-031,
// T045; CHAT 31.01, cenário 1.7, FR-008, DEC-090 q1). O fim vem de
// `editableUntil`, que o servidor devolve já somado à janela (plano, decisão de
// 2026-12-14): o aplicativo não soma 15 minutos a `createdAt` (princípio VIII).
// O servidor continua conferindo o prazo; a contagem só mostra o tempo e
// avisa a tela quando ele acaba, para esconder as ações (CHAT 31.02).
//
// Esta camada não formata o tempo: o texto é do frame do Figma.

const SECOND_MS = 1000;

/**
 * Contagem fora do React: `{ start, dispose, getSnapshot, subscribe }`, com
 * `getSnapshot()` devolvendo os milissegundos que faltam, nunca negativos.
 *
 * Atualiza a cada virada de segundo do tempo restante e para no zero; sem
 * `editableUntil` (mensagem de outra pessoa ou excluída), fica em zero sem
 * agendar nada. `dispose` cancela o agendamento.
 *
 * @param {string | undefined} editableUntil
 * @param {{ now?: () => number, setTimer?: Function, clearTimer?: Function }} [deps]
 */
export function createEditWindowCountdown(editableUntil, deps = {}) {
  const now = deps.now ?? (() => Date.now());
  const setTimer = deps.setTimer ?? ((callback, ms) => setTimeout(callback, ms));
  const clearTimer = deps.clearTimer ?? ((timer) => clearTimeout(timer));
  const listeners = new Set();
  const read = () => remainingEditMsOf({ editableUntil }, now());

  let remainingMs = read();
  let timer = null;
  let started = false;

  function schedule() {
    if (!started || remainingMs <= 0) return;

    // Até a próxima virada de segundo, para a contagem não atrasar.
    const delay = remainingMs % SECOND_MS || SECOND_MS;
    timer = setTimer(tick, delay);
  }

  function tick() {
    timer = null;
    if (!started) return;

    const next = read();
    if (next !== remainingMs) {
      remainingMs = next;
      for (const listener of [...listeners]) listener();
    }
    schedule();
  }

  return {
    start() {
      if (started) return;
      started = true;
      remainingMs = read();
      schedule();
    },
    dispose() {
      started = false;
      if (timer !== null) clearTimer(timer);
      timer = null;
    },
    getSnapshot: () => remainingMs,
    subscribe(listener) {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
  };
}

/**
 * Milissegundos que faltam até `editableUntil` da mensagem, atualizados a cada
 * segundo enquanto a tela está aberta, e zero quando o prazo acaba.
 *
 * @param {{ editableUntil?: string } | null | undefined} message
 */
export default function useEditWindowRemaining(message) {
  const editableUntil = message?.editableUntil;
  const countdown = useMemo(() => createEditWindowCountdown(editableUntil), [editableUntil]);

  useEffect(() => {
    countdown.start();

    return () => countdown.dispose();
  }, [countdown]);

  return useSyncExternalStore(countdown.subscribe, countdown.getSnapshot, countdown.getSnapshot);
}
