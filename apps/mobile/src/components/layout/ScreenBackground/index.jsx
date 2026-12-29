import { LinearGradient } from "expo-linear-gradient";
import { useEffect, useState } from "react";
import { Animated, StyleSheet } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import useReducedMotion from "@/hooks/useReducedMotion";
import { colors } from "@/theme";
import { panelMotion } from "./panel-motion";

/**
 * Fundo azul das telas de entrada. Os frames têm dois desenhos: o da Entrada,
 * na tela inteira (AUTH 01), e o do topo das telas com painel claro (AUTH 02).
 *
 * O do painel fica por cima do outro e aparece no mesmo tempo em que o painel
 * sobe, para a Entrada virar login sem piscar.
 *
 * @param {boolean} [hasPanel] há um painel claro sobre o fundo. Quem já começa
 *   com ele não anima.
 */
export default function ScreenBackground({ children, hasPanel = false }) {
  const reduceMotion = useReducedMotion();
  const [panelOpacity] = useState(() => new Animated.Value(hasPanel ? 1 : 0));

  useEffect(() => {
    const toValue = hasPanel ? 1 : 0;

    if (reduceMotion) {
      panelOpacity.setValue(toValue);
      return;
    }

    Animated.timing(panelOpacity, {
      toValue,
      ...panelMotion(hasPanel),
      useNativeDriver: true,
    }).start();
  }, [hasPanel, panelOpacity, reduceMotion]);

  return (
    <SafeAreaView style={styles.safeArea}>
      <LinearGradient {...colors.gradients.screen} style={styles.fill} />
      <Animated.View
        pointerEvents="none"
        style={[styles.fill, styles.panelBackground, { opacity: panelOpacity }]}
        testID="panel-background"
      >
        <LinearGradient {...colors.gradients.screenWithPanel} style={styles.panelGradient} />
      </Animated.View>

      {children}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    overflow: "hidden",
  },
  fill: {
    position: "absolute",
    top: 0,
    right: 0,
    bottom: 0,
    left: 0,
  },
  // O degradê do topo tem a altura do frame em qualquer tela. Ele termina numa cor
  // lisa bem antes disso, e o fundo a repete, sem emenda, onde a tela é mais alta.
  panelBackground: {
    backgroundColor: colors.gradients.screenWithPanel.colors.at(-1),
  },
  panelGradient: { position: "absolute", top: 0, right: 0, left: 0, height: 870 },
});
