import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { QUICK_REACTIONS } from "@/features/chat/reaction-model";
import { colors } from "@/theme";

/**
 * Reações rápidas no topo das ações da mensagem (SPEC-030, T026; CHAT 30.01):
 * os seis emojis do frame e, com `onMore`, o "+" que abre o seletor de emojis
 * (CHAT 30.02). A reação de quem está vendo fica destacada; tocar nela retira.
 *
 * Sem conexão (CHAT 30.21), a fileira aparece esmaecida, sem o "+", e não
 * responde ao toque.
 *
 * @param {object} props
 * @param {string | null} props.mine o emoji da reação de quem está vendo.
 * @param {(emoji: string) => void} props.onChoose
 * @param {() => void} [props.onMore]
 * @param {boolean} [props.disabled]
 */
export default function ReactionRow({ mine, onChoose, onMore, disabled = false }) {
  return (
    <View
      accessibilityLabel={disabled ? "Reações indisponíveis sem internet" : "Reagir"}
      style={[styles.row, disabled && styles.disabled]}
      testID="quick-reactions"
    >
      {QUICK_REACTIONS.map((emoji) => (
        <Pressable
          accessibilityLabel={emoji === mine ? `${emoji}, sua reação. Toque para retirar` : `Reagir com ${emoji}`}
          accessibilityRole="button"
          accessibilityState={{ disabled, selected: emoji === mine }}
          disabled={disabled}
          hitSlop={4}
          key={emoji}
          onPress={() => onChoose(emoji)}
          style={({ pressed }) => [styles.option, emoji === mine && styles.mine, pressed && styles.pressed]}
        >
          <Text style={styles.emoji}>{emoji}</Text>
        </Pressable>
      ))}
      {onMore && !disabled ? (
        <Pressable
          accessibilityLabel="Mais emojis"
          accessibilityRole="button"
          hitSlop={4}
          onPress={onMore}
          style={({ pressed }) => [styles.more, pressed && styles.pressed]}
        >
          <Icon color={colors.palette.grey[700]} name="plus" size={18} />
        </Pressable>
      ) : null}
    </View>
  );
}

// Valores do CHAT 30.01 e 30.21.
const styles = StyleSheet.create({
  row: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 4,
    paddingHorizontal: 8,
    paddingVertical: 6,
    borderRadius: 999,
    backgroundColor: colors.palette.yellow[50],
  },
  option: {
    width: 40,
    height: 40,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 20,
  },
  mine: { backgroundColor: colors.palette.primary[100] },
  emoji: { fontSize: 22, lineHeight: 28 },
  more: {
    width: 32,
    height: 32,
    marginLeft: 4,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  pressed: { opacity: 0.72 },
  // Sem conexão (CHAT 30.21): a fileira esmaecida.
  disabled: { opacity: 0.5 },
});
