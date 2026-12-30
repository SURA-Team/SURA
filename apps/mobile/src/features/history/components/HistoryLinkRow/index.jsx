import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";
import HistoryEventIcon from "../HistoryEventIcon";

/** Linha que abre o histórico, com o relógio no quadrado lilás (HIST 12.26). */
export default function HistoryLinkRow({ title, description, onPress }) {
  return (
    <Pressable
      accessibilityLabel={`${title}, ${description}`}
      accessibilityRole="button"
      onPress={onPress}
      style={({ pressed }) => [styles.row, pressed && styles.pressed]}
    >
      <HistoryEventIcon name="clock" />
      <View style={styles.texts}>
        <Text style={styles.title}>{title}</Text>
        <Text style={styles.description}>{description}</Text>
      </View>
      <Icon color={colors.palette.grey[400]} name="chevron-right" size={16} />
    </Pressable>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: "row", alignItems: "center", gap: 12, paddingVertical: 12 },
  pressed: { opacity: 0.72 },
  texts: { flex: 1, minWidth: 0, gap: 4 },
  title: {
    ...fontVariants.inter.semiBold,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  description: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
});
