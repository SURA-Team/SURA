import { StyleSheet, Text, View } from "react-native";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Título e subtítulo de uma tela da área autenticada, logo abaixo do
 * `AppHeader`.
 *
 * O texto vem sempre de quem usa: um cabeçalho de tela com texto embutido só
 * serviria para uma tela.
 */
export default function ScreenHeader({ title, subtitle, style }) {
  return (
    <View style={[styles.container, style]}>
      <Text style={styles.title}>{title}</Text>
      {subtitle ? <Text style={styles.subtitle}>{subtitle}</Text> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    gap: 2,
  },
  title: {
    ...typography.heading,
    ...fontVariants.montserrat.bold,
    color: colors.text.primary,
  },
  subtitle: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.muted,
  },
});
