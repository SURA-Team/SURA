import { Pressable, StyleSheet, Text, View } from "react-native";
import Avatar from "@/components/ui/Avatar";
import Icon from "@/components/ui/Icon";
import { describeConversation } from "@/features/chat/conversation-presentation";
import { savedDateLabelOf, viewerMarksOf } from "@/features/chat/saved-messages-model";
import { colors, fontVariants } from "@/theme";

/** "Carlos Pereira · Recepção — Turno da noite": autor e conversa (CHAT 34.08). */
export function savedOriginOf(item) {
  const author = item?.message?.author?.name?.trim() || "Colega";
  const { title } = describeConversation(item?.conversation ?? {});

  return title ? `${author} · ${title}` : author;
}

/**
 * Linha de uma mensagem salva (SPEC-034, T048; CHAT 34.08 e 34.18): avatar do
 * autor, "autor · conversa", a data, o texto, as categorias da pessoa e a
 * estrela da favorita.
 *
 * - Tocar na linha chama `onOpen(item)`.
 * - A estrela só aparece na favorita; com `onToggleFavorite`, ela desfavorita
 *   e fica indisponível com `canMark` falso (sem conexão, CHAT 34.18).
 *
 * @param {object} props
 * @param {{ message: object, conversation: object }} props.item `SavedMessage`.
 * @param {boolean} [props.first] sem o divisor de cima.
 * @param {boolean} [props.canMark]
 * @param {boolean} [props.showCategories] as categorias da pessoa abaixo do
 *   texto; a lista da categoria não as mostra (CHAT 34.16).
 * @param {(item) => void} [props.onOpen]
 * @param {(item) => void} [props.onToggleFavorite]
 */
export default function SavedMessageRow({
  item,
  first = false,
  canMark = true,
  showCategories = true,
  onOpen,
  onToggleFavorite,
}) {
  const { message } = item;
  const author = message.author?.name?.trim() || "Colega";
  const origin = savedOriginOf(item);
  const date = savedDateLabelOf(message.createdAt);
  const { favorite, categories } = viewerMarksOf(message);

  return (
    <View style={[styles.row, !first && styles.divided]}>
      <Pressable
        accessibilityLabel={[origin, date, message.body].filter(Boolean).join(", ")}
        accessibilityRole="button"
        onPress={() => onOpen?.(item)}
        style={({ pressed }) => [styles.main, pressed && styles.pressed]}
      >
        <Avatar colored name={author} size={40} uri={message.author?.photoUrl} />
        <View style={styles.column}>
          <View style={styles.line}>
            <Text numberOfLines={1} style={styles.origin}>
              {origin}
            </Text>
            {date ? <Text style={styles.date}>{date}</Text> : null}
          </View>
          <Text style={styles.body}>{message.body}</Text>
          {showCategories && categories.length > 0 ? (
            <View style={styles.chips}>
              {categories.map((category) => (
                <View key={category.id} style={styles.chip}>
                  <Text style={styles.chipText}>{category.name}</Text>
                </View>
              ))}
            </View>
          ) : null}
        </View>
      </Pressable>
      {favorite ? (
        <Pressable
          accessibilityLabel={`Desfavoritar mensagem de ${author}`}
          accessibilityRole="button"
          accessibilityState={{ disabled: !canMark || !onToggleFavorite }}
          disabled={!canMark || !onToggleFavorite}
          hitSlop={12}
          onPress={() => onToggleFavorite?.(item)}
          style={({ pressed }) => [styles.star, pressed && styles.pressed]}
        >
          <Icon color={colors.palette.yellow[600]} name="star-fill" size={20} />
        </Pressable>
      ) : null}
    </View>
  );
}

// Valores do CHAT 34.08.
const styles = StyleSheet.create({
  row: { flexDirection: "row", alignItems: "flex-start", gap: 12, paddingVertical: 12 },
  divided: { borderTopWidth: 1, borderTopColor: colors.palette.grey[200] },
  main: { flex: 1, flexDirection: "row", alignItems: "flex-start", gap: 12 },
  column: { flex: 1, gap: 4 },
  line: { flexDirection: "row", alignItems: "center", gap: 6 },
  origin: {
    flex: 1,
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[900],
  },
  date: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  body: {
    fontSize: 14,
    lineHeight: 20,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[600],
  },
  chips: { flexDirection: "row", flexWrap: "wrap", gap: 6 },
  chip: {
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: 999,
    backgroundColor: colors.palette.primary[50],
  },
  chipText: {
    fontSize: 11,
    lineHeight: 16,
    ...fontVariants.inter.semiBold,
    color: colors.palette.primary[600],
  },
  star: { width: 20, height: 20 },
  pressed: { opacity: 0.72 },
});
