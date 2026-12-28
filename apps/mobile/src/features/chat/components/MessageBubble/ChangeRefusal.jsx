import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

/**
 * A recusa da edição ou da exclusão abaixo do balão (SPEC-031; CHAT 31.07,
 * 31.12 e 31.13): o alerta, o texto e, no fim da linha, o "x" de 16 no
 * vermelho do alerta, com área de toque de 44, que dispensa o aviso.
 *
 * @param {object} props
 * @param {string} props.text
 * @param {() => void} [props.onDismiss] sem ele, o "x" não aparece.
 */
export default function ChangeRefusal({ text, onDismiss }) {
  return (
    <View style={styles.row}>
      <View accessibilityLiveRegion="polite" accessible style={styles.message}>
        <Icon color={colors.palette.red[700]} name="alert-circle" size={16} />
        <Text style={styles.text}>{text}</Text>
      </View>
      {onDismiss ? (
        <Pressable
          accessibilityLabel="Dispensar aviso"
          accessibilityRole="button"
          hitSlop={14}
          onPress={onDismiss}
          style={styles.dismiss}
        >
          <Icon color={colors.palette.red[700]} name="x" size={16} />
        </Pressable>
      ) : null}
    </View>
  );
}

// Valores do CHAT 31.07 ("Erro").
const styles = StyleSheet.create({
  row: { alignSelf: "stretch", flexDirection: "row", alignItems: "center", gap: 6 },
  message: { flex: 1, flexDirection: "row", alignItems: "center", gap: 6 },
  text: {
    flexShrink: 1,
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.medium,
    color: colors.palette.red[700],
  },
  // 16 de ícone + 14 de cada lado: 44 de área de toque.
  dismiss: { width: 16, height: 16, alignItems: "center", justifyContent: "center" },
});
