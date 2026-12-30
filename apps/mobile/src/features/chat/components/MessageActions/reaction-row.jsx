import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { QUICK_REACTIONS } from "@/features/chat/reaction-model";
import { colors } from "@/theme";

// Com o passo de 36 do frame, os emojis se encostam: o toque cresce só para cima e para
// baixo, até a altura da barra, e nenhum pega o toque do vizinho.
const OPTION_HIT_SLOP = { top: 6, bottom: 6 };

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
          hitSlop={OPTION_HIT_SLOP}
          key={emoji}
          onPress={() => onChoose(emoji)}
          style={({ pressed }) => [styles.option, emoji === mine && styles.mine, pressed && styles.pressed]}
        >
          <Text maxFontSizeMultiplier={1.3} style={styles.emoji}>
            {emoji}
          </Text>
        </Pressable>
      ))}
      {onMore && !disabled ? (
        <Pressable
          accessibilityLabel="Mais emojis"
          accessibilityRole="button"
          hitSlop={8}
          onPress={onMore}
          style={({ pressed }) => [styles.more, pressed && styles.pressed]}
        >
          <Icon color={colors.palette.grey[500]} name="plus" size={20} />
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
    paddingHorizontal: 8,
    paddingVertical: 6,
    borderRadius: 999,
    backgroundColor: colors.palette.brown[100],
  },
  option: {
    width: 36,
    height: 36,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 18,
  },
  mine: { backgroundColor: colors.palette.primary[100] },
  emoji: { fontSize: 22, lineHeight: 28 },
  more: {
    width: 28,
    height: 28,
    // A folga até o último emoji. À direita, a mesma, para o conjunto ficar no centro da
    // barra: antes do primeiro emoji também sobram 7.
    marginHorizontal: 7,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 14,
    backgroundColor: colors.surface.default,
  },
  pressed: { opacity: 0.72 },
  // Sem conexão (CHAT 30.21): a fileira esmaecida.
  disabled: { opacity: 0.5 },
});
