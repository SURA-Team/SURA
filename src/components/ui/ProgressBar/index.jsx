import { StyleSheet, View } from "react-native";
import { colors } from "@/theme";

/** Fração preenchida, entre 0 e 1. Valores inválidos contam como vazio. */
export function getProgressRatio(value, max) {
  if (!Number.isFinite(value) || !Number.isFinite(max) || max <= 0) return 0;

  return Math.min(Math.max(value / max, 0), 1);
}

/**
 * Barra horizontal preenchida na proporção `value / max`.
 *
 * Um valor maior que zero sempre aparece, nem que seja com um toco: numa
 * comparação, "quase nada" e "nada" precisam se distinguir.
 *
 * @param {number} value quanto preencher.
 * @param {number} max o que equivale à barra cheia.
 */
export default function ProgressBar({ value, max, style }) {
  const ratio = getProgressRatio(value, max);

  return (
    <View
      accessibilityRole="progressbar"
      accessibilityValue={{ min: 0, max, now: value }}
      style={[styles.track, style]}
    >
      {ratio > 0 ? (
        <View style={[styles.fill, { width: `${ratio * 100}%` }]} />
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  track: {
    height: 6,
    overflow: "hidden",
    borderRadius: 3,
    backgroundColor: colors.surface.tintStrong,
  },
  fill: {
    minWidth: 8,
    height: "100%",
    borderRadius: 3,
    backgroundColor: colors.brand.primary,
  },
});
