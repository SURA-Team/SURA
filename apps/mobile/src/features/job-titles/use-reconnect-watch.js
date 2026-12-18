import { useEffect, useRef } from "react";
import { isOnline } from "@/services/network/network-service";

// Intervalo entre as conferências da conexão enquanto a faixa aparece.
export const RECONNECT_CHECK_INTERVAL_MS = 3000;

/**
 * Faixa de sem conexão sem **Tentar novamente** (DEC-096 q3; seção 4.1 da
 * especificação de UX/UI): enquanto `active`, confere a conexão por `isOnline()`
 * (o `expo-network` que o app já usa) e chama `onReconnect` uma vez quando ela
 * volta, para a tela tirar a faixa e liberar o que estava bloqueado.
 *
 * A conferência periódica é escolha de implementação: a decisão só pede que o
 * aplicativo perceba sozinho a volta da conexão.
 */
export default function useReconnectWatch(active, onReconnect) {
  const onReconnectRef = useRef(onReconnect);

  useEffect(() => {
    onReconnectRef.current = onReconnect;
  }, [onReconnect]);

  useEffect(() => {
    if (!active) return undefined;

    let isCurrent = true;
    let isChecking = false;
    const timer = setInterval(async () => {
      if (isChecking) return;
      isChecking = true;
      const online = await isOnline();
      isChecking = false;
      if (!isCurrent || !online) return;
      isCurrent = false;
      clearInterval(timer);
      onReconnectRef.current?.();
    }, RECONNECT_CHECK_INTERVAL_MS);

    return () => {
      isCurrent = false;
      clearInterval(timer);
    };
  }, [active]);
}
