import { PRESENCE_STATUS } from "@/services/chat/chat-types";
import { REALTIME_STATUS, realtimeClient } from "@/services/chat/realtime/realtime-client";

// Presença dos colegas no aplicativo (SPEC-027, T019; pesquisa, R8).
//
// Guarda em memória o último estado de cada colega recebido em
// `presence.updated` e o entrega às telas pelo gancho `usePresence`. Com a
// conexão em tempo real fora de `open`, o armazenamento é limpo e todos ficam
// sem indicador (CHAT 27.07): a presença volta com o estado inicial da
// assinatura seguinte. Não guarda hora nem nada no aparelho (FR-002; DEC-017 q4).
//
// Só uma tela assina por vez (a em foco): `claim` passa a assinatura a quem a
// pede, e `release` só cancela se a assinatura ainda for de quem a soltou.

const EMPTY = new Map();

/** O estado mostrado: `online`, `away` ou `null` (sem indicador). */
export function visiblePresenceOf(status) {
  return status === PRESENCE_STATUS.ONLINE || status === PRESENCE_STATUS.AWAY ? status : null;
}

/**
 * @param {object} client o cliente em tempo real (`subscribePresence`,
 *   `subscribePresenceUpdated`, `subscribeStatus` e `getSnapshot`).
 */
export function createPresenceStore(client) {
  const listeners = new Set();
  let statuses = EMPTY;
  let open = client.getSnapshot().status === REALTIME_STATUS.OPEN;
  let snapshot = { open, statuses };
  let owner = null;

  function publish() {
    snapshot = { open, statuses };
    for (const listener of [...listeners]) listener();
  }

  client.subscribePresenceUpdated((presences) => {
    const next = new Map(statuses);
    for (const presence of presences) {
      if (typeof presence?.userId === "string") next.set(presence.userId, presence.status);
    }
    statuses = next;
    publish();
  });

  client.subscribeStatus(() => {
    const isOpen = client.getSnapshot().status === REALTIME_STATUS.OPEN;
    if (isOpen === open) return;

    open = isOpen;
    // Fora de `open`, o que estava guardado já não está atualizado.
    if (!isOpen) statuses = EMPTY;
    publish();
  });

  return {
    getSnapshot: () => snapshot,
    subscribe(listener) {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
    /** A tela `key` passa a assinar estes colegas. */
    claim(key, userIds) {
      owner = key;
      client.subscribePresence(userIds);
    },
    /** A tela `key` saiu do foco: cancela, se a assinatura ainda for dela. */
    release(key) {
      if (owner !== key) return;

      owner = null;
      client.subscribePresence([]);
    },
  };
}

export const presenceStore = createPresenceStore(realtimeClient);
