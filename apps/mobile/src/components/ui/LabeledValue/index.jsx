import { Pressable, StyleSheet, Text, View } from "react-native";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Par rótulo e valor de uma ficha de consulta, como as "Informações cadastrais"
 * do PROP 03: rótulo em caixa alta e o valor abaixo.
 *
 * @param {string} [emptyLabel] texto quando o valor está vazio.
 * @param {() => void} [onPress] torna o valor um link, como o telefone e o
 *   e-mail do detalhe da propriedade; só vale com valor preenchido.
 * @param {string} [accessibilityLabel] descrição do link para leitor de tela.
 * @param {import("react").ReactNode} [children] conteúdo no lugar do texto do
 *   valor, como a lista de responsáveis da propriedade (SPEC-013).
 */
export default function LabeledValue({
  label,
  value,
  emptyLabel = "Não informado",
  onPress,
  accessibilityLabel,
  style,
  children,
}) {
  const isLink = Boolean(value && onPress);

  return (
    <View style={[styles.container, style]}>
      <Text style={styles.label}>{label}</Text>
      {children ??
        (isLink ? (
          <Pressable
            accessibilityLabel={accessibilityLabel}
            accessibilityRole="link"
            hitSlop={8}
            onPress={onPress}
          >
            <Text style={[styles.value, styles.link]}>{value}</Text>
          </Pressable>
        ) : (
          <Text selectable style={styles.value}>
            {value || emptyLabel}
          </Text>
        ))}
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
  link: { color: colors.brand.primary, textDecorationLine: "underline" },
});
