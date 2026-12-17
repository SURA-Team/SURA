import { StyleSheet, Text, View } from "react-native";
import { FieldLabel, fieldStyles } from "@/components/ui/TextField";
import { OPTIONS_TEXTS } from "@/features/users/structure-options-state";
import { colors, fontVariants } from "@/theme";

/**
 * Campo de propriedade, setor ou cargo enquanto as opções chegam do servidor
 * (USR 19.01 e 19.05): o rótulo, a caixa com o esqueleto e, com `showsMessage`,
 * "Carregando as opções…" abaixo. Não abre lista.
 */
export default function OptionsLoadingField({ label, showsMessage = false }) {
  return (
    <View style={styles.container}>
      <FieldLabel label={label} />
      <View
        accessibilityLabel={`${label}: ${OPTIONS_TEXTS.loading}`}
        accessibilityState={{ busy: true, disabled: true }}
        accessible
        style={[fieldStyles.input, fieldStyles.locked]}
      >
        <View style={styles.bar} />
      </View>
      {showsMessage ? (
        <Text style={styles.message}>{OPTIONS_TEXTS.loading}</Text>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 6 },
  bar: {
    width: "60%",
    height: 14,
    borderRadius: 4,
    backgroundColor: colors.wireframe.skeletonStrong,
  },
  message: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
});
