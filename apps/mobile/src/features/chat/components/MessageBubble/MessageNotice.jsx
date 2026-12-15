import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { MESSAGE_NOTICE } from "@/features/chat/message-change-model";
import { colors, fontVariants } from "@/theme";

// Textos e ícones do CHAT 31.10 (DEC-004 q2) e da DEC-100 q2.
export const NOTICE_TEXTS = Object.freeze({
  [MESSAGE_NOTICE.DELETED_BY_AUTHOR]: "Mensagem apagada",
  [MESSAGE_NOTICE.REMOVED_BY_MODERATION]: "Removida pela moderação",
  [MESSAGE_NOTICE.UNSUPPORTED]: "Mensagem não suportada nesta versão",
});

const NOTICE_ICONS = Object.freeze({
  [MESSAGE_NOTICE.DELETED_BY_AUTHOR]: "trash",
  [MESSAGE_NOTICE.REMOVED_BY_MODERATION]: "shield-check",
  // CHAT 31.16 (Suricato 65f14020, 031-10).
  [MESSAGE_NOTICE.UNSUPPORTED]: "info",
});

/**
 * O balão da mensagem apagada (SPEC-031, T061; CHAT 31.10): no lugar do
 * conteúdo, o ícone e "Mensagem apagada", com o autor (no grupo e no canal, na
 * mensagem de outra pessoa) e a hora, sem o texto e sem ações (DEC-004 q2).
 * A removida pela moderação usa o mesmo balão, com o escudo e "Removida pela
 * moderação" (T072, DEC-004 q4); quem removeu não aparece.
 *
 * A mensagem de `kind` que esta versão não conhece usa o mesmo balão, com
 * "Mensagem não suportada nesta versão" e o ícone de informação (T075,
 * DEC-100 q2; CHAT 31.16).
 *
 * O nome do autor tem a cor fixa da pessoa (`authorColor`), como nos demais
 * balões do grupo e do canal (CHAT 31.10).
 *
 * @param {object} props
 * @param {string} props.notice um dos `MESSAGE_NOTICE`.
 * @param {boolean} props.isOwn
 * @param {string} [props.authorName] nome no balão; sem ele, o balão não mostra o autor.
 * @param {string} [props.authorColor] cor do nome (`authorColorOf`).
 * @param {string} props.spokenAuthor quem o leitor de tela diz, também na própria mensagem.
 * @param {string} [props.time]
 * @param {string} [props.situation] data e hora para o leitor de tela.
 */
export default function MessageNotice({ notice, isOwn, authorName, authorColor, spokenAuthor, time, situation }) {
  const text = NOTICE_TEXTS[notice];
  const icon = NOTICE_ICONS[notice];

  return (
    <View
      accessibilityLabel={`${spokenAuthor}: ${text}. ${situation ?? ""}`.trim()}
      accessible
      style={[styles.bubble, isOwn ? styles.bubbleOwn : styles.bubbleReceived]}
    >
      {authorName ? (
        <Text numberOfLines={1} style={[styles.author, authorColor ? { color: authorColor } : null]}>
          {authorName}
        </Text>
      ) : null}
      <View style={styles.line}>
        {icon ? <Icon color={colors.palette.grey[600]} name={icon} size={16} /> : null}
        <Text style={styles.text}>{text}</Text>
      </View>
      <View style={styles.meta}>
        <Text style={styles.time}>{time}</Text>
      </View>
    </View>
  );
}

// Valores do CHAT 31.10 ("Balão — mensagem apagada").
const styles = StyleSheet.create({
  bubble: {
    paddingHorizontal: 12,
    paddingTop: 8,
    paddingBottom: 6,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.palette.grey[100],
    gap: 4,
  },
  bubbleOwn: { borderBottomRightRadius: 4 },
  bubbleReceived: { borderBottomLeftRadius: 4 },
  author: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.semiBold,
    color: colors.palette.primary[600],
  },
  line: { flexDirection: "row", alignItems: "center", gap: 6 },
  text: {
    flexShrink: 1,
    fontSize: 14,
    lineHeight: 20,
    ...fontVariants.inter.medium,
    color: colors.palette.grey[600],
  },
  meta: { flexDirection: "row", justifyContent: "flex-end" },
  time: {
    fontSize: 11,
    lineHeight: 16,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[600],
  },
});
