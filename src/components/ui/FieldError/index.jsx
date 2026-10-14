import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

/**
 * Mensagem de erro de um campo, com o ícone de alerta dos wireframes
 * (PROP 02.5). Anunciada a tecnologias assistivas assim que aparece.
 */
export default function FieldError({ message }) {
  if (!message) return null;

  return (
    <View accessibilityLiveRegion="polite" style={styles.container}>
      <Icon color={colors.wireframe.errorStrong} name="alert-circle" size={16} />
      <Text style={styles.text}>{message}</Text>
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
