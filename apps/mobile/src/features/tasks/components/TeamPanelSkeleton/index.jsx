import { StyleSheet, View } from "react-native";
import { colors } from "@/theme";

/** Os quatro indicadores na primeira carga do painel (TAR 38.02). */
export function TeamIndicatorsSkeleton() {
  return (
    <View importantForAccessibility="no-hide-descendants" style={styles.grid}>
      {[0, 1].map((row) => (
        <View key={row} style={styles.row}>
          <View style={styles.indicator} />
          <View style={styles.indicator} />
        </View>
      ))}
    </View>
  );
}

/** As pessoas na primeira carga do painel (TAR 38.02), sem a legenda. */
export function TeamMembersSkeleton({ rows = 4 }) {
  return (
    <View importantForAccessibility="no-hide-descendants" style={styles.card}>
      {Array.from({ length: rows }, (_, index) => (
        <View key={`skeleton-${index}`} style={[styles.person, index > 0 && styles.divider]}>
          <View style={styles.avatar} />
          <View style={styles.texts}>
            <View style={styles.name} />
            <View style={styles.detail} />
          </View>
        </View>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  grid: { gap: 16 },
  row: { flexDirection: "row", gap: 16 },
  indicator: {
    flex: 1,
    height: 100,
    borderRadius: 16,
    backgroundColor: colors.tasks.skeletonSoft,
  },
  card: {
    paddingHorizontal: 16,
    paddingVertical: 4,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  person: { paddingVertical: 14, flexDirection: "row", alignItems: "center", gap: 12 },
  divider: { borderTopWidth: 1, borderTopColor: colors.palette.grey[200] },
  avatar: { width: 48, height: 48, borderRadius: 24, backgroundColor: colors.palette.grey[200] },
  texts: { flex: 1, gap: 8 },
  name: {
    width: 160,
    maxWidth: "100%",
    height: 12,
    borderRadius: 6,
    backgroundColor: colors.palette.grey[200],
  },
  detail: {
    width: 110,
    maxWidth: "100%",
    height: 10,
    borderRadius: 5,
    backgroundColor: colors.tasks.skeletonSoft,
  },
});
