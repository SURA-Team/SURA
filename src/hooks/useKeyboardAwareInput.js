import { useCallback, useRef } from "react";
import { useKeyboardFocus } from "@/components/layout/KeyboardAwareScrollView/KeyboardFocusContext";

/**
 * Liga um input ao container de rolagem que centraliza o campo focado.
 *
 * Devolve a ref a usar no `TextInput` e um `onFocus` já composto: o do chamador
 * continua sendo chamado, e o aviso ao container acontece além dele, nunca no
 * lugar dele.
 *
 * Fora de um `KeyboardAwareScrollView` não há contexto, e aí o hook só repassa o
 * `onFocus` recebido — a tela funciona igual, sem a centralização.
 *
 * @param {object} [inputRef] ref fornecida por quem usa o componente. Quando
 *   vem, é ela que aponta para o `TextInput`; a interna fica de lado.
 * @param {(event: object) => void} [onFocus] callback de quem usa o componente.
 */
export default function useKeyboardAwareInput({ inputRef, onFocus } = {}) {
  const internalRef = useRef(null);
  const registerFocusedInput = useKeyboardFocus();
  const effectiveRef = inputRef ?? internalRef;

  const handleFocus = useCallback(
    (event) => {
      registerFocusedInput?.(effectiveRef.current);
      onFocus?.(event);
    },
    [effectiveRef, onFocus, registerFocusedInput],
  );

  return { inputRef: effectiveRef, onFocus: handleFocus };
}
