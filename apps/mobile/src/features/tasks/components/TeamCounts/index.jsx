import { StyleSheet, Text, View } from "react-native";
import { openLabelOf, overdueLabelOf } from "@/features/tasks/team/team-panel-model";
import { colors, fontVariants } from "@/theme";

/**
 * Abertas e atrasadas de uma pessoa da equipe, em duas pílulas (TAR 38.01 e 38.11). A
 * de atrasadas fica vermelha quando há alguma.
 */
export default function TeamCounts({ member, style }) {
  const isOverdue = member.overdueCount > 0;

  return (
    <View style={[styles.row, style]}>
      <View style={styles.pill}>
        <Text style={styles.text}>{openLabelOf(member)}</Text>
      </View>
      <View style={[styles.pill, isOverdue && styles.pillOverdue]}>
        <Text style={[styles.text, isOverdue && styles.textOverdue]}>{overdueLabelOf(member)}</Text>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: "row", flexWrap: "wrap", gap: 6 },
  pill: {
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: 999,
    backgroundColor: colors.palette.grey[100],
  },
  pillOverdue: { backgroundColor: colors.tasks.overdueBackground },
  text: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  textOverdue: { color: colors.tasks.overdue },
});
