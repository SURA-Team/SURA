import { router } from "expo-router";
import { useCallback } from "react";
import useHardwareBack from "@/hooks/useHardwareBack";
import { discardChangesDialog } from "./link-dialogs";

/**
 * Saída de uma seleção de Vínculos: "Cancelar", "Voltar" e o voltar do Android
 * pedem confirmação quando há alteração não salva (VINC 10.1 a 10.4); sem
 * alteração, a tela fecha sem perguntar. `fallback` é a rota de quem chegou
 * direto, sem tela anterior na pilha.
 */
export default function useLeaveGuard({ isDirty, fallback, setDialog }) {
  const leave = useCallback(() => {
    if (router.canGoBack()) router.back();
    else router.replace(fallback);
  }, [fallback]);

  const requestLeave = useCallback(() => {
    if (isDirty) setDialog(discardChangesDialog(leave));
    else leave();
  }, [isDirty, leave, setDialog]);

  useHardwareBack(
    useCallback(() => {
      requestLeave();
      return true;
    }, [requestLeave]),
  );

  return { leave, requestLeave };
}
