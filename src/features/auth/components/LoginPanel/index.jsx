import { useEffect, useRef, useState } from "react";
import {
  Animated,
  Easing,
  Keyboard,
  StyleSheet,
  Text,
  TouchableOpacity,
  useWindowDimensions,
} from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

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
      <TouchableOpacity
        accessibilityRole="button"
        accessibilityLabel="Voltar"
        activeOpacity={0.7}
        onPress={onBack}
        style={styles.backButton}
      >
        <Icon name="arrow-left" size={20} color={colors.brand.primary} />
        <Text style={styles.backText}>Voltar</Text>
      </TouchableOpacity>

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
    flexDirection: "row",
    alignItems: "center",
    alignSelf: "flex-start",
    gap: 8,
    minHeight: 48,
    paddingTop: 8,
    paddingHorizontal: 24,
  },
  backText: {
    ...typography.p,
    ...fontVariants.montserrat.medium,
    color: colors.brand.primary,
  },
  scrollContent: {
    flexGrow: 1,
    paddingHorizontal: 24,
  },
});
