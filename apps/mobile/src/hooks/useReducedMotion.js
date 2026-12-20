import { useEffect, useState } from "react";
import { AccessibilityInfo } from "react-native";

/**
 * Informa se o sistema pede redução de movimento.
 *
 * Começa em `false` para que a primeira renderização já tenha uma duração de
 * animação válida; o valor real chega logo depois e só encurta as animações
 * seguintes. Quem precisa bloquear a interface até saber a preferência (como a
 * animação de abertura) deve tratar o estado indefinido por conta própria.
 */
export default function useReducedMotion() {
  const [prefersReducedMotion, setPrefersReducedMotion] = useState(false);

  useEffect(() => {
    let isMounted = true;

    AccessibilityInfo.isReduceMotionEnabled()
      .then((isEnabled) => {
        if (isMounted) setPrefersReducedMotion(isEnabled);
      })
      .catch(() => {});

    const subscription = AccessibilityInfo.addEventListener(
      "reduceMotionChanged",
      setPrefersReducedMotion,
    );

    return () => {
      isMounted = false;
      subscription.remove();
    };
  }, []);

  return prefersReducedMotion;
}
