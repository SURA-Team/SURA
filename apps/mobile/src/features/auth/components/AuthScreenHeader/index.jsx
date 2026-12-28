import { StyleSheet, Text, View } from "react-native";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Linha de cima, título e texto de apoio das telas de entrada e do primeiro
 * acesso. O título tem 26, como na maioria dos frames; `large` é o de 28 do
 * login (AUTH 02), e `support` põe 8 acima e abaixo do título, como na ajuda e
 * no suporte (AUTH 04.1 e 04.2).
 *
 * @param {React.ReactNode} [notice] aviso entre a linha de cima e o título
 *   (AUTH 06.3).
 */
export default function AuthScreenHeader({
  eyebrow,
  title,
  description,
  notice,
  large = false,
  support = false,
}) {
  return (
    <View style={styles.container}>
      <Text style={[styles.eyebrow, support && styles.eyebrowSupport]}>{eyebrow}</Text>
      {notice}
      <Text style={[styles.title, large && styles.titleLarge, support && styles.titleSupport]}>{title}</Text>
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
  eyebrowSupport: { marginBottom: 8 },
  titleSupport: { lineHeight: 34, marginBottom: 8 },
  titleLarge: { ...typography.h2, marginBottom: 8 },
  description: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.secondary,
    marginBottom: 20,
  },
});
