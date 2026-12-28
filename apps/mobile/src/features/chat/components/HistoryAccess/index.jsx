import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

// Quem vê qual parte do histórico (SPEC-026, história 2, T046): o aviso do
// CHAT 26.07 no topo do histórico e a faixa no lugar do campo de escrever dos
// CHAT 26.08 a 26.10 e 22.19. Os textos vêm de `history-presentation.js`.

/**
 * Aviso no topo do histórico de quem entrou depois do começo da conversa
 * (CHAT 26.07): "Você vê as mensagens a partir de quando entrou. As
 * anteriores não aparecem."
 *
 * @param {{ text: string | null }} props
 */
export function JoinedAfterStartNotice({ text }) {
  if (!text) return null;

  return (
    <View accessibilityLabel={text} accessible style={styles.joined}>
      <Icon color={colors.palette.primary[600]} name="info" size={20} />
      <Text style={styles.joinedText}>{text}</Text>
    </View>
  );
}

/**
 * Faixa no lugar do campo de escrever de quem só lê a conversa: saiu (CHAT
 * 26.08), foi removido (26.09), foi transferido (26.10) ou o canal da
 * propriedade inativada (22.19).
 *
 * @param {{ bar: { icon: string, text: string } | null }} props
 */
export function ReadOnlyBar({ bar }) {
  if (!bar) return null;

  return (
    <View accessibilityLiveRegion="polite" style={styles.bar} testID="read-only-bar">
      <Icon color={colors.palette.grey[500]} name={bar.icon} size={20} />
      <Text style={styles.barText}>{bar.text}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  joined: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    paddingHorizontal: 14,
    paddingVertical: 12,
    marginBottom: 10,
    borderRadius: 12,
    backgroundColor: colors.palette.primary[50],
  },
  joinedText: {
    flex: 1,
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.medium,
    color: colors.palette.primary[900],
  },
  bar: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    paddingHorizontal: 16,
    paddingVertical: 14,
    borderTopWidth: 1,
    borderTopColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  barText: {
    flex: 1,
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.medium,
    color: colors.palette.grey[600],
  },
});
