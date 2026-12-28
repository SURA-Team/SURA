import { StyleSheet, Text, View } from "react-native";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Linha de cima, título e texto de apoio das telas de entrada e do primeiro
 * acesso. O título tem 26, como na maioria dos frames; `large` é o de 28 do
 * login (AUTH 02).
 */
export default function AuthScreenHeader({ eyebrow, title, description, large = false }) {
  return (
    <View style={styles.container}>
      <Text style={styles.eyebrow}>{eyebrow}</Text>
      <Text style={[styles.title, large && styles.titleLarge]}>{title}</Text>
      {description ? (
        <Text style={styles.description}>{description}</Text>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  eyebrow: {
    ...typography.label,
    ...fontVariants.montserrat.semiBold,
    lineHeight: 18,
    color: colors.brand.eyebrow,
    marginBottom: 14,
  },
  title: {
    ...fontVariants.montserrat.semiBold,
    fontSize: 26,
    lineHeight: 32,
    color: colors.text.input,
    marginBottom: 4,
  },
  titleLarge: { ...typography.h2, marginBottom: 8 },
  description: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.secondary,
    marginBottom: 20,
  },
});
