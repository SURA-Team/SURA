import { useFocusEffect } from "expo-router";
import { useCallback } from "react";
import { BackHandler } from "react-native";

/**
 * Intercepta o botão voltar do Android enquanto a tela estiver em foco.
 *
 * O `handler` deve devolver `true` quando consumir o toque. Sem nenhum listener
 * ativo (ou devolvendo `false`) o React Native aplica o padrão — e como todas as
 * rotas navegam com `replace`, o padrão é minimizar o app.
 *
 * No iOS o evento nunca é emitido, então o hook é inofensivo lá.
 */
export default function useHardwareBack(handler, { enabled = true } = {}) {
  useFocusEffect(
    useCallback(() => {
      if (!enabled) return undefined;

      const subscription = BackHandler.addEventListener(
        "hardwareBackPress",
        handler,
      );

      return () => subscription.remove();
    }, [enabled, handler]),
  );
}
