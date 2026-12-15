import { StyleSheet, Text, TouchableOpacity } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Seta com "Voltar" que leva ao nível anterior.
 *
 * Só cuida da aparência: o espaçamento em volta fica com quem usa, já que cada
 * tela o encaixa numa margem diferente.
 *
 * @param {"default" | "frame"} [variant] `frame` segue o "Voltar" dos frames de
 *   Arquivos (ARQ 01.23 a 01.31): seta e texto em roxo escuro, Inter 16.
 */
export default function BackButton({
  onPress,
  label = "Voltar",
  accessibilityLabel,
  variant = "default",
  style,
}) {
  const isFrame = variant === "frame";

  return (
    <TouchableOpacity
      accessibilityRole="button"
      accessibilityLabel={accessibilityLabel ?? label}
      activeOpacity={0.7}
      onPress={onPress}
      style={[styles.button, style]}
    >
      <Icon name="arrow-left" size={20} color={isFrame ? colors.brand.deep : colors.brand.primary} />
      <Text style={[styles.label, isFrame && styles.frameLabel]}>{label}</Text>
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
  frameLabel: {
    ...fontVariants.inter.medium,
    fontSize: 16,
    lineHeight: 23,
    color: colors.brand.deep,
  },
});
