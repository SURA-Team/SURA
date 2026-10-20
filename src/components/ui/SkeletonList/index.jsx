import { StyleSheet, Text, View } from "react-native";
import { colors, fontVariants, shadows, typography } from "@/theme";

function SkeletonCard({ lines }) {
  return (
    <View style={styles.card}>
      <View style={styles.row}>
        <View style={styles.avatar} />
        <View style={styles.lines}>
          {Array.from({ length: lines }, (_, index) => (
            <View
              key={index}
              style={[styles.line, { width: index === 0 ? "60%" : "85%" }]}
            />
          ))}
        </View>
      </View>
    </View>
  );
}

/**
 * Cartões em esqueleto no lugar dos registros enquanto a lista carrega, com o
 * texto do estado para quem não enxerga os blocos.
 */
export default function SkeletonList({ count = 3, lines = 2, label, style }) {
  return (
    <View
      accessibilityLabel={label}
      accessibilityRole="progressbar"
      accessibilityState={{ busy: true }}
      style={[styles.container, style]}
    >
      {label ? <Text style={styles.label}>{label}</Text> : null}
      {Array.from({ length: count }, (_, index) => (
        <SkeletonCard key={index} lines={lines} />
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 12 },
  label: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.muted,
  },
  card: {
    padding: 15,
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 17,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  row: { flexDirection: "row", gap: 12 },
  avatar: {
    width: 40,
    height: 40,
    borderRadius: 8,
    backgroundColor: colors.status.neutralBackground,
  },
  lines: { flex: 1, gap: 10, paddingTop: 4 },
  line: {
    height: 12,
    borderRadius: 6,
    backgroundColor: colors.status.neutralBackground,
  },
});
