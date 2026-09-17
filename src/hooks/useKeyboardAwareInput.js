import { useCallback, useRef } from "react";
import { useKeyboardFocus } from "@/components/layout/KeyboardAwareScrollView/KeyboardFocusContext";

export const OUTSIDE_CONTAINER_WARNING =
  "Campo focado fora de um KeyboardAwareScrollView ou KeyboardAwareFlatList: " +
  "ele não será centralizado acima do teclado. Use um desses containers como " +
  "rolagem da tela ou do modal que contém o campo.";

/**
 * Liga um input ao container de rolagem que centraliza o campo focado.
 *
 * Devolve um `onFocus` já composto: o do chamador continua sendo chamado, e o
 * aviso ao container acontece além dele, nunca no lugar dele.
 *
 * A ref fica com o componente, e não é devolvida daqui, para que o `ref` do
 * `TextInput` não passe por um objeto montado dentro de um hook — o que faria a
 * regra `react-hooks/refs` acusar leitura de ref durante a renderização.
 *
 * Fora de um `KeyboardAwareScrollView` não há contexto, e aí o hook só repassa o
 * `onFocus` recebido — a tela funciona igual, sem a centralização. Como isso é
 * sempre esquecimento, e já passou despercebido, em desenvolvimento o primeiro
 * foco de cada campo nessa situação gera um aviso.
 *
 * @param {object} inputRef ref que aponta para o `TextInput`.
 * @param {(event: object) => void} [onFocus] callback de quem usa o componente.
 */
export default function useKeyboardAwareInput(inputRef, onFocus) {
  const registerFocusedInput = useKeyboardFocus();
  // Um aviso por campo basta; repetir a cada foco só enche o console.
  const hasWarnedRef = useRef(false);

  return useCallback(
    (event) => {
      if (registerFocusedInput) {
        registerFocusedInput(inputRef.current);
      } else if (__DEV__ && !hasWarnedRef.current) {
        hasWarnedRef.current = true;
        console.warn(OUTSIDE_CONTAINER_WARNING);
      }

      onFocus?.(event);
    },
    [inputRef, onFocus, registerFocusedInput],
  );
}
