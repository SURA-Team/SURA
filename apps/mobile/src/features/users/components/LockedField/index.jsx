import { StyleSheet, Text, View } from "react-native";
import FieldError, { FIELD_ERROR_TONES } from "@/components/ui/FieldError";
import Icon from "@/components/ui/Icon";
import { FieldLabel, fieldStyles, frameFieldStyles } from "@/components/ui/TextField";
import { colors } from "@/theme";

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
      <FieldLabel label={label} style={frameFieldStyles.label} />
      <View
        accessibilityLabel={[`${label}: ${value}`, "Não pode ser mudado", note].filter(Boolean).join(". ")}
        accessibilityState={{ disabled: true }}
        accessible
        style={[
          fieldStyles.input,
          frameFieldStyles.input,
          fieldStyles.locked,
          error && [frameFieldStyles.inputError, frameFieldStyles.inputErrorSingleLine],
        ]}
      >
        <Text numberOfLines={1} style={[fieldStyles.lockedText, styles.value]}>
          {value}
        </Text>
        <Icon color={colors.palette.grey[900]} name="lock" size={20} />
      </View>
      <FieldError message={error} tone={FIELD_ERROR_TONES.FRAME} />
      {note ? <Text style={frameFieldStyles.hintText}>{note}</Text> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 6 },
  value: { fontSize: 16, lineHeight: 23, color: colors.palette.grey[600] },
});
