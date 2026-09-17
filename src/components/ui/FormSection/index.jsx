import { StyleSheet, Text, View } from "react-native";
import { colors, fontVariants, shadows, typography } from "@/theme";

/**
 * Bloco de formulário: um cartão com título, descrição opcional e os campos.
 *
 * O espaçamento entre os filhos vem do próprio cartão, então os campos entram
 * como irmãos diretos, sem precisar de um agrupador.
 */
export default function FormSection({ title, description, children, style }) {
  return (
    <View style={[styles.card, style]}>
      <View style={styles.header}>
        <Text style={styles.title}>{title}</Text>
        {description ? (
          <Text style={styles.description}>{description}</Text>
        ) : null}
      </View>

      {children}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    padding: 16,
    gap: 16,
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 12,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  header: { gap: 4 },
  title: {
    ...typography.h6,
    ...fontVariants.inter.bold,
    color: colors.text.input,
  },
  description: {
    ...typography.small,
    ...fontVariants.inter.regular,
    fontSize: 13,
    color: colors.text.subtle,
  },
});
