import { StyleSheet, Text, View } from "react-native";
import FieldError from "@/components/ui/FieldError";
import Icon from "@/components/ui/Icon";
import { FieldLabel, fieldStyles } from "@/components/ui/TextField";
import { colors, fontVariants } from "@/theme";

/**
 * Campo preenchido pelo escopo da permissão e sem edição (USR 15.19). Não abre
 * lista de opções, e o cadeado e a nota dizem por quê — sem depender só do
 * fundo cinza.
 *
 * @param {string} [error] recusa do servidor para este campo, que a pessoa não
 *   pode mudar, mas precisa ver.
 */
export default function LockedField({ label, value, note, error }) {
  return (
    <View style={styles.container}>
      <FieldLabel label={label} />
      <View
        accessibilityLabel={[`${label}: ${value}`, "Não pode ser mudado", note].filter(Boolean).join(". ")}
        accessibilityState={{ disabled: true }}
        accessible
        style={[fieldStyles.input, fieldStyles.locked, error && fieldStyles.inputError]}
      >
        <Text numberOfLines={1} style={[fieldStyles.lockedText, styles.value]}>
          {value}
        </Text>
        <Icon color={colors.palette.grey[900]} name="lock" size={20} />
      </View>
      <FieldError message={error} />
      {note ? <Text style={styles.note}>{note}</Text> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 6 },
  value: { color: colors.palette.grey[600] },
  note: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
});
