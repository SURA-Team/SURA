import { useEffect, useRef, useState } from "react";
import {
  Animated,
  Easing,
  Keyboard,
  StyleSheet,
  useWindowDimensions,
} from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import BackButton from "@/components/ui/BackButton";
import { colors } from "@/theme";

export default function LoginPanel({ visible, screenKey, onBack, children }) {
  const { height } = useWindowDimensions();
  const [panelTranslateY] = useState(() => new Animated.Value(height));
  const scrollViewRef = useRef(null);

  useEffect(() => {
    Animated.timing(panelTranslateY, {
      toValue: visible ? 0 : height,
      duration: visible ? 420 : 300,
      easing: visible ? Easing.out(Easing.cubic) : Easing.in(Easing.cubic),
      useNativeDriver: true,
    }).start();
  }, [height, panelTranslateY, visible]);

  // Trocar de sub-tela recomeça do topo, sem teclado: o painel navega por
  // dentro, então nada aqui é desmontado e a posição anterior ficaria.
  useEffect(() => {
    Keyboard.dismiss();
    scrollViewRef.current?.scrollTo({ y: 0, animated: false });
  }, [screenKey]);

  return (
    <Animated.View
      pointerEvents={visible ? "auto" : "none"}
      style={[styles.panel, { transform: [{ translateY: panelTranslateY }] }]}
    >
      <BackButton iconSize={24} onPress={onBack} style={styles.backButton} variant="entry" />

      <KeyboardAwareScrollView
        ref={scrollViewRef}
        contentContainerStyle={styles.scrollContent}
        extraBottomInset={48}
        showsVerticalScrollIndicator={false}
      >
        {children}
      </KeyboardAwareScrollView>
    </Animated.View>
  );
}

const styles = StyleSheet.create({
  panel: {
    position: "absolute",
    top: "20%",
    right: 0,
    bottom: 0,
    left: 0,
    overflow: "hidden",
    borderTopLeftRadius: 28,
    borderTopRightRadius: 28,
    backgroundColor: colors.background.default,
  },
  backButton: {
    zIndex: 1,
    minHeight: 66,
    paddingTop: 22,
    paddingHorizontal: 24,
  },
  scrollContent: {
    flexGrow: 1,
    paddingHorizontal: 24,
  },
});
