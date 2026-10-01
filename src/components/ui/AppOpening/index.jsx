import LottieView from "lottie-react-native";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  AccessibilityInfo,
  StyleSheet,
  useWindowDimensions,
  View,
} from "react-native";
import appOpeningSource from "@/assets/animations/app-opening.json";
import ScreenBackground from "@/components/layout/ScreenBackground";
import { colors } from "@/theme";

// 144 frames a 30 fps = 4,8s.
const DURATION_MS = (appOpeningSource.op / appOpeningSource.fr) * 1000;

// Rede de segurança: cobre a duração cheia com folga para o app abrir mesmo se
// `onAnimationFinish` nunca disparar. Só começa a contar quando a abertura
// passa a ser exibida — antes disso o splash nativo ainda cobre a tela.
const SAFETY_TIMEOUT_MS = DURATION_MS + 1500;

// Com redução de movimento a abertura vira um quadro estático: o último frame
// da animação fica visível por um instante, em vez de a marca não aparecer.
const REDUCED_MOTION_HOLD_MS = 900;

// Se a composição demorar demais (ou nunca carregar), a abertura se declara
// pronta assim mesmo: o splash nativo nunca fica presa na tela por causa disso.
const READY_FALLBACK_MS = 2500;

/**
 * Abertura do app: o Lottie é desenhado sobre o `ScreenBackground`, o mesmo
 * gradiente da tela `index`, para que a transição entre a abertura e a landing
 * seja contínua. Nenhuma camada da composição é opaca (não há solid nem `bg`),
 * então o fundo do Lottie é transparente e o gradiente real aparece atrás.
 *
 * A animação só toca quando `isActive` fica verdadeiro. O `autoPlay` do
 * `LottieView` começa a tocar assim que o ref é capturado, o que aconteceria
 * ainda por baixo do splash nativo — o usuário veria apenas o fim da abertura.
 */
export default function AppOpening({
  accessibilityLabel = "Abertura do aplicativo",
  isActive = false,
  onFinish,
  onReady,
}) {
  // A dimensão vem da janela, e não só do `absoluteFill`, para o Lottie nunca ser
  // medido em 0px enquanto o layout do pai ainda não foi resolvido.
  const { height: windowHeight, width: windowWidth } = useWindowDimensions();

  // `null` enquanto a preferência de acessibilidade ainda não foi lida.
  const [prefersReducedMotion, setPrefersReducedMotion] = useState(null);
  const lottieRef = useRef(null);
  const hasFinishedRef = useRef(false);
  const hasNotifiedReadyRef = useRef(false);
  const hasLaidOutRef = useRef(false);
  const hasCompositionRef = useRef(false);

  const finish = useCallback(() => {
    if (hasFinishedRef.current) return;
    hasFinishedRef.current = true;
    onFinish?.();
  }, [onFinish]);

  // A abertura só se declara pronta quando o fundo já foi pintado (primeiro
  // layout) e a composição do Lottie já foi parseada. São os dois requisitos
  // para o splash nativo poder sair: sem o layout apareceria um quadro em
  // branco, e sem a composição o usuário encararia o gradiente parado durante
  // o parse do JSON (~900 KB) antes de a animação enfim começar.
  const notifyReadyIfPossible = useCallback(() => {
    if (hasNotifiedReadyRef.current) return;
    if (!hasLaidOutRef.current || !hasCompositionRef.current) return;
    hasNotifiedReadyRef.current = true;
    onReady?.();
  }, [onReady]);

  const handleLayout = useCallback(() => {
    hasLaidOutRef.current = true;
    notifyReadyIfPossible();
  }, [notifyReadyIfPossible]);

  const handleCompositionLoaded = useCallback(() => {
    hasCompositionRef.current = true;
    notifyReadyIfPossible();
  }, [notifyReadyIfPossible]);

  useEffect(() => {
    const timeoutId = setTimeout(() => {
      hasLaidOutRef.current = true;
      hasCompositionRef.current = true;
      notifyReadyIfPossible();
    }, READY_FALLBACK_MS);

    return () => clearTimeout(timeoutId);
  }, [notifyReadyIfPossible]);

  useEffect(() => {
    let isMounted = true;

    AccessibilityInfo.isReduceMotionEnabled()
      .then((isEnabled) => {
        if (isMounted) setPrefersReducedMotion(isEnabled);
      })
      .catch(() => {
        if (isMounted) setPrefersReducedMotion(false);
      });

    return () => {
      isMounted = false;
    };
  }, []);

  useEffect(() => {
    if (!isActive || prefersReducedMotion === null) return undefined;

    if (!prefersReducedMotion) lottieRef.current?.play();

    const timeoutId = setTimeout(
      finish,
      prefersReducedMotion ? REDUCED_MOTION_HOLD_MS : SAFETY_TIMEOUT_MS,
    );

    return () => clearTimeout(timeoutId);
  }, [finish, isActive, prefersReducedMotion]);

  return (
    <View
      onLayout={handleLayout}
      style={[styles.container, { height: windowHeight, width: windowWidth }]}
    >
      <ScreenBackground>
        <View
          accessible
          accessibilityLabel={accessibilityLabel}
          accessibilityRole="image"
          style={styles.stage}
        >
          {prefersReducedMotion === null ? null : (
            <LottieView
              ref={lottieRef}
              autoPlay={false}
              loop={false}
              onAnimationFailure={finish}
              onAnimationFinish={finish}
              onAnimationLoaded={handleCompositionLoaded}
              // Sem movimento, o Lottie fica parado no último frame.
              progress={prefersReducedMotion ? 1 : 0}
              resizeMode="contain"
              source={appOpeningSource}
              style={styles.animation}
            />
          )}
        </View>
      </ScreenBackground>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    // `absoluteFill`: no React Native 0.86 o `absoluteFillObject` não existe
    // mais, e espalhá-lo deixava a abertura no fluxo, abaixo da navegação.
    ...StyleSheet.absoluteFill,
    // Base sob o gradiente, na mesma cor do splash nativo definido em
    // `app.json`, para não haver quadro branco antes do gradiente pintar.
    backgroundColor: colors.background.splash,
  },
  stage: {
    // `flex: 1` aqui dependeria de o pai ter altura definida; o absoluteFill
    // sobre o container já dimensionado é o que garante os 100% da tela.
    ...StyleSheet.absoluteFill,
    alignItems: "center",
    justifyContent: "center",
  },
  animation: {
    width: "100%",
    height: "100%",
    // `contain` preserva a proporção 780x1440; as sobras revelam o gradiente.
    backgroundColor: "transparent",
  },
});
