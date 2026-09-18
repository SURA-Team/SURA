import { StyleSheet, Text, View } from "react-native";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Selo com a situação de um registro — "Ativo", "Inativa", "Em implantação".
 *
 * Não conhece nenhum vocabulário de status: rótulo e cores vêm de quem usa, que
 * é quem sabe o que cada situação significa no seu domínio.
 *
 * @param {string} label texto do selo.
 * @param {string} [background] cor de fundo. Padrão: neutro.
 * @param {string} [color] cor do texto. Padrão: neutro.
 * @param {string} [accessibilityLabel] padrão: `Situação: <label>`.
 */
export default function StatusBadge({
  label,
  background = colors.status.neutralBackground,
  color = colors.status.neutralText,
  accessibilityLabel,
  style,
}) {
  return (
    <View
      accessibilityLabel={accessibilityLabel ?? `Situação: ${label}`}
      style={[styles.badge, { backgroundColor: background }, style]}
    >
      <Text style={[styles.text, { color }]}>{label}</Text>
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
