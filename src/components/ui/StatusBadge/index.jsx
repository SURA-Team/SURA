import { StyleSheet, Text, View } from "react-native";
import { colors, fontVariants, typography } from "@/theme";

/** Selo de situação ("Ativo", "Inativa"...). Rótulo e cores vêm de quem usa. */
export default function StatusBadge({
  label,
  background = colors.status.neutralBackground,
  color = colors.status.neutralText,
  accessibilityLabel,
  style,
  textStyle,
}) {
  return (
    <View
      accessibilityLabel={accessibilityLabel ?? `Situação: ${label}`}
      style={[styles.badge, { backgroundColor: background }, style]}
    >
      <Text style={[styles.text, { color }, textStyle]}>{label}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  badge: {
    minHeight: 24,
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 12,
    justifyContent: "center",
  },
  text: { ...typography.small, ...fontVariants.inter.semiBold },
});
