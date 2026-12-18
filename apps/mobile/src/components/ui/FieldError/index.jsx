import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

/**
 * Mensagem de erro de um campo, com o ícone de alerta dos wireframes
 * (PROP 02.5). Anunciada a tecnologias assistivas assim que aparece.
 *
 * @param {"error" | "warning" | "frame" | "task"} [tone] "warning" troca o vermelho pelo destaque
 *   de aviso, para recusas que pedem outra ação e não uma correção de digitação.
 *   "task" usa o vermelho e o texto das telas de tarefas (TAR 36.22).
 */
// "frame": o erro dos frames de cargo, em #B3261E e sem negrito (CARG 07.19 e
// 07.21; SPEC-007, D18).
export const FIELD_ERROR_TONES = Object.freeze({
  ERROR: "error",
  WARNING: "warning",
  FRAME: "frame",
  // Vermelho e texto das telas de tarefas (TAR 36.22; SPEC-036).
  TASK: "task",
});

const TONE_COLORS = {
  [FIELD_ERROR_TONES.WARNING]: colors.status.warningText,
  [FIELD_ERROR_TONES.FRAME]: colors.frames.error,
  [FIELD_ERROR_TONES.TASK]: colors.tasks.overdue,
};

export default function FieldError({ message, tone = FIELD_ERROR_TONES.ERROR }) {
  if (!message) return null;

  const color = TONE_COLORS[tone] ?? colors.wireframe.errorStrong;

  return (
    <View
      accessibilityLiveRegion="polite"
      style={[styles.container, tone === FIELD_ERROR_TONES.FRAME && styles.containerFrame]}
    >
      <Icon color={color} name="alert-circle" size={16} />
      <Text
        style={[
          styles.text,
          (tone === FIELD_ERROR_TONES.FRAME || tone === FIELD_ERROR_TONES.TASK) && styles.textFrame,
          { color },
        ]}
      >
        {message}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flexDirection: "row", alignItems: "flex-start", gap: 6 },
  containerFrame: { alignItems: "center" },
  text: {
    ...fontVariants.inter.medium,
    flex: 1,
    fontSize: 13,
    lineHeight: 16,
    color: colors.wireframe.errorStrong,
  },
  textFrame: { ...fontVariants.inter.regular, lineHeight: 19 },
});
