import { router } from "expo-router";
import { useCallback } from "react";
import useHardwareBack from "./useHardwareBack";

/**
 * Volta para a tela anterior ou, sem histórico (link direto, recarga na web),
 * abre `fallbackPath`.
 */
export function useLeave(fallbackPath) {
  return useCallback(() => {
    if (router.canGoBack()) router.back();
    else router.replace(fallbackPath);
  }, [fallbackPath]);
}

/** Faz o voltar do Android executar `action` em vez do padrão. */
export function useHardwareBackAction(action) {
  useHardwareBack(
    useCallback(() => {
      action();
      return true;
    }, [action]),
  );
}

/** `useLeave` ligado também ao voltar do Android. Devolve a função de sair. */
export default function useBackTo(fallbackPath) {
  const leave = useLeave(fallbackPath);
  useHardwareBackAction(leave);

  return leave;
}
