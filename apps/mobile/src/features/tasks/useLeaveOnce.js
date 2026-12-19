import { useFocusEffect } from "expo-router";
import { useCallback, useRef } from "react";
import { useHardwareBackAction, useLeave } from "@/hooks/useBackTo";

/**
 * Sair de uma tela da tarefa uma vez só, e só enquanto ela está em foco. A saída pode
 * ser pedida por dois caminhos ao mesmo tempo (o toque e uma resposta, ou duas
 * respostas) ou por uma resposta que chega depois de a pessoa sair: sem a trava, a
 * segunda voltaria também a tela seguinte.
 *
 * @param {string} fallbackPath para onde ir quando não há tela anterior.
 * @returns {{ leave: () => void, canLeave: () => boolean }} `canLeave` diz se a tela
 * ainda está em foco e sem sair, para só avisar o motivo de quem de fato sai.
 */
export default function useLeaveOnce(fallbackPath) {
  const goBack = useLeave(fallbackPath);
  const canLeaveRef = useRef(false);

  useFocusEffect(
    useCallback(() => {
      canLeaveRef.current = true;

      return () => {
        canLeaveRef.current = false;
      };
    }, []),
  );

  const canLeave = useCallback(() => canLeaveRef.current, []);
  const leave = useCallback(() => {
    if (!canLeaveRef.current) return;

    canLeaveRef.current = false;
    goBack();
  }, [goBack]);

  return { leave, canLeave };
}

/** `useLeaveOnce` ligado também ao voltar do Android. */
export function useBackOnce(fallbackPath) {
  const leaving = useLeaveOnce(fallbackPath);
  useHardwareBackAction(leaving.leave);

  return leaving;
}
