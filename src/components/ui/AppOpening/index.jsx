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
  // O `_layout` raiz não repassa altura definida para cá, então um
  // `position: absolute` com `top: 0`/`bottom: 0` resolvia a largura mas ficava
  // com altura 0, e o Lottie era medido em 0px sem desenhar nada. A dimensão
  // vem da janela para não depender disso.
  const { height: windowHeight, width: windowWidth } = useWindowDimensions();

  // `null` enquanto a preferência de acessibilidade ainda não foi lida.
  const [prefersReducedMotion, setPrefersReducedMotion] = useState(null);
  const lottieRef = useRef(null);
  const hasFinishedRef = useRef(false);
  const hasNotifiedReadyRef = useRef(false);

  const finish = useCallback(() => {
    if (hasFinishedRef.current) return;
    hasFinishedRef.current = true;
    onFinish?.();
  }, [onFinish]);

  // O primeiro layout garante que o fundo já foi pintado: é o sinal de que o
  // splash nativo pode sair sem expor uma tela em branco no meio do caminho.
  const handleLayout = useCallback(() => {
    if (hasNotifiedReadyRef.current) return;
    hasNotifiedReadyRef.current = true;
    onReady?.();
  }, [onReady]);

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
              // O recorte do "A" no foguete é feito com Merge Paths, que no
              // Android só é aplicado com esta flag ligada.
              enableMergePathsAndroidForKitKatAndAbove
              loop={false}
              onAnimationFailure={finish}
              onAnimationFinish={finish}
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
    ...StyleSheet.absoluteFillObject,
    // Base sob o gradiente, na mesma cor do splash nativo definido em
    // `app.json`, para não haver quadro branco antes do gradiente pintar.
    backgroundColor: colors.background.splash,
  },
  stage: {
    // `flex: 1` aqui dependeria de o pai ter altura definida; o absoluteFill
    // sobre o container já dimensionado é o que garante os 100% da tela.
    ...StyleSheet.absoluteFillObject,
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
