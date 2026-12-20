import { StyleSheet, View } from "react-native";
import { colors } from "@/theme";

/** Cartão com linhas em esqueleto, no formato do item da tarefa. */
export function TaskSkeletonCard({ rows = 2 }) {
  return (
    <View importantForAccessibility="no-hide-descendants" style={styles.card}>
      {Array.from({ length: rows }, (_, index) => (
        <View key={`skeleton-${index}`} style={[styles.row, index > 0 && styles.divider]}>
          <View style={styles.circle} />
          <View style={styles.texts}>
            <View style={styles.title} />
            <View style={styles.detail} />
          </View>
        </View>
      ))}
    </View>
  );
}

/** Minhas tarefas na primeira carga da aba (TAR 36.05), sem a legenda. */
export default function TaskListSkeleton() {
  return (
    <>
      <View style={[styles.heading, styles.headingWide]} />
      <TaskSkeletonCard rows={3} />
      <View style={[styles.heading, styles.headingNarrow]} />
      <TaskSkeletonCard rows={2} />
    </>
  );
}

const styles = StyleSheet.create({
  heading: { height: 12, borderRadius: 6, backgroundColor: colors.palette.grey[200] },
  headingWide: { width: 90 },
  headingNarrow: { width: 70 },
  card: {
    paddingHorizontal: 16,
    paddingVertical: 4,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  row: { paddingVertical: 14, flexDirection: "row", alignItems: "center", gap: 12 },
  divider: { borderTopWidth: 1, borderTopColor: colors.palette.grey[200] },
  circle: { width: 22, height: 22, borderRadius: 11, backgroundColor: colors.palette.grey[200] },
  texts: { flex: 1, gap: 8 },
  title: {
    width: 200,
    maxWidth: "100%",
    height: 12,
    borderRadius: 6,
    backgroundColor: colors.palette.grey[200],
  },
  detail: {
    width: 130,
    maxWidth: "100%",
    height: 10,
    borderRadius: 5,
    backgroundColor: colors.tasks.skeletonSoft,
  },
});
