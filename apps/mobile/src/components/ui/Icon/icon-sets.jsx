import { createContext, useContext } from "react";

/**
 * Desenho dos ícones. O padrão é o do app; o Phosphor Regular é o dos frames de
 * cargo (CARG 07.01 a 07.45), ligado só nas telas de cargo pelo layout delas
 * (SPEC-007, D18). Um nome sem desenho Phosphor continua com o do app.
 */
export const ICON_SETS = Object.freeze({
  DEFAULT: "default",
  PHOSPHOR: "phosphor",
});

const IconSetContext = createContext(ICON_SETS.DEFAULT);

/** Liga o desenho escolhido para todos os ícones de dentro. */
export function IconSetProvider({ value = ICON_SETS.DEFAULT, children }) {
  return <IconSetContext.Provider value={value}>{children}</IconSetContext.Provider>;
}

export function useIconSet() {
  return useContext(IconSetContext);
}
