import { useContext } from "react";
import { Modal, Pressable, StyleSheet, Text, View } from "react-native";
import { SafeAreaInsetsContext } from "react-native-safe-area-context";
import { PICKER_EMOJIS } from "@/features/chat/reaction-model";
import { colors } from "@/theme";

const NO_INSETS = Object.freeze({ top: 0, right: 0, bottom: 0, left: 0 });
const COLUMNS = 7;

/**
 * Seletor de emojis do "+" das reações rápidas (SPEC-030, T027; CHAT 30.02):
 * a grade fixa de 28 emojis do frame, numa folha na base da tela. Tocar num
 * emoji fecha a folha e reage com ele; o da reação de quem está vendo fica
 * destacado, e tocar nele retira, como na fileira rápida.
 *
 * A aba "Figurinhas" do frame entra com a história 4 (T060 a T063).
 *
 * @param {object} props
 * @param {object | null} props.message a mensagem em que se reage; `null` fecha.
 * @param {string | null} props.mine o emoji da reação de quem está vendo.
 * @param {(emoji: string) => void} props.onChoose
 * @param {() => void} props.onClose
 */
export default function EmojiPicker({ message, mine, onChoose, onClose }) {
  const insets = useContext(SafeAreaInsetsContext) ?? NO_INSETS;
  const rows = [];
  for (let index = 0; index < PICKER_EMOJIS.length; index += COLUMNS) {
    rows.push(PICKER_EMOJIS.slice(index, index + COLUMNS));
  }

  function choose(emoji) {
    onClose?.();
    onChoose(emoji);
  }

  return (
    <Modal animationType="fade" onRequestClose={onClose} statusBarTranslucent transparent visible={Boolean(message)}>
      <View style={styles.overlay}>
        <Pressable accessibilityLabel="Fechar emojis" onPress={onClose} style={StyleSheet.absoluteFill} />
        <View
          accessibilityLabel="Emojis"
          accessibilityViewIsModal
          style={[styles.sheet, { paddingBottom: Math.max(insets.bottom, 32) }]}
          testID="emoji-picker"
        >
          <View style={styles.handle} />
          <View style={styles.grid}>
            {rows.map((row) => (
              <View key={row.join("")} style={styles.row}>
                {row.map((emoji) => (
                  <Pressable
                    accessibilityLabel={emoji === mine ? `${emoji}, sua reação. Toque para retirar` : `Reagir com ${emoji}`}
                    accessibilityRole="button"
                    accessibilityState={{ selected: emoji === mine }}
                    key={emoji}
                    onPress={() => choose(emoji)}
                    style={({ pressed }) => [styles.cell, emoji === mine && styles.mine, pressed && styles.pressed]}
                  >
                    <Text style={styles.emoji}>{emoji}</Text>
                  </Pressable>
                ))}
              </View>
            ))}
          </View>
        </View>
      </View>
    </Modal>
  );
}

// Valores do CHAT 30.02.
const styles = StyleSheet.create({
  overlay: { flex: 1, justifyContent: "flex-end", backgroundColor: "rgba(19, 25, 39, 0.5)" },
  sheet: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    gap: 16,
    paddingHorizontal: 16,
    paddingTop: 10,
    borderTopLeftRadius: 24,
    borderTopRightRadius: 24,
    backgroundColor: colors.surface.default,
  },
  handle: { width: 40, height: 4, alignSelf: "center", borderRadius: 2, backgroundColor: colors.palette.grey[300] },
  grid: { gap: 8 },
  row: { flexDirection: "row", justifyContent: "space-between" },
  cell: { width: 40, height: 40, alignItems: "center", justifyContent: "center", borderRadius: 20 },
  mine: { backgroundColor: colors.palette.primary[100] },
  emoji: { fontSize: 28, lineHeight: 36 },
  pressed: { opacity: 0.72 },
});
