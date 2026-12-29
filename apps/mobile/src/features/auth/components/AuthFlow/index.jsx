import { useCallback, useEffect, useRef, useState } from "react";
import { Animated, Easing, StyleSheet, useWindowDimensions, View } from "react-native";
import ContactSupportScreen from "@/features/auth/components/ContactSupportScreen";
import ForgotPasswordScreen from "@/features/auth/components/ForgotPasswordScreen";
import HelpScreen from "@/features/auth/components/HelpScreen";
import LoginPanel from "@/features/auth/components/LoginPanel";
import LoginScreen from "@/features/auth/components/LoginScreen";
import ResetNewPasswordScreen from "@/features/auth/components/ResetNewPasswordScreen";
import VerifyResetCodeScreen from "@/features/auth/components/VerifyResetCodeScreen";
import useHardwareBack from "@/hooks/useHardwareBack";

const SCREENS = Object.freeze({
  LOGIN: "login",
  // Redefinição de senha em três etapas (ADR-014, TASK-AUTH-033).
  FORGOT_PASSWORD: "forgot-password",
  VERIFY_RESET_CODE: "verify-reset-code",
  RESET_NEW_PASSWORD: "reset-new-password",
  HELP: "help",
  CONTACT_SUPPORT: "contact-support",
});

const EMPTY_RECOVERY = Object.freeze({ email: "", codeSentAt: null, resetToken: null });

export default function AuthFlow({
  visible,
  notice,
  brandHeight,
  onClose,
  onLogin,
  onContactSubmit,
}) {
  const { width } = useWindowDimensions();
  const [currentScreen, setCurrentScreen] = useState(SCREENS.LOGIN);
  const [outgoingScreen, setOutgoingScreen] = useState(null);
  const [direction, setDirection] = useState("forward");
  // Estado da redefinição de senha, só em memória: o e-mail informado, a hora
  // do último pedido aceito (para os 60 s do reenvio) e o `resetToken`, que
  // nunca vai para o armazenamento do aparelho e some ao sair da nova senha.
  const [recovery, setRecovery] = useState(EMPTY_RECOVERY);
  const historyRef = useRef([]);
  const [transitionProgress] = useState(() => new Animated.Value(1));
  const isTransitioningRef = useRef(false);
  const [wasVisible, setWasVisible] = useState(visible);

  // Ao fechar o painel, o fluxo volta ao login. O estado é ajustado durante a
  // renderização, e não num efeito, para não renderizar duas vezes.
  if (visible !== wasVisible) {
    setWasVisible(visible);
    if (!visible) {
      setOutgoingScreen(null);
      setCurrentScreen(SCREENS.LOGIN);
      setRecovery(EMPTY_RECOVERY);
    }
  }

  const changeScreen = useCallback(
    (nextScreen, nextDirection) => {
      if (nextScreen === currentScreen || isTransitioningRef.current) return;

      isTransitioningRef.current = true;
      setOutgoingScreen(currentScreen);
      setDirection(nextDirection);
      setCurrentScreen(nextScreen);
      transitionProgress.setValue(0);

      requestAnimationFrame(() => {
        Animated.timing(transitionProgress, {
          toValue: 1,
          duration: 320,
          easing: Easing.out(Easing.cubic),
          useNativeDriver: true,
        }).start(({ finished }) => {
          if (finished) setOutgoingScreen(null);
          isTransitioningRef.current = false;
        });
      });
    },
    [currentScreen, transitionProgress],
  );

  const navigateTo = useCallback(
    (nextScreen) => {
      historyRef.current.push(currentScreen);
      changeScreen(nextScreen, "forward");
    },
    [changeScreen, currentScreen],
  );

  const returnToLogin = useCallback(() => {
    historyRef.current = [];
    setRecovery((current) => ({ ...current, resetToken: null }));
    changeScreen(SCREENS.LOGIN, "back");
  }, [changeScreen]);

  const handleBack = useCallback(() => {
    if (currentScreen === SCREENS.LOGIN) {
      onClose?.();
      return;
    }

    if (currentScreen === SCREENS.RESET_NEW_PASSWORD) {
      setRecovery((current) => ({ ...current, resetToken: null }));
    }

    const previousScreen = historyRef.current.pop() ?? SCREENS.LOGIN;
    changeScreen(previousScreen, "back");
  }, [changeScreen, currentScreen, onClose]);

  const handleCodeRequested = useCallback((email) => {
    setRecovery({ email, codeSentAt: Date.now(), resetToken: null });
  }, []);

  const handleCodeResent = useCallback(() => {
    setRecovery((current) => ({ ...current, codeSentAt: Date.now() }));
  }, []);

  // O código já foi consumido: a verificação sai do histórico, e o voltar da
  // nova senha leva ao pedido de um código novo.
  const handleCodeVerified = useCallback(
    (resetToken) => {
      setRecovery((current) => ({ ...current, resetToken }));
      changeScreen(SCREENS.RESET_NEW_PASSWORD, "forward");
    },
    [changeScreen],
  );

  // Proposto: tentativas esgotadas ou `resetToken` recusado voltam ao pedido
  // do código, com o e-mail preenchido.
  const restartRecovery = useCallback(() => {
    historyRef.current = [SCREENS.LOGIN];
    setRecovery((current) => ({ ...current, resetToken: null }));
    changeScreen(SCREENS.FORGOT_PASSWORD, "back");
  }, [changeScreen]);

  const finishRecovery = useCallback(() => {
    historyRef.current = [];
    setRecovery(EMPTY_RECOVERY);
    changeScreen(SCREENS.LOGIN, "back");
  }, [changeScreen]);

  // Com o painel aberto, o voltar do Android espelha o botão "Voltar": recua uma
  // sub-tela ou fecha o painel. Fechado, o hook nem registra o listener e o
  // padrão volta a valer (minimizar o app na landing).
  const handleHardwareBack = useCallback(() => {
    handleBack();
    return true;
  }, [handleBack]);

  useHardwareBack(handleHardwareBack, { enabled: visible });

  useEffect(() => {
    if (!visible) {
      historyRef.current = [];
      transitionProgress.stopAnimation();
      transitionProgress.setValue(1);
      isTransitioningRef.current = false;
    }
  }, [transitionProgress, visible]);

  function renderScreen(screen) {
    switch (screen) {
      case SCREENS.FORGOT_PASSWORD:
        return (
          <ForgotPasswordScreen
            initialEmail={recovery.email}
            lastSentAt={recovery.codeSentAt}
            onCodeRequested={handleCodeRequested}
            onEnterCode={() => navigateTo(SCREENS.VERIFY_RESET_CODE)}
            onBackToLogin={returnToLogin}
          />
        );
      case SCREENS.VERIFY_RESET_CODE:
        return (
          <VerifyResetCodeScreen
            email={recovery.email}
            lastSentAt={recovery.codeSentAt}
            onCodeResent={handleCodeResent}
            onVerified={handleCodeVerified}
            onRestart={restartRecovery}
          />
        );
      case SCREENS.RESET_NEW_PASSWORD:
        return (
          <ResetNewPasswordScreen
            resetToken={recovery.resetToken}
            onDone={finishRecovery}
            onRestart={restartRecovery}
          />
        );
      case SCREENS.HELP:
        return (
          <HelpScreen
            onForgotPassword={() => navigateTo(SCREENS.FORGOT_PASSWORD)}
            onContactSupport={() => navigateTo(SCREENS.CONTACT_SUPPORT)}
          />
        );
      case SCREENS.CONTACT_SUPPORT:
        return <ContactSupportScreen onSubmit={onContactSubmit} />;
      case SCREENS.LOGIN:
      default:
        return (
          <LoginScreen
            notice={notice}
            onSubmit={onLogin}
            onForgotPassword={() => navigateTo(SCREENS.FORGOT_PASSWORD)}
            onHelp={() => navigateTo(SCREENS.HELP)}
          />
        );
    }
  }

  const incomingStart = direction === "forward" ? width : -width;
  const outgoingEnd = direction === "forward" ? -width : width;
  const incomingTranslateX = transitionProgress.interpolate({
    inputRange: [0, 1],
    outputRange: [incomingStart, 0],
  });
  const outgoingTranslateX = transitionProgress.interpolate({
    inputRange: [0, 1],
    outputRange: [0, outgoingEnd],
  });

  return (
    <LoginPanel
      visible={visible}
      screenKey={currentScreen}
      brandHeight={brandHeight}
      onBack={handleBack}
    >
      <View style={styles.transitionViewport}>
        {outgoingScreen ? (
          <Animated.View
            pointerEvents="none"
            style={[styles.outgoingScreen, { transform: [{ translateX: outgoingTranslateX }] }]}
          >
            {renderScreen(outgoingScreen)}
          </Animated.View>
        ) : null}
        <Animated.View style={{ transform: [{ translateX: incomingTranslateX }] }}>
          {renderScreen(currentScreen)}
        </Animated.View>
      </View>
    </LoginPanel>
  );
}

const styles = StyleSheet.create({
  transitionViewport: { position: "relative", overflow: "hidden" },
  outgoingScreen: { position: "absolute", top: 0, right: 0, left: 0 },
});
