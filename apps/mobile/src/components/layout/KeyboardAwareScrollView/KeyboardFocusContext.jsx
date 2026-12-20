import { createContext, useContext } from "react";

const KeyboardFocusContext = createContext(null);

export function KeyboardFocusProvider({ children, onInputFocus }) {
  return (
    <KeyboardFocusContext.Provider value={onInputFocus}>
      {children}
    </KeyboardFocusContext.Provider>
  );
}

/**
 * Avisa o container de rolagem qual campo acabou de receber foco.
 *
 * Devolve `null` fora de um `KeyboardAwareScrollView`, e é por isso que os
 * inputs chamam com `?.`: uma tela sem o container continua funcionando, só sem
 * a centralização.
 */
export function useKeyboardFocus() {
  return useContext(KeyboardFocusContext);
}
