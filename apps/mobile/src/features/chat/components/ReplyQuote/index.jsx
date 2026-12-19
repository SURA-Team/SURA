import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { MESSAGE_DELETION_BY } from "@/services/chat/message-change-types";
import { describeReplyQuote, REPLY_QUOTE_STATE, replyJumpSeqOf } from "@/features/chat/reply-model";
import { colors, fontVariants } from "@/theme";

// Avisos da citada excluída (CHAT 30.11; os mesmos da SPEC-031, CHAT 31.10).
export const REPLY_DELETED_TEXT = "Mensagem apagada";
export const REPLY_REMOVED_TEXT = "Removida pela moderação";

/** Texto da linha do trecho: o começo da original ou o aviso da exclusão. */
function excerptOf(quote) {
  if (quote.state === REPLY_QUOTE_STATE.DELETED) {
    return quote.deletion?.by === MESSAGE_DELETION_BY.MODERATION ? REPLY_REMOVED_TEXT : REPLY_DELETED_TEXT;
  }

  return quote.excerpt;
}

/** O que o leitor de tela diz da citação, ou `null` quando ela não aparece. */
export function replyQuoteLabelOf(replyTo) {
  const quote = describeReplyQuote(replyTo);
  if (!quote || quote.state === REPLY_QUOTE_STATE.UNAVAILABLE) return null;
  const author = quote.state === REPLY_QUOTE_STATE.AVAILABLE ? quote.authorName : null;

  return ["Em resposta a", author, excerptOf(quote)].filter(Boolean).join(": ");
}

/**
 * Citação dentro do balão (SPEC-030, T054; CHAT 30.11): a barra, o nome do
 * autor da original e o trecho numa linha. A citada excluída mostra só o aviso,
 * porque o contrato não devolve o autor dela (`MessageReplyTo` excluída).
 *
 * Tocar leva até a original (cenário 3.2) por `onJump(seq)`. A citação
 * indisponível (de antes da entrada de quem lê, ou expurgada) não aparece: o
 * frame não a desenha, e o pedido está com a UX/UI.
 *
 * @param {object} props
 * @param {object} props.replyTo `MessageReplyTo` do contrato.
 * @param {boolean} [props.isOwn] no balão enviado, os tons do balão escuro.
 * @param {(seq: number) => void} [props.onJump]
 */
export default function ReplyQuote({ replyTo, isOwn = false, onJump }) {
  const quote = describeReplyQuote(replyTo);
  if (!quote || quote.state === REPLY_QUOTE_STATE.UNAVAILABLE) return null;

  const jumpSeq = replyJumpSeqOf(replyTo);
  const canJump = Boolean(onJump) && jumpSeq !== null;
  const excerpt = excerptOf(quote);
  const author = quote.state === REPLY_QUOTE_STATE.AVAILABLE ? quote.authorName : null;
  const label = replyQuoteLabelOf(replyTo);
  const Wrapper = canJump ? Pressable : View;

  return (
    <Wrapper
      accessibilityHint={canJump ? "Vai até a mensagem original" : undefined}
      accessibilityLabel={label}
      accessibilityRole={canJump ? "button" : undefined}
      accessible
      onPress={canJump ? () => onJump(jumpSeq) : undefined}
      style={[styles.quote, isOwn ? styles.quoteOwn : styles.quoteReceived]}
      testID="reply-quote"
    >
      <View style={[styles.bar, isOwn ? styles.barOwn : styles.barReceived]} />
      <View style={styles.texts}>
        {author ? (
          <Text numberOfLines={1} style={[styles.author, isOwn ? styles.authorOwn : styles.authorReceived]}>
            {author}
          </Text>
        ) : null}
        {excerpt ? (
          <Text
            ellipsizeMode="tail"
            numberOfLines={1}
            style={[styles.excerpt, isOwn ? styles.excerptOwn : styles.excerptReceived]}
          >
            {excerpt}
          </Text>
        ) : null}
      </View>
    </Wrapper>
  );
}

/**
 * Faixa "Respondendo a" acima do campo de escrever (SPEC-030, T054; CHAT
 * 30.10): a barra, "Respondendo a {nome}", o trecho e o "x", que cancela a
 * resposta.
 *
 * @param {object} props
 * @param {object} props.replyTo a citação local (`replyQuoteFromMessage`).
 * @param {() => void} props.onCancel
 */
export function ReplyingBanner({ replyTo, onCancel }) {
  const quote = describeReplyQuote(replyTo);
  if (!quote || quote.state !== REPLY_QUOTE_STATE.AVAILABLE) return null;

  const title = quote.authorName ? `Respondendo a ${quote.authorName}` : "Respondendo";

  return (
    <View style={styles.banner}>
      <View style={[styles.bar, styles.barReceived, styles.bannerBar]} />
      <View style={styles.texts}>
        <Text numberOfLines={1} style={[styles.author, styles.authorReceived]}>
          {title}
        </Text>
        {quote.excerpt ? (
          <Text ellipsizeMode="tail" numberOfLines={1} style={[styles.excerpt, styles.excerptReceived]}>
            {quote.excerpt}
          </Text>
        ) : null}
      </View>
      <Pressable
        accessibilityLabel="Cancelar resposta"
        accessibilityRole="button"
        hitSlop={12}
        onPress={onCancel}
      >
        <Icon color={colors.palette.grey[600]} name="x" size={20} />
      </Pressable>
    </View>
  );
}

// Valores do CHAT 30.10 e 30.11 (`Chat / Balão de mensagem`, propriedade
// "Citação", e a faixa "Respondendo a").
const styles = StyleSheet.create({
  quote: {
    alignSelf: "stretch",
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 8,
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 8,
  },
  quoteReceived: { backgroundColor: colors.palette.primary[50] },
  quoteOwn: { backgroundColor: colors.palette.primary[700] },
  bar: { width: 3, alignSelf: "stretch", minHeight: 19, borderRadius: 2 },
  barReceived: { backgroundColor: colors.palette.primary[600] },
  barOwn: { backgroundColor: colors.palette.primary[100] },
  texts: { flex: 1, gap: 2 },
  author: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.semiBold,
  },
  authorReceived: { color: colors.palette.primary[600] },
  authorOwn: { color: colors.text.onBrand },
  excerpt: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
  },
  excerptReceived: { color: colors.palette.grey[600] },
  excerptOwn: { color: colors.palette.primary[100] },
  banner: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    paddingHorizontal: 10,
    paddingVertical: 8,
    borderRadius: 12,
    backgroundColor: colors.palette.primary[50],
  },
  bannerBar: { alignSelf: "auto", height: 34 },
});
