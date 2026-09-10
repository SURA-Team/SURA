import LottieView from "lottie-react-native";
import { useCallback, useEffect, useRef, useState } from "react";
import { AccessibilityInfo, StyleSheet, View } from "react-native";
import appOpeningSource from "@/assets/animations/app-opening.json";
import ScreenBackground from "@/components/layout/ScreenBackground";
import { colors } from "@/theme";

// A animação tem 144 frames a 30 fps (4,8s). O timeout cobre a duração cheia
// com folga para o app abrir mesmo se `onAnimationFinish` nunca disparar.
const SAFETY_TIMEOUT_MS = 6000;

/**
 * Abertura do app: o Lottie é desenhado sobre o `ScreenBackground`, o mesmo
 * gradiente da tela `index`, para que a transição entre a abertura e a landing
 * seja contínua.
 *
 * O JSON exportado ainda traz a camada "01 — Gradiente de referência", que
 * aponta para `images/img_0.jpg` — arquivo que não existe no repositório. Essa
 * camada é apenas a referência de gradiente usada no After Effects e deve sair
 * na reexportação definitiva. Enquanto isso, o asset ausente simplesmente não é
 * desenhado e o gradiente real do app aparece no lugar. Nenhuma outra camada da
 * composição é opaca (não há solid nem `bg`), então o fundo é transparente.
 */
export default function AppOpening({
  accessibilityLabel = "Abertura do aplicativo",
  onFinish,
  onReady,
}) {
  // `null` enquanto a preferência de acessibilidade ainda não foi lida.
  const [prefersReducedMotion, setPrefersReducedMotion] = useState(null);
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

  // Rede de segurança: libera o conteúdo mesmo se a animação travar ou se o
  // callback de término não chegar.
  useEffect(() => {
    const timeoutId = setTimeout(finish, SAFETY_TIMEOUT_MS);

    return () => clearTimeout(timeoutId);
  }, [finish]);

  // Com redução de movimento ativa a animação não é exibida e a abertura é
  // encerrada assim que a preferência é conhecida.
  useEffect(() => {
    if (prefersReducedMotion) finish();
  }, [finish, prefersReducedMotion]);

  return (
    <View onLayout={handleLayout} style={styles.container}>
      <ScreenBackground>
        <View
          accessible
          accessibilityLabel={accessibilityLabel}
          accessibilityRole="image"
          style={styles.stage}
        >
          {prefersReducedMotion === false ? (
            <LottieView
              autoPlay
              loop={false}
              onAnimationFailure={finish}
              onAnimationFinish={finish}
              resizeMode="contain"
              source={appOpeningSource}
              style={styles.animation}
            />
          ) : null}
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
    flex: 1,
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
