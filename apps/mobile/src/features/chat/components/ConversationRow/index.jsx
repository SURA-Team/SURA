import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { rowDivider, TypeBadge } from "@/features/chat/components/ChatParts";
import ConversationIcon from "@/features/chat/components/ConversationIcon";
import {
  conversationAccessibilityLabel,
  describeConversation,
  formatLastActivity,
  listSubtitleOf,
  previewOf,
} from "@/features/chat/conversation-presentation";
import { isFormerParticipant } from "@/features/chat/history-access";
import { readOnlyPreviewOf } from "@/features/chat/history-presentation";
import { colors, fontVariants, typography } from "@/theme";

/**
 * `Chat / Linha de conversa` (CHAT 22.01): ícone ou avatar, nome com a
 * etiqueta do tipo ("Canal", "Grupo"), a hora da última atividade e, abaixo, a
 * prévia da última mensagem ("Você: …", "<autor>: …" ou só o texto na
 * conversa 1 pra 1; SPEC-024, CHAT 24.11) ou, sem mensagem, o que a conversa
 * é. A conversa com mensagem não lida (`hasUnread`) leva o nome, a hora e a
 * prévia em destaque e o ponto de não lida; a contagem é da SPEC-028. A
 * conversa só leitura leva o cadeado. `isLast` tira a divisória da última
 * linha do cartão.
 *
 * SPEC-026 (CHAT 26.14, `Estado=Só leitura`; DEC-086 q1): a conversa de que a
 * pessoa não participa mais (`viewer.leftAt`) leva o nome e a prévia em
 * cinza, o cadeado antes da prévia, sem ponto de não lida, e a prévia diz o
 * motivo (`readOnlyPreviewOf`). A posição na lista vem do servidor.
 *
 * @param {string} [viewerId] quem vê a lista, para o "Você:" da prévia.
 */
export default function ConversationRow({ conversation, onPress, isLast = false, viewerId }) {
  const presentation = describeConversation(conversation);
  const former = isFormerParticipant(conversation);
  const subtitle =
    (former ? readOnlyPreviewOf(conversation) : null) ??
    previewOf(conversation, viewerId) ??
    listSubtitleOf(conversation);
  const unread = !former && Boolean(conversation.hasUnread);
  const accessibilityLabel = [
    conversationAccessibilityLabel(conversation),
    former && !conversation.readOnly ? "só leitura" : null,
    unread ? "mensagem não lida" : null,
  ]
    .filter(Boolean)
    .join(", ");

  return (
    <Pressable
      accessibilityHint="Abre a conversa"
      accessibilityLabel={accessibilityLabel}
      accessibilityRole="button"
      onPress={() => onPress?.(conversation)}
      style={({ pressed }) => [styles.row, !isLast && rowDivider, pressed && styles.pressed]}
    >
      <ConversationIcon presentation={presentation} />
      <View style={styles.texts}>
        <View style={styles.titleLine}>
          <Text
            numberOfLines={1}
            style={[styles.title, unread && styles.titleUnread, former && styles.muted]}
          >
            {presentation.title}
          </Text>
          <TypeBadge label={presentation.badge} />
          <Text style={[styles.time, unread && styles.timeUnread]}>
            {formatLastActivity(conversation.lastActivityAt)}
          </Text>
        </View>
        <View style={styles.subtitleLine}>
          {conversation.readOnly || former ? (
            <Icon color={colors.icon.muted} name="lock" size={14} />
          ) : null}
          <Text
            numberOfLines={1}
            style={[styles.subtitle, unread && styles.subtitleUnread, former && styles.muted]}
          >
            {subtitle}
          </Text>
          {unread ? <View accessibilityLabel="Mensagem não lida" style={styles.unreadDot} /> : null}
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
    ...fontVariants.inter.semiBold,
    flexShrink: 1,
    color: colors.text.primary,
  },
  titleUnread: { ...fontVariants.inter.bold },
  time: {
    ...typography.small,
    ...fontVariants.inter.regular,
    marginLeft: "auto",
    color: colors.palette.grey[500],
  },
  timeUnread: {
    ...fontVariants.inter.semiBold,
    color: colors.palette.primary[600],
  },
  subtitleLine: { flexDirection: "row", alignItems: "center", gap: 4 },
  subtitle: {
    ...typography.small,
    ...fontVariants.inter.regular,
    flex: 1,
    color: colors.palette.grey[500],
  },
  subtitleUnread: {
    ...fontVariants.inter.medium,
    color: colors.palette.grey[900],
  },
  // Nome e prévia da conversa só leitura (CHAT 26.14).
  muted: { color: colors.text.muted },
  // Ponto de não lida (CHAT 24.11): a contagem é da SPEC-028.
  unreadDot: {
    width: 10,
    height: 10,
    borderRadius: 5,
    backgroundColor: colors.palette.primary[600],
  },
});
