import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { COMMAND_TEXTS, TASK_COMMAND } from "@/features/chat/command-model";
import { colors, fontVariants } from "@/theme";

/**
 * Sugestão do comando /tarefa acima do campo de mensagem (SPEC-030, T078; CHAT
 * 30.20). O toque completa o comando no campo; quem decide quando aparece é
 * `showsTaskCommandSuggestion`.
 */
export default function CommandSuggestion({ onSelect }) {
  return (
    <View style={styles.card}>
      <Pressable
        accessibilityLabel={`${TASK_COMMAND}. ${COMMAND_TEXTS.taskDescription}`}
        accessibilityRole="button"
        onPress={onSelect}
        style={({ pressed }) => [styles.row, pressed && styles.pressed]}
        testID="command-suggestion-task"
      >
        <View style={styles.icon}>
          <Icon color={colors.palette.primary[600]} name="task-square" size={18} />
        </View>
        <View style={styles.texts}>
          <Text style={styles.name}>{TASK_COMMAND}</Text>
          <Text style={styles.detail}>{COMMAND_TEXTS.taskDescription}</Text>
        </View>
      </Pressable>
    </View>
  );
}

// Como a lista de menções (`MentionList`), o mesmo cartão do CHAT 30.06.
const styles = StyleSheet.create({
  card: {
    paddingHorizontal: 12,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: colors.border.subtle,
    backgroundColor: colors.surface.default,
    shadowColor: colors.palette.primary[900],
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.12,
    shadowRadius: 12,
    elevation: 4,
  },
  row: { minHeight: 60, flexDirection: "row", alignItems: "center", gap: 10, paddingVertical: 10 },
  pressed: { opacity: 0.7 },
  icon: {
    width: 32,
    height: 32,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 8,
    backgroundColor: colors.palette.primary[50],
  },
  texts: { flex: 1 },
  name: { fontSize: 15, lineHeight: 21, ...fontVariants.inter.semiBold, color: colors.palette.primary[600] },
  detail: { fontSize: 13, lineHeight: 19, ...fontVariants.inter.regular, color: colors.palette.grey[500] },
});
