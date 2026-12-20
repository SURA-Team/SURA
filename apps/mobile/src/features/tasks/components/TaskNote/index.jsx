import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

/**
 * Aviso no corpo das telas de tarefas: o amarelo (TAR 36.15 e, com o motivo da
 * devolução, 36.24) e, com `isInfo`, o lilás, com ícone e texto azul-marinho (TAR
 * 36.11, 38.03, 38.13 e 38.16).
 */
export default function TaskNote({ message, icon = "alert-triangle", isInfo = false, ...props }) {
  const color = isInfo ? colors.brand.deep : colors.tasks.returnedText;

  return (
    <View style={[styles.note, isInfo && styles.info]} {...props}>
      <Icon color={color} name={icon} size={20} />
      <Text style={[styles.text, { color }]}>{message}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  note: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 10,
    paddingHorizontal: 14,
    paddingVertical: 12,
    borderRadius: 12,
    backgroundColor: colors.tasks.returnedBackground,
  },
  info: { backgroundColor: colors.palette.primary[50] },
  text: { ...fontVariants.inter.medium, flex: 1, fontSize: 13, lineHeight: 19 },
});
