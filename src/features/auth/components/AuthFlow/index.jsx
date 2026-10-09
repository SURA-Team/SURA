import { useCallback, useEffect, useRef, useState } from "react";
import { Animated, Easing, StyleSheet, useWindowDimensions, View } from "react-native";
import ContactSupportScreen from "@/features/auth/components/ContactSupportScreen";
import ForgotPasswordScreen from "@/features/auth/components/ForgotPasswordScreen";
import HelpScreen from "@/features/auth/components/HelpScreen";
import LoginPanel from "@/features/auth/components/LoginPanel";
import LoginScreen from "@/features/auth/components/LoginScreen";
import useHardwareBack from "@/hooks/useHardwareBack";

const SCREENS = Object.freeze({
  LOGIN: "login",
  FORGOT_PASSWORD: "forgot-password",
  HELP: "help",
  CONTACT_SUPPORT: "contact-support",
});

export default function AuthFlow({
  visible,
  notice,
  onClose,
  onLogin,
  onContactSubmit,
}) {
  const { width } = useWindowDimensions();
  const [currentScreen, setCurrentScreen] = useState(SCREENS.LOGIN);
  const [outgoingScreen, setOutgoingScreen] = useState(null);
  const [direction, setDirection] = useState("forward");
  const historyRef = useRef([]);
  const transitionProgress = useRef(new Animated.Value(1)).current;
  const isTransitioningRef = useRef(false);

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
    changeScreen(SCREENS.LOGIN, "back");
  }, [changeScreen]);

  const handleBack = useCallback(() => {
    if (currentScreen === SCREENS.LOGIN) {
      onClose?.();
      return;
    }

    const previousScreen = historyRef.current.pop() ?? SCREENS.LOGIN;
    changeScreen(previousScreen, "back");
  }, [changeScreen, currentScreen, onClose]);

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
      setOutgoingScreen(null);
      setCurrentScreen(SCREENS.LOGIN);
    }
  }, [transitionProgress, visible]);

  function renderScreen(screen) {
    switch (screen) {
      case SCREENS.FORGOT_PASSWORD:
        return <ForgotPasswordScreen onBackToLogin={returnToLogin} />;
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
    <LoginPanel visible={visible} screenKey={currentScreen} onBack={handleBack}>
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
