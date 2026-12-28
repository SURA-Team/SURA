import { useEffect } from "react";
import useServiceContext from "@/features/users/useServiceContext";
import useAuth from "@/hooks/useAuth";
import { realtimeClient } from "@/services/chat/realtime/realtime-client";
import { markUserInteraction, setInactivityTimeout } from "@/services/chat/realtime/user-activity";

/**
 * Abre a conexão em tempo real do Chat enquanto o colaborador está nas telas
 * do Chat e a fecha ao sair delas, inclusive no logout (SPEC-024, T043;
 * pesquisa, R6). Usado pelo layout do Chat.
 *
 * A janela de inatividade da regra de interação é a da sessão
 * (`sessionInactivityTimeout`, ADR-005), e entrar no Chat conta como
 * interação.
 */
export default function useRealtimeConnection() {
  const context = useServiceContext();
  const { session } = useAuth();
  const inactivityTimeout = session?.sessionInactivityTimeout;

  useEffect(() => {
    setInactivityTimeout(inactivityTimeout);
  }, [inactivityTimeout]);

  useEffect(() => {
    if (!context.userId) return undefined;

    markUserInteraction();
    realtimeClient.start(context);

    return () => realtimeClient.stop();
  }, [context]);
}
