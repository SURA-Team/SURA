import { StyleSheet, Text, View } from "react-native";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Par rótulo e valor de uma ficha de consulta, como as "Informações cadastrais"
 * do PROP 03: rótulo em caixa alta e o valor abaixo.
 *
 * @param {string} [emptyLabel] texto quando o valor está vazio.
 * @param {import("react").ReactNode} [children] conteúdo no lugar do texto do
 *   valor, como a lista de responsáveis da propriedade (SPEC-013).
 */
export default function LabeledValue({
  label,
  value,
  emptyLabel = "Não informado",
  style,
  children,
}) {
  return (
    <View style={[styles.container, style]}>
      <Text style={styles.label}>{label}</Text>
      {children ?? (
        <Text selectable style={styles.value}>
          {value || emptyLabel}
        </Text>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { paddingVertical: 10, gap: 4 },
  label: {
    ...typography.label,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[900],
  },
  value: {
    ...typography.h6,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[900],
  },
});
