import { LinearGradient } from "expo-linear-gradient";
import { StyleSheet } from "react-native";
import { colors } from "@/theme";

/** Linha fina, lilás e azul, na borda de cima do painel das telas de entrada. */
export default function PanelEdge() {
  return (
    <LinearGradient
      {...colors.gradients.panelEdge}
      accessibilityElementsHidden
      importantForAccessibility="no-hide-descendants"
      pointerEvents="none"
      style={styles.line}
      testID="panel-edge"
    />
  );
}

const styles = StyleSheet.create({
  line: {
    position: "absolute",
    top: 0,
    right: 0,
    left: 0,
    // Por cima do "Voltar" e da rolagem, que também ficam no topo do painel.
    zIndex: 2,
    height: 3,
  },
});
