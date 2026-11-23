import { StyleSheet, View } from "react-native";
import { colors } from "@/theme";

/** Fração preenchida, entre 0 e 1. */
export function getProgressRatio(value, max) {
  if (!Number.isFinite(value) || !Number.isFinite(max) || max <= 0) return 0;

  return Math.min(Math.max(value / max, 0), 1);
}

/**
 * Barra preenchida na proporção `value / max`. Qualquer valor acima de zero
 * mostra ao menos um toco, para não parecer vazio.
 */
export default function ProgressBar({
  value,
  max,
  color = colors.brand.primary,
  style,
}) {
  const ratio = getProgressRatio(value, max);

  return (
    <View
      accessibilityRole="progressbar"
      accessibilityValue={{ min: 0, max, now: value }}
      style={[styles.track, style]}
    >
      {ratio > 0 ? (
        <View
          style={[
            styles.fill,
            { width: `${ratio * 100}%`, backgroundColor: color },
          ]}
        />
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
  },
});
