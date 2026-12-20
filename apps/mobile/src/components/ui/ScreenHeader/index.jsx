import { StyleSheet, Text, View } from "react-native";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Título e subtítulo de uma tela da área autenticada, logo abaixo do
 * `AppHeader`.
 *
 * O texto vem sempre de quem usa: um cabeçalho de tela com texto embutido só
 * serviria para uma tela.
 *
 * @param {import("react").ReactNode} [action] opcional: um botão à direita do
 *   título, na mesma linha, como "Mensagens salvas" no CHAT 22.01 (SPEC-034).
 *   Sem ele, o cabeçalho fica como antes.
 */
export default function ScreenHeader({ title, subtitle, style, action }) {
  const titleText = <Text style={[styles.title, action ? styles.titleInRow : null]}>{title}</Text>;

  return (
    <View style={[styles.container, style]}>
      {action ? (
        <View style={styles.titleRow}>
          {titleText}
          {action}
        </View>
      ) : (
        titleText
      )}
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
  titleRow: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 12 },
  titleInRow: { flex: 1 },
  subtitle: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.muted,
  },
});
