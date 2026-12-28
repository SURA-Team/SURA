import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

/**
 * Faixa "Editando mensagem" acima do campo de escrever (SPEC-031, T042; CHAT
 * 31.05): o texto atual da mensagem, numa linha, e o "x" que cancela a edição.
 *
 * @param {object} props
 * @param {string} props.original o texto da mensagem antes da edição.
 * @param {() => void} props.onCancel
 */
export default function EditingBanner({ original, onCancel }) {
  return (
    <View style={styles.banner}>
      <Icon color={colors.palette.primary[600]} name="pencil" size={16} />
      <View style={styles.texts}>
        <Text style={styles.title}>Editando mensagem</Text>
        <Text ellipsizeMode="tail" numberOfLines={1} style={styles.original}>
          {original}
        </Text>
      </View>
      <Pressable
        accessibilityLabel="Cancelar edição"
        accessibilityRole="button"
        hitSlop={12}
        onPress={onCancel}
        style={styles.cancel}
      >
        <Icon color={colors.palette.grey[600]} name="x" size={20} />
      </Pressable>
    </View>
  );
}

// Valores do CHAT 31.05 ("Editando mensagem").
const styles = StyleSheet.create({
  banner: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    paddingHorizontal: 10,
    paddingVertical: 8,
    borderRadius: 12,
    backgroundColor: colors.palette.primary[50],
  },
  texts: { flex: 1, gap: 2 },
  title: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.semiBold,
    color: colors.palette.primary[600],
  },
  original: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[600],
  },
  cancel: { width: 20, height: 20, alignItems: "center", justifyContent: "center" },
});
