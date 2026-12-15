import { useCallback, useState, useSyncExternalStore } from "react";
import { realtimeClient } from "@/services/chat/realtime/realtime-client";

// Situação da conexão em tempo real para as telas do Chat (SPEC-024, T064;
// CHAT 24.09 e 24.10; pesquisa, R15).
//
// `isOffline` vale quando o `expo-network` diz que o aparelho está sem rede ou
// quando a conexão em tempo real está fechada há mais de 5 segundos; volta a
// `false` quando a conexão reabre. `reconnectedNotice` é o aviso flutuante de
// que a conexão voltou, depois de um aviso de sem conexão; some com
// `hideReconnectedNotice`.

export const RECONNECTED_NOTICE = "Conectado de novo.";

export default function useRealtimeStatus() {
  const snapshot = useSyncExternalStore(
    realtimeClient.subscribeStatus,
    realtimeClient.getSnapshot,
    realtimeClient.getSnapshot,
  );
  // A reconexão que já estava na tela ao montar não vira aviso.
  const [seenReconnectedAt, setSeenReconnectedAt] = useState(
    () => realtimeClient.getSnapshot().reconnectedAt,
  );
  const hideReconnectedNotice = useCallback(
    () => setSeenReconnectedAt(realtimeClient.getSnapshot().reconnectedAt),
    [],
  );
  const showsReconnected =
    snapshot.reconnectedAt !== null && snapshot.reconnectedAt !== seenReconnectedAt;

  return {
    isOffline: snapshot.isOffline,
    reconnectedNotice: showsReconnected && !snapshot.isOffline ? RECONNECTED_NOTICE : null,
    hideReconnectedNotice,
  };
}
