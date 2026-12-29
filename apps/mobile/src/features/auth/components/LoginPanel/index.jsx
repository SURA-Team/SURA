import { useEffect, useRef, useState } from "react";
import {
  Animated,
  Keyboard,
  StyleSheet,
  useWindowDimensions,
} from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import { panelMotion } from "@/components/layout/ScreenBackground/panel-motion";
import BackButton from "@/components/ui/BackButton";
import PanelEdge from "@/features/landing/components/PanelEdge";
import { BRAND_HEIGHT, entryPanelStyle, entryPanelTop } from "@/features/landing/entry-panel";

/**
 * Painel claro do login, da recuperação de senha e da ajuda. Sobe por cima da
 * Entrada e para logo abaixo da marca.
 *
 * @param {number} [brandHeight] altura medida da marca, que cresce com a letra
 *   do sistema.
 */
export default function LoginPanel({
  visible,
  screenKey,
  brandHeight = BRAND_HEIGHT,
  onBack,
  children,
}) {
  const { height } = useWindowDimensions();
  const { top: safeAreaTop } = useSafeAreaInsets();
  const [panelTranslateY] = useState(() => new Animated.Value(height));
  const scrollViewRef = useRef(null);

  useEffect(() => {
    Animated.timing(panelTranslateY, {
      toValue: visible ? 0 : height,
      ...panelMotion(visible),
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
      style={[
        styles.panel,
        {
          top: entryPanelTop({ safeAreaTop, brandHeight }),
          transform: [{ translateY: panelTranslateY }],
        },
      ]}
      testID="login-panel"
    >
      <PanelEdge />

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
    ...entryPanelStyle,
    position: "absolute",
    right: 0,
    bottom: 0,
    left: 0,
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
