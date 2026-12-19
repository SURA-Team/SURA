import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { formatMessageTime } from "@/features/chat/conversation-presentation";
import { replyCountOf } from "@/features/chat/thread-model";
import { colors, fontVariants } from "@/theme";

// Textos da thread (CHAT 30.12 a 30.14).
export const THREAD_TITLE = "Tópico";
export const THREAD_PLACEHOLDER = "Responder no tópico";
export const THREAD_EMPTY_DIVIDER = "Nenhuma resposta ainda";
export const THREAD_EMPTY_TEXT = "Responda aqui para manter o assunto organizado. Quem escreveu a mensagem é avisado.";
export const THREAD_LOADING_DIVIDER = "Carregando respostas…";

// Larguras e lados dos blocos de "carregando" (CHAT 30.14).
const LOADING_BLOCKS = Object.freeze([
  { width: 200, own: true },
  { width: 180, own: false },
  { width: 230, own: false },
]);

/** "3 respostas" (CHAT 30.12); "1 resposta" no singular. */
export function replyCountTextOf(count) {
  return count === 1 ? "1 resposta" : `${count} respostas`;
}

/** Texto do selo abaixo da mensagem que abre a thread (CHAT 30.15), ou `null`. */
export function threadBadgeTextOf(message) {
  const count = replyCountOf(message);
  if (count === 0) return null;
  const time = formatMessageTime(message.thread?.lastReplyAt);

  return time ? `${replyCountTextOf(count)} · última às ${time}` : replyCountTextOf(count);
}

/**
 * Selo "{n} respostas · última às HH:MM" abaixo da mensagem que abre a thread,
 * na coluna da mensagem (SPEC-030, T054; CHAT 30.15). Tocar abre a thread.
 *
 * @param {object} props
 * @param {object} props.message com `thread` do servidor.
 * @param {() => void} [props.onPress]
 */
export function ThreadBadge({ message, onPress }) {
  const text = threadBadgeTextOf(message);
  if (!text) return null;

  return (
    <Pressable
      accessibilityHint={onPress ? "Abre o tópico" : undefined}
      accessibilityLabel={text}
      accessibilityRole={onPress ? "button" : undefined}
      disabled={!onPress}
      hitSlop={{ top: 8, bottom: 8 }}
      onPress={onPress}
      style={({ pressed }) => [styles.badge, pressed && styles.pressed]}
      testID="thread-badge"
    >
      <Icon color={colors.palette.primary[600]} name="thread" size={16} />
      <Text style={styles.badgeText}>{text}</Text>
    </Pressable>
  );
}

/** Divisão entre a mensagem de origem e as respostas (CHAT 30.12 a 30.14). */
export function ThreadDivider({ text }) {
  return (
    <View accessibilityRole="header" style={styles.divider}>
      <Text style={styles.dividerText}>{text}</Text>
      <View style={styles.dividerLine} />
    </View>
  );
}

/** Thread sem respostas: a divisão e o convite (CHAT 30.13). */
export function ThreadEmpty() {
  return (
    <View style={styles.section}>
      <ThreadDivider text={THREAD_EMPTY_DIVIDER} />
      <Text style={styles.emptyText}>{THREAD_EMPTY_TEXT}</Text>
    </View>
  );
}

/** Respostas carregando: a divisão e os blocos cinza (CHAT 30.14). */
export function ThreadLoading() {
  return (
    <View accessibilityLabel={THREAD_LOADING_DIVIDER} accessible style={styles.section}>
      <ThreadDivider text={THREAD_LOADING_DIVIDER} />
      {LOADING_BLOCKS.map((block) => (
        <View key={block.width} style={[styles.loadingRow, block.own ? styles.loadingOwn : null]}>
          <View style={[styles.loadingBlock, { width: block.width }]} />
        </View>
      ))}
    </View>
  );
}

// Valores do CHAT 30.12 a 30.15.
const styles = StyleSheet.create({
  badge: {
    alignSelf: "flex-start",
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 999,
    backgroundColor: colors.palette.primary[50],
  },
  pressed: { opacity: 0.72 },
  badgeText: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.semiBold,
    color: colors.palette.primary[600],
  },
  section: { gap: 10 },
  divider: { flexDirection: "row", alignItems: "center", gap: 10, paddingVertical: 4 },
  dividerText: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.semiBold,
    color: colors.palette.primary[600],
  },
  dividerLine: { flex: 1, height: 1, backgroundColor: colors.palette.primary[100] },
  emptyText: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
    textAlign: "center",
  },
  loadingRow: { flexDirection: "row", justifyContent: "flex-start" },
  loadingOwn: { justifyContent: "flex-end" },
  loadingBlock: { height: 52, borderRadius: 16, backgroundColor: colors.palette.grey[200] },
});
