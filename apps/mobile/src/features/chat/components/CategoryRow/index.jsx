import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

/** "4 de 20 categorias" (CHAT 34.11), com o `maxCategories` do servidor. */
export function categoriesCountLabelOf(count, maxCategories) {
  return `${count ?? 0} de ${maxCategories} categorias`;
}

/** "6 mensagens" ou "1 mensagem" (CHAT 34.11). */
export function categoryMessagesLabelOf(count) {
  const total = count ?? 0;

  return total === 1 ? "1 mensagem" : `${total} mensagens`;
}

/**
 * Frase da confirmação de excluir (CHAT 34.14, cenário 3.4). O plural é o do
 * frame; o singular e a de nenhuma mensagem vieram da UX/UI (Suricato
 * ef322258, 034-16).
 */
export function deleteCategoryDescriptionOf(messagesCount) {
  const total = messagesCount ?? 0;
  if (total === 0) return "Nenhuma mensagem está nesta categoria.";
  if (total === 1) return "A mensagem marcada só perde esta categoria. Ela continua na conversa.";

  return `As ${total} mensagens marcadas só perdem esta categoria. Elas continuam nas conversas.`;
}

/**
 * Linha de uma categoria na aba Categorias (SPEC-034, T063; CHAT 34.11): o
 * ícone, o nome, quantas mensagens e a lixeira.
 *
 * - Tocar na linha abre a lista da categoria (`onOpen`, CHAT 34.16).
 * - O lápis abre "Renomear categoria" (`onRename`, T065; CHAT 34.19, cenário
 *   3.3); a lixeira pede a confirmação (`onDelete`, CHAT 34.14). Os dois ficam
 *   indisponíveis com `canEdit` falso (sem conexão, CHAT 34.18). Cada um tem a
 *   área de toque de 44 do frame.
 *
 * @param {object} props
 * @param {{ id: string, name: string, messagesCount: number }} props.category `MessageCategory`.
 * @param {boolean} [props.first] sem o divisor de cima.
 * @param {boolean} [props.canEdit]
 * @param {(category) => void} props.onOpen
 * @param {(category) => void} [props.onRename]
 * @param {(category) => void} props.onDelete
 */
export default function CategoryRow({ category, first = false, canEdit = true, onOpen, onRename, onDelete }) {
  const count = categoryMessagesLabelOf(category.messagesCount);

  return (
    <View style={[styles.row, !first && styles.divided]}>
      <Pressable
        accessibilityLabel={`${category.name}, ${count}`}
        accessibilityRole="button"
        onPress={() => onOpen?.(category)}
        style={({ pressed }) => [styles.main, pressed && styles.pressed]}
      >
        <View style={styles.icon}>
          <Icon color={colors.palette.primary[600]} name="tag" size={20} />
        </View>
        <View style={styles.column}>
          <Text numberOfLines={1} style={styles.name}>
            {category.name}
          </Text>
          <Text style={styles.count}>{count}</Text>
        </View>
      </Pressable>
      {onRename ? (
        <Pressable
          accessibilityLabel={`Renomear a categoria ${category.name}`}
          accessibilityRole="button"
          accessibilityState={{ disabled: !canEdit }}
          disabled={!canEdit}
          hitSlop={12}
          onPress={() => onRename(category)}
          style={({ pressed }) => [styles.action, !canEdit && styles.disabled, pressed && styles.pressed]}
        >
          <Icon color={colors.palette.grey[500]} name="pencil" size={20} />
        </Pressable>
      ) : null}
      <Pressable
        accessibilityLabel={`Excluir a categoria ${category.name}`}
        accessibilityRole="button"
        accessibilityState={{ disabled: !canEdit }}
        disabled={!canEdit}
        hitSlop={12}
        onPress={() => onDelete?.(category)}
        style={({ pressed }) => [styles.action, !canEdit && styles.disabled, pressed && styles.pressed]}
      >
        <Icon color={colors.palette.red[700]} name="trash-regular" size={20} />
      </Pressable>
    </View>
  );
}

// Valores do CHAT 34.11.
const styles = StyleSheet.create({
  row: { flexDirection: "row", alignItems: "center", gap: 12, paddingVertical: 12 },
  divided: { borderTopWidth: 1, borderTopColor: colors.palette.grey[200] },
  main: { flex: 1, flexDirection: "row", alignItems: "center", gap: 12 },
  icon: {
    width: 40,
    height: 40,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 11,
    backgroundColor: colors.surface.tint,
  },
  column: { flex: 1, gap: 2 },
  name: {
    fontSize: 16,
    lineHeight: 23,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[900],
  },
  count: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  action: { width: 20, height: 20 },
  disabled: { opacity: 0.45 },
  pressed: { opacity: 0.72 },
});
