import { Pressable, StyleSheet, Text, View } from "react-native";
import Avatar from "@/components/ui/Avatar";
import {
  SEARCH_TEXTS,
  isRequestResult,
  resultAuthorOf,
  resultDateLabelOf,
  resultOriginOf,
} from "@/features/chat/search-model";
import { colors, fontVariants } from "@/theme";

/**
 * Linha de um resultado da busca (SPEC-033, T022 e T031; CHAT 33.03): avatar
 * do autor ("Você" na própria mensagem), "autor · conversa", a marca
 * "Solicitação" na solicitação ainda não aceita, a data e o trecho que o
 * servidor monta (`excerpt`).
 *
 * O trecho aparece como veio: o contrato não diz onde está a palavra buscada,
 * e o destaque do CHAT 33.03 espera a pendência 4 do plano.
 *
 * Tocar na linha chama `onOpen(item)`; a tela abre a conversa em volta da
 * mensagem (CHAT 33.07), e a solicitação abre sem ser aceita.
 *
 * @param {object} props
 * @param {object} props.item `MessageSearchResult`.
 * @param {string} [props.viewerId] quem busca, para o "Você".
 * @param {boolean} [props.first] sem o divisor de cima.
 * @param {(item) => void} [props.onOpen]
 */
export default function SearchResultRow({ item, viewerId, first = false, onOpen }) {
  const author = resultAuthorOf(item, viewerId);
  const origin = resultOriginOf(item, viewerId);
  const date = resultDateLabelOf(item.message?.createdAt);
  const isRequest = isRequestResult(item);

  return (
    <Pressable
      accessibilityLabel={[origin, isRequest ? SEARCH_TEXTS.requestBadge : null, date, item.excerpt]
        .filter(Boolean)
        .join(", ")}
      accessibilityRole="button"
      onPress={() => onOpen?.(item)}
      style={({ pressed }) => [styles.row, !first && styles.divided, pressed && styles.pressed]}
    >
      <Avatar colored name={author} size={40} uri={item.message?.author?.photoUrl} />
      <View style={styles.column}>
        <View style={styles.line}>
          <Text numberOfLines={1} style={styles.origin}>
            {origin}
          </Text>
          {isRequest ? (
            <View style={styles.badge}>
              <Text style={styles.badgeText}>{SEARCH_TEXTS.requestBadge}</Text>
            </View>
          ) : null}
          {date ? <Text style={styles.date}>{date}</Text> : null}
        </View>
        <Text style={styles.excerpt}>{item.excerpt}</Text>
      </View>
    </Pressable>
  );
}

// Valores do CHAT 33.03.
const styles = StyleSheet.create({
  row: { flexDirection: "row", alignItems: "flex-start", gap: 12, paddingVertical: 12 },
  divided: { borderTopWidth: 1, borderTopColor: colors.palette.grey[200] },
  column: { flex: 1, minWidth: 0, gap: 4 },
  line: { flexDirection: "row", alignItems: "center", gap: 6 },
  origin: {
    flex: 1,
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[900],
  },
  badge: {
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: 999,
    backgroundColor: colors.palette.yellow[50],
  },
  badgeText: {
    fontSize: 11,
    lineHeight: 16,
    ...fontVariants.inter.semiBold,
    color: colors.palette.yellow[800],
  },
  date: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  excerpt: {
    fontSize: 14,
    lineHeight: 20,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[600],
  },
  pressed: { opacity: 0.72 },
});
