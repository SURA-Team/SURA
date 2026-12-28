import { StyleSheet, Text, View } from "react-native";
import { FieldLabel, fieldStyles, frameFieldStyles } from "@/components/ui/TextField";
import { OPTIONS_TEXTS } from "@/features/users/structure-options-state";
import { colors } from "@/theme";

/**
 * Campo de propriedade, setor ou cargo enquanto as opções chegam do servidor:
 * o rótulo, o esqueleto e, com `showsMessage`, "Carregando as opções…" abaixo.
 * Não abre lista.
 *
 * Sem `rows`, o esqueleto é a caixa cinza lisa do convite (USR 19.05), com a
 * altura e os cantos do campo, para nada pular quando as opções chegam. Com
 * `rows`, é a caixa de lista do filtro, com essa quantidade de linhas (USR 19.01).
 */
export default function OptionsLoadingField({ label, showsMessage = false, rows = 0 }) {
  return (
    <View style={styles.container}>
      <FieldLabel label={label} style={frameFieldStyles.label} />
      {rows > 0 ? (
        <View
          accessibilityLabel={`${label}: ${OPTIONS_TEXTS.loading}`}
          accessibilityState={{ busy: true, disabled: true }}
          accessible
          style={styles.list}
        >
          {Array.from({ length: rows }, (_, index) => (
            <View key={index} style={[styles.row, index > 0 && styles.rowDivider]}>
              <View style={styles.lineStrong} />
              <View style={styles.lineSoft} />
            </View>
          ))}
        </View>
      ) : (
        <View
          accessibilityLabel={`${label}: ${OPTIONS_TEXTS.loading}`}
          accessibilityState={{ busy: true, disabled: true }}
          accessible
          style={[fieldStyles.input, frameFieldStyles.input, styles.box]}
        />
      )}
      {showsMessage ? (
        <Text style={frameFieldStyles.hintText}>{OPTIONS_TEXTS.loading}</Text>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 6 },
  // Cinza dos USR 19.05 e 19.09, mais escuro que o esqueleto das listas.
  box: { borderColor: colors.palette.grey[200], backgroundColor: colors.palette.grey[200] },
  list: {
    paddingHorizontal: 14,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 12,
    backgroundColor: colors.surface.default,
  },
  row: { gap: 8, paddingVertical: 14 },
  rowDivider: { borderTopWidth: 1, borderTopColor: colors.palette.grey[200] },
  lineStrong: {
    width: "70%",
    height: 12,
    borderRadius: 4,
    backgroundColor: colors.wireframe.skeletonStrong,
  },
  lineSoft: {
    width: "40%",
    height: 10,
    borderRadius: 4,
    backgroundColor: colors.wireframe.skeletonStrong,
  },
});
