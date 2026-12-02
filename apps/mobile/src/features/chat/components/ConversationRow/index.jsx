import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { rowDivider, TypeBadge } from "@/features/chat/components/ChatParts";
import ConversationIcon from "@/features/chat/components/ConversationIcon";
import {
  conversationAccessibilityLabel,
  describeConversation,
  formatLastActivity,
  listSubtitleOf,
} from "@/features/chat/conversation-presentation";
import { colors, fontVariants, typography } from "@/theme";

/**
 * `Chat / Linha de conversa` (CHAT 22.01): ícone ou avatar, nome com a
 * etiqueta do tipo ("Canal", "Grupo"), a hora da última atividade e, abaixo, o
 * que a conversa é. A prévia da última mensagem e as não lidas são da SPEC-024.
 * A conversa só leitura leva o cadeado. `isLast` tira a divisória da última
 * linha do cartão.
 */
export default function ConversationRow({ conversation, onPress, isLast = false }) {
  const presentation = describeConversation(conversation);
  const subtitle = listSubtitleOf(conversation);

  return (
    <Pressable
      accessibilityHint="Abre a conversa"
      accessibilityLabel={conversationAccessibilityLabel(conversation)}
      accessibilityRole="button"
      onPress={() => onPress?.(conversation)}
      style={({ pressed }) => [styles.row, !isLast && rowDivider, pressed && styles.pressed]}
    >
      <ConversationIcon presentation={presentation} />
      <View style={styles.texts}>
        <View style={styles.titleLine}>
          <Text numberOfLines={1} style={styles.title}>
            {presentation.title}
          </Text>
          <TypeBadge label={presentation.badge} />
          <Text style={styles.time}>{formatLastActivity(conversation.lastActivityAt)}</Text>
        </View>
        <View style={styles.subtitleLine}>
          {conversation.readOnly ? <Icon color={colors.icon.muted} name="lock" size={14} /> : null}
          <Text numberOfLines={1} style={styles.subtitle}>
            {subtitle}
          </Text>
        </View>
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  row: {
    minHeight: 72,
    paddingVertical: 12,
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
  },
  pressed: { opacity: 0.72 },
  texts: { flex: 1, minWidth: 0, gap: 4 },
  titleLine: { flexDirection: "row", alignItems: "center", gap: 8 },
  title: {
    ...typography.p,
    ...fontVariants.inter.bold,
    flexShrink: 1,
    color: colors.text.primary,
  },
  time: {
    ...typography.small,
    ...fontVariants.inter.regular,
    marginLeft: "auto",
    color: colors.text.muted,
  },
  subtitleLine: { flexDirection: "row", alignItems: "center", gap: 4 },
  subtitle: {
    ...typography.small,
    ...fontVariants.inter.regular,
    flex: 1,
    color: colors.text.muted,
  },
});
