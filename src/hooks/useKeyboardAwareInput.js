import { useCallback } from "react";
import { useKeyboardFocus } from "@/components/layout/KeyboardAwareScrollView/KeyboardFocusContext";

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
 * `onFocus` recebido — a tela funciona igual, sem a centralização.
 *
 * @param {object} inputRef ref que aponta para o `TextInput`.
 * @param {(event: object) => void} [onFocus] callback de quem usa o componente.
 */
export default function useKeyboardAwareInput(inputRef, onFocus) {
  const registerFocusedInput = useKeyboardFocus();

  return useCallback(
    (event) => {
      registerFocusedInput?.(inputRef.current);
      onFocus?.(event);
    },
    [inputRef, onFocus, registerFocusedInput],
  );
}
