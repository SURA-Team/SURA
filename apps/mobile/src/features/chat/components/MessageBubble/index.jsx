import { Pressable, StyleSheet, Text, View } from "react-native";
import Avatar from "@/components/ui/Avatar";
import Icon from "@/components/ui/Icon";
import { formatMessageTime } from "@/features/chat/conversation-presentation";
import { MESSAGE_STATUS } from "@/features/chat/message-model";
import { viewerMarksOf } from "@/features/chat/saved-messages-model";
import { colors, fontVariants } from "@/theme";

// Largura máxima do balão no frame de 390 pontos (CHAT 24.01).
const BUBBLE_MAX_WIDTH = 274;
const AVATAR_SIZE = 32;

/**
 * `Chat / Balão de mensagem` (SPEC-024; CHAT 24.01, 24.04, 24.06, 24.07 e 24.09): o
 * texto como foi escrito, com quebras de linha e emoji, e a hora. A enviada
 * pelo colaborador fica à direita; a recebida, à esquerda, e, no grupo e no
 * canal (`showAuthor`), com a foto e o nome do autor.
 *
 * - `sending`: "Enviando…" no lugar da hora, até a resposta do servidor.
 * - `waiting`: "Esperando a internet" no lugar da hora, até a conexão voltar e
 *   a mensagem ser enviada sozinha (DEC-111).
 * - `failed`: "Não enviada" abaixo do balão e, quando der para tentar de novo
 *   (`canRetry`), "Tentar novamente", que chama `onRetry` (CHAT 24.07).
 *
 * O leitor de tela sempre diz o autor, também na conversa 1 pra 1, e a data e
 * a hora (FR-002).
 *
 * @param {object} props
 * @param {{ body: string, createdAt: string, author?: { name: string, photoUrl?: string } }} props.message
 * @param {boolean} props.isOwn
 * @param {boolean} [props.showAuthor]
 * @param {"sent" | "sending" | "waiting" | "failed"} [props.status]
 * @param {boolean} [props.canRetry]
 * @param {() => void} [props.onRetry]
 * @param {string} [props.day] divisão de data, só para o leitor de tela.
 * @param {() => void} [props.onLongPress] abre as ações da mensagem (SPEC-034, CHAT 34.01).
 * @param {boolean} [props.isPinned] fixada: o alfinete antes da hora (SPEC-034, CHAT 34.05).
 *
 * Favorita e categorizada (`viewerMarks`, só de quem vê) seguem o alfinete: a
 * estrela cheia e o marcador antes da hora; as três marcas preenchidas, com 14
 * pontos (CHAT 34.23).
 */
export default function MessageBubble({
  message,
  isOwn,
  showAuthor = false,
  status = MESSAGE_STATUS.SENT,
  canRetry = false,
  onRetry,
  day,
  onLongPress,
  isPinned = false,
}) {
  const authorName = isOwn ? "Você" : message.author?.name?.trim() || "Colega";
  const time = formatMessageTime(message.createdAt);
  const isSending = status === MESSAGE_STATUS.SENDING;
  const isWaiting = status === MESSAGE_STATUS.WAITING;
  const isFailed = status === MESSAGE_STATUS.FAILED;
  const withAvatar = showAuthor && !isOwn;
  const marks = viewerMarksOf(message);
  const markColor = isOwn ? colors.palette.primary[100] : colors.palette.grey[500];
  const Bubble = onLongPress ? Pressable : View;
  const pendingLabel = isSending ? "Enviando…" : isWaiting ? "Esperando a internet" : null;
  let situation = [day, time].filter(Boolean).join(", ");
  if (isSending) situation = "enviando";
  else if (isWaiting) situation = "esperando a internet";
  else if (isFailed) situation = "não enviada";

  return (
    <View style={[styles.row, isOwn ? styles.rowOwn : styles.rowReceived]}>
      {withAvatar ? (
        <Avatar name={message.author?.name} size={AVATAR_SIZE} uri={message.author?.photoUrl} />
      ) : null}
      <View style={[styles.column, isOwn ? styles.columnOwn : styles.columnReceived]}>
        <Bubble
          accessibilityHint={onLongPress ? "Toque longo abre as ações da mensagem" : undefined}
          accessibilityLabel={`${authorName}: ${message.body}. ${situation}`}
          accessible
          onLongPress={onLongPress}
          style={[styles.bubble, isOwn ? styles.bubbleOwn : styles.bubbleReceived]}
        >
          {withAvatar ? (
            <Text numberOfLines={1} style={styles.author}>
              {message.author?.name?.trim() || "Colega"}
            </Text>
          ) : null}
          <Text style={[styles.body, isOwn ? styles.bodyOwn : styles.bodyReceived]}>{message.body}</Text>
          <View style={styles.meta}>
            {pendingLabel ? (
              <>
                <Text style={[styles.time, styles.timeOwn]}>{pendingLabel}</Text>
                <Icon color={colors.palette.primary[100]} name="clock-outline" size={12} />
              </>
            ) : (
              <>
                {isPinned ? <Icon accessibilityLabel="Fixada" color={markColor} name="pin-fill" size={14} /> : null}
                {marks.favorite ? (
                  <Icon accessibilityLabel="Favorita" color={markColor} name="star-fill" size={14} />
                ) : null}
                {marks.categories.length > 0 ? (
                  <Icon accessibilityLabel="Categorizada" color={markColor} name="bookmark-fill" size={14} />
                ) : null}
                <Text style={[styles.time, isOwn ? styles.timeOwn : styles.timeReceived]}>{time}</Text>
              </>
            )}
          </View>
        </Bubble>
        {isFailed ? (
          <View accessibilityLiveRegion="polite" style={styles.failure}>
            <Icon color={colors.palette.red[700]} name="alert-circle" size={14} />
            <Text style={styles.failureText}>Não enviada</Text>
            {canRetry ? (
              <>
                <Text style={styles.failureText}>·</Text>
                <Pressable
                  accessibilityHint="Envia a mensagem de novo"
                  accessibilityLabel="Tentar novamente"
                  accessibilityRole="button"
                  hitSlop={8}
                  onPress={onRetry}
                >
                  <Text style={styles.retry}>Tentar novamente</Text>
                </Pressable>
              </>
            ) : null}
          </View>
        ) : null}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: "row", alignItems: "flex-end", gap: 8 },
  rowOwn: { justifyContent: "flex-end" },
  rowReceived: { justifyContent: "flex-start" },
  column: { maxWidth: BUBBLE_MAX_WIDTH, flexShrink: 1, gap: 4 },
  columnOwn: { alignItems: "flex-end" },
  columnReceived: { alignItems: "flex-start" },
  bubble: {
    paddingHorizontal: 12,
    paddingTop: 8,
    paddingBottom: 6,
    borderRadius: 16,
    gap: 2,
  },
  bubbleOwn: {
    borderBottomRightRadius: 4,
    backgroundColor: colors.palette.primary[600],
  },
  bubbleReceived: {
    borderBottomLeftRadius: 4,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  author: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.semiBold,
    color: colors.palette.primary[600],
  },
  body: {
    fontSize: 16,
    lineHeight: 23,
    ...fontVariants.inter.regular,
  },
  bodyOwn: { color: colors.text.onBrand },
  bodyReceived: { color: colors.palette.grey[900] },
  meta: {
    flexDirection: "row",
    alignItems: "center",
    alignSelf: "flex-end",
    gap: 4,
  },
  time: {
    fontSize: 11,
    lineHeight: 16,
    ...fontVariants.inter.regular,
  },
  timeOwn: { color: colors.palette.primary[100] },
  timeReceived: { color: colors.palette.grey[500] },
  failure: { flexDirection: "row", alignItems: "center", gap: 4 },
  failureText: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.medium,
    color: colors.palette.red[700],
  },
  retry: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.bold,
    color: colors.palette.primary[600],
  },
});
