import { StyleSheet, Text, TouchableOpacity } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Seta com "Voltar" que leva ao nível anterior.
 *
 * Só cuida da aparência: o espaçamento em volta fica com quem usa, já que cada
 * tela o encaixa numa margem diferente.
 */
export default function BackButton({
  onPress,
  label = "Voltar",
  accessibilityLabel,
  style,
}) {
  return (
    <TouchableOpacity
      accessibilityRole="button"
      accessibilityLabel={accessibilityLabel ?? label}
      activeOpacity={0.7}
      onPress={onPress}
      style={[styles.button, style]}
    >
      <Icon name="arrow-left" size={20} color={colors.brand.primary} />
      <Text style={styles.label}>{label}</Text>
    </TouchableOpacity>
  );
}

const styles = StyleSheet.create({
  button: {
    flexDirection: "row",
    alignItems: "center",
    alignSelf: "flex-start",
    gap: 8,
    minHeight: 48,
  },
  label: {
    ...typography.p,
    ...fontVariants.montserrat.medium,
    color: colors.brand.primary,
  },
});
