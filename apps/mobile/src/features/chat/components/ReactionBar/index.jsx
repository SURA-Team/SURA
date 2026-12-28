import { Pressable, StyleSheet, Text, View } from "react-native";
import { reactionAccessibilityLabel } from "@/features/chat/reaction-model";
import { colors, fontVariants } from "@/theme";

/**
 * Reações da mensagem, logo abaixo do balão (SPEC-030, T026; CHAT 30.05): um
 * selo por emoji, com a contagem, na ordem do servidor. O selo da reação de
 * quem está vendo fica destacado.
 *
 * Tocar num selo reage com aquele emoji ou, se é a reação de quem está vendo,
 * retira (cenários 1.2 e 1.5); o toque longo abre quem reagiu (cenário 1.3,
 * CHAT 30.04). Sem `onToggle` (sem conexão, conversa só leitura), o toque só
 * abre a lista.
 *
 * @param {object} props
 * @param {{ emoji: string, count: number, reactedByMe: boolean }[]} [props.reactions]
 * @param {boolean} props.isOwn alinha os selos ao lado do balão.
 * @param {(emoji: string) => void} [props.onToggle]
 * @param {(emoji: string) => void} [props.onOpenList]
 */
export default function ReactionBar({ reactions, isOwn, onToggle, onOpenList }) {
  if (!reactions?.length) return null;

  return (
    <View style={[styles.bar, isOwn ? styles.barOwn : styles.barReceived]} testID="reaction-bar">
      {reactions.map((reaction) => (
        <Pressable
          accessibilityHint={
            onToggle
              ? reaction.reactedByMe
                ? "Retira a sua reação. Toque longo mostra quem reagiu"
                : "Reage com este emoji. Toque longo mostra quem reagiu"
              : "Mostra quem reagiu"
          }
          accessibilityLabel={reactionAccessibilityLabel(reaction)}
          accessibilityRole="button"
          accessibilityState={{ selected: reaction.reactedByMe }}
          hitSlop={4}
          key={reaction.emoji}
          onLongPress={onOpenList ? () => onOpenList(reaction.emoji) : undefined}
          onPress={() => (onToggle ? onToggle(reaction.emoji) : onOpenList?.(reaction.emoji))}
          style={({ pressed }) => [styles.chip, reaction.reactedByMe && styles.chipMine, pressed && styles.pressed]}
        >
          <Text style={styles.emoji}>{reaction.emoji}</Text>
          <Text style={[styles.count, reaction.reactedByMe && styles.countMine]}>{reaction.count}</Text>
        </Pressable>
      ))}
    </View>
  );
}

// Valores do CHAT 30.05.
const styles = StyleSheet.create({
  bar: { flexDirection: "row", flexWrap: "wrap", gap: 6, marginTop: -2 },
  barOwn: { justifyContent: "flex-end" },
  barReceived: { justifyContent: "flex-start" },
  chip: {
    minHeight: 28,
    flexDirection: "row",
    alignItems: "center",
    gap: 4,
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: 999,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  chipMine: {
    borderColor: colors.palette.primary[600],
    backgroundColor: colors.palette.primary[50],
  },
  emoji: { fontSize: 14, lineHeight: 20 },
  count: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[700],
  },
  countMine: { color: colors.palette.primary[600] },
  pressed: { opacity: 0.72 },
});
