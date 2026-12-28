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
 * @param {"default" | "frame"} [variant] `frame` segue o "Cabeçalho da página" dos
 *   frames: título em Inter, 22/32, e subtítulo cinza 500 (CHAT 22.01 e 23.02).
 */
export default function ScreenHeader({ title, subtitle, style, action, variant = "default" }) {
  const isFrame = variant === "frame";
  const titleText = (
    <Text style={[styles.title, isFrame && styles.titleFrame, action ? styles.titleInRow : null]}>
      {title}
    </Text>
  );

  return (
    <View style={[styles.container, isFrame && styles.containerFrame, style]}>
      {action ? (
        <View style={styles.titleRow}>
          {titleText}
          {action}
        </View>
      ) : (
        titleText
      )}
      {subtitle ? (
        <Text style={[styles.subtitle, isFrame && styles.subtitleFrame]}>{subtitle}</Text>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    gap: 2,
  },
  containerFrame: { gap: 4 },
  title: {
    ...typography.heading,
    ...fontVariants.montserrat.bold,
    color: colors.text.primary,
  },
  titleFrame: { ...fontVariants.inter.bold, lineHeight: 32, color: colors.palette.grey[900] },
  titleRow: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 12 },
  titleInRow: { flex: 1 },
  subtitle: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.muted,
  },
  subtitleFrame: { color: colors.palette.grey[500] },
});
