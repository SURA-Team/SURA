import { Easing } from "react-native";

/**
 * Tempo e ritmo do painel claro das telas de entrada. O painel e o fundo usam o
 * mesmo, para andarem juntos.
 */
export function panelMotion(isOpening) {
  return isOpening
    ? { duration: 420, easing: Easing.out(Easing.cubic) }
    : { duration: 300, easing: Easing.in(Easing.cubic) };
}
