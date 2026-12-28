import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Selo de situação ("Ativo", "Inativa"...). Rótulo e cores vêm de quem usa.
 *
 * @param {string} [icon] nome do `Icon` antes do rótulo, na cor do texto, como
 *   o lápis e o cadeado dos selos de Vínculos (VINC 02). Sem ele, só o rótulo.
 * @param {number} [iconSize] lado do ícone; 16 no VINC 11.01.
 */
export default function StatusBadge({
  label,
  background = colors.status.neutralBackground,
  color = colors.status.neutralText,
  icon,
  iconSize = 12,
  accessibilityLabel,
  style,
  textStyle,
}) {
  return (
    <View
      accessibilityLabel={accessibilityLabel ?? `Situação: ${label}`}
      style={[styles.badge, icon && styles.withIcon, { backgroundColor: background }, style]}
    >
      {icon ? <Icon color={color} name={icon} size={iconSize} /> : null}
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
  withIcon: { flexDirection: "row", alignItems: "center", gap: 4 },
  text: { ...typography.small, ...fontVariants.inter.semiBold },
});
