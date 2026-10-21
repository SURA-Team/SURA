import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

/**
 * Mensagem de erro de um campo, com o ícone de alerta dos wireframes
 * (PROP 02.5). Anunciada a tecnologias assistivas assim que aparece.
 *
 * @param {"error" | "warning"} [tone] "warning" troca o vermelho pelo destaque
 *   de aviso, para recusas que pedem outra ação e não uma correção de digitação.
 */
export default function FieldError({ message, tone = "error" }) {
  if (!message) return null;

  const color = tone === "warning" ? colors.status.warningText : colors.wireframe.errorStrong;

  return (
    <View accessibilityLiveRegion="polite" style={styles.container}>
      <Icon color={color} name="alert-circle" size={16} />
      <Text style={[styles.text, { color }]}>{message}</Text>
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
});
