import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

const TONE_COLORS = {
  task: colors.tasks.overdue,
  warning: colors.status.warningText,
};

/**
 * Mensagem de erro de um campo, com o ícone de alerta dos wireframes
 * (PROP 02.5). Anunciada a tecnologias assistivas assim que aparece.
 *
 * @param {"error" | "warning" | "task"} [tone] "warning" troca o vermelho pelo destaque
 *   de aviso, para recusas que pedem outra ação e não uma correção de digitação.
 *   "task" usa o vermelho e o texto das telas de tarefas (TAR 36.22).
 */
export default function FieldError({ message, tone = "error" }) {
  if (!message) return null;

  const color = TONE_COLORS[tone] ?? colors.wireframe.errorStrong;

  return (
    <View accessibilityLiveRegion="polite" style={styles.container}>
      <Icon color={color} name="alert-circle" size={16} />
      <Text style={[styles.text, tone === "task" && styles.taskText, { color }]}>{message}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flexDirection: "row", alignItems: "flex-start", gap: 6 },
  text: {
    ...fontVariants.inter.medium,
    flex: 1,
    fontSize: 13,
    lineHeight: 16,
    color: colors.wireframe.errorStrong,
  },
  taskText: { ...fontVariants.inter.regular, lineHeight: 19 },
});
