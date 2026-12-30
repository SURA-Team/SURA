import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { rowDivider, TypeBadge } from "@/features/chat/components/ChatParts";
import ConversationIcon from "@/features/chat/components/ConversationIcon";
import { AvatarPresenceDot, PRESENCE_LABEL } from "@/features/chat/components/PresenceIndicator";
import {
  conversationAccessibilityLabel,
  describeConversation,
  formatCount,
  formatLastActivity,
  listSubtitleOf,
  previewOf,
} from "@/features/chat/conversation-presentation";
import { isFormerParticipant } from "@/features/chat/history-access";
import { readOnlyPreviewOf, unreadLabelOf } from "@/features/chat/history-presentation";
import { PRESENCE_STATUS } from "@/services/chat/chat-types";
import { colors, fontVariants } from "@/theme";

/**
 * `Chat / Linha de conversa` (CHAT 22.01): ícone ou avatar, nome e, à direita,
 * a etiqueta do tipo ("Canal", "Grupo") e a hora da última atividade; o nome
 * comprido é cortado antes da etiqueta. Abaixo, a prévia da última mensagem
 * ("Você: …", "<autor>: …" ou só o texto na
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
 * SPEC-028 (T014; CHAT 28.01): o ponto dá lugar ao número de não lidas
 * (`unreadCount`). Na conversa silenciada (`mute`), o número fica cinza, a hora
 * não leva o destaque e o sino cortado aparece no fim da prévia, também sem
 * não lidas.
 *
 * @param {string} [viewerId] quem vê a lista, para o "Você:" da prévia.
 * @param {"online" | "away" | null} [presence] na conversa 1 pra 1, a presença do
 *   colega. Só quem está online leva o ponto verde no avatar (CHAT 22.01).
 */
export default function ConversationRow({ conversation, onPress, isLast = false, viewerId, presence = null }) {
  const presentation = describeConversation(conversation);
  const former = isFormerParticipant(conversation);
  const subtitle =
    (former ? readOnlyPreviewOf(conversation) : null) ??
    previewOf(conversation, viewerId) ??
    listSubtitleOf(conversation);
  const unreadCount = former ? 0 : (conversation.unreadCount ?? 0);
  const unread = !former && (Boolean(conversation.hasUnread) || unreadCount > 0);
  const muted = !former && Boolean(conversation.mute);
  const isOnline = presence === PRESENCE_STATUS.ONLINE;
  const accessibilityLabel = [
    conversationAccessibilityLabel(conversation),
    isOnline ? PRESENCE_LABEL[presence].toLowerCase() : null,
    former && !conversation.readOnly ? "só leitura" : null,
    unread ? (unreadCount > 0 ? unreadLabelOf(unreadCount) : "mensagem não lida") : null,
    muted ? "silenciada" : null,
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
      <View>
        <ConversationIcon presentation={presentation} />
        <AvatarPresenceDot presence={isOnline ? presence : null} size={48} />
      </View>
      <View style={styles.texts}>
        <View style={styles.titleLine}>
          <Text
            numberOfLines={1}
            style={[styles.title, unread && styles.titleUnread, former && styles.muted]}
          >
            {presentation.title}
          </Text>
          <TypeBadge label={presentation.badge} />
          <Text style={[styles.time, unread && !muted && styles.timeUnread]}>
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
          {unread && unreadCount > 0 ? (
            <View accessibilityLabel="Mensagem não lida" style={[styles.count, muted && styles.countMuted]}>
              <Text style={[styles.countText, muted && styles.countTextMuted]}>{formatCount(unreadCount)}</Text>
            </View>
          ) : null}
          {unread && unreadCount === 0 ? (
            <View accessibilityLabel="Mensagem não lida" style={styles.unreadDot} />
          ) : null}
          {muted ? <Icon accessibilityLabel="Silenciada" color={colors.icon.muted} name="bell-off" size={16} /> : null}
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
  texts: { flex: 1, minWidth: 0, gap: 3 },
  titleLine: { flexDirection: "row", alignItems: "center", gap: 6 },
  // Ocupa a sobra: a etiqueta e a hora ficam à direita.
  title: {
    fontSize: 16,
    lineHeight: 23,
    ...fontVariants.inter.semiBold,
    flex: 1,
    minWidth: 0,
    color: colors.palette.grey[900],
  },
  titleUnread: { ...fontVariants.inter.bold },
  time: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  timeUnread: {
    ...fontVariants.inter.semiBold,
    color: colors.palette.primary[600],
  },
  subtitleLine: { flexDirection: "row", alignItems: "center", gap: 8 },
  subtitle: {
    fontSize: 13,
    lineHeight: 19,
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
  // Número de não lidas (CHAT 28.01); cinza na silenciada.
  count: {
    minWidth: 20,
    alignItems: "center",
    paddingHorizontal: 7,
    paddingVertical: 2,
    borderRadius: 10,
    backgroundColor: colors.palette.primary[600],
  },
  countMuted: { backgroundColor: colors.palette.grey[200] },
  countText: {
    fontSize: 11,
    lineHeight: 16,
    ...fontVariants.inter.bold,
    color: colors.text.onBrand,
  },
  countTextMuted: { color: colors.palette.grey[600] },
  // Ponto de não lida (CHAT 24.11), quando o servidor ainda não manda o número.
  unreadDot: {
    width: 10,
    height: 10,
    borderRadius: 5,
    backgroundColor: colors.palette.primary[600],
  },
});
