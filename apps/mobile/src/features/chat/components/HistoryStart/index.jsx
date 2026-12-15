import { StyleSheet, Text, View } from "react-native";
import ConversationIcon from "@/features/chat/components/ConversationIcon";
import { colors, fontVariants } from "@/theme";

/**
 * Início da conversa (SPEC-026, CHAT 26.04, 26.15, 26.16, 26.19 e 26.20): no
 * topo do histórico, quando não há mais mensagens antes. O conteúdo vem de
 * `historyStartOf` (`history-presentation.js`); sem ele, nada aparece. O
 * avatar do colega tem 56; o ícone do grupo ou do canal, 64.
 *
 * @param {{ start: { title: string, detail: string, presentation: object } | null }} props
 */
export default function HistoryStart({ start }) {
  if (!start) return null;

  return (
    <View accessibilityLabel={[start.title, start.detail].filter(Boolean).join(". ")} accessible style={styles.start}>
      <ConversationIcon
        presentation={start.presentation}
        size={start.presentation?.avatar ? 56 : 64}
      />
      <Text style={styles.title}>{start.title}</Text>
      {start.detail ? <Text style={styles.detail}>{start.detail}</Text> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  start: {
    alignItems: "center",
    gap: 6,
    paddingHorizontal: 24,
    paddingTop: 8,
    paddingBottom: 12,
    marginBottom: 10,
  },
  title: {
    fontSize: 16,
    lineHeight: 23,
    ...fontVariants.inter.bold,
    color: colors.palette.grey[900],
    textAlign: "center",
  },
  detail: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
    textAlign: "center",
  },
});
