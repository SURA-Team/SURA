import { useEffect, useState } from "react";
import { getResendSecondsLeft } from "@/features/auth/password-reset-model";

/**
 * Segundos que faltam para liberar um novo pedido de código (60 s do
 * ADR-014), contados a partir do último pedido aceito e atualizados a cada
 * segundo enquanto a espera dura.
 */
export default function useResendCountdown(lastSentAt) {
  const [now, setNow] = useState(Date.now);

  useEffect(() => {
    if (!lastSentAt) return undefined;

    const interval = setInterval(() => {
      const current = Date.now();
      setNow(current);
      if (!getResendSecondsLeft(lastSentAt, current)) clearInterval(interval);
    }, 1000);

    return () => clearInterval(interval);
  }, [lastSentAt]);

  return getResendSecondsLeft(lastSentAt, now);
}
