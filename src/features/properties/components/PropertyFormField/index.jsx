import { StyleSheet, Text, TextInput, View } from "react-native";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Campo de texto do cadastro de propriedades.
 *
 * Não reaproveita `features/auth/components/FormField` porque aquele depende do
 * contexto de teclado do `LoginPanel` e usa a moldura arredondada do login.
 */
export default function PropertyFormField({
  label,
  value,
  onChangeText,
  placeholder,
  error,
  hint,
  multiline = false,
  ...textInputProps
}) {
  return (
    <View style={styles.container}>
      <Text style={styles.label}>{label}</Text>

      <TextInput
        accessibilityLabel={label}
        accessibilityState={{ invalid: Boolean(error) }}
        multiline={multiline}
        onChangeText={onChangeText}
        placeholder={placeholder}
        placeholderTextColor={colors.text.subtle}
        style={[
          styles.input,
          multiline && styles.inputMultiline,
          error && styles.inputError,
        ]}
        value={value}
        {...textInputProps}
      />

      {error ? (
        <Text accessibilityLiveRegion="polite" style={styles.errorText}>
          {error}
        </Text>
      ) : hint ? (
        <Text style={styles.hintText}>{hint}</Text>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 6 },
  label: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.text.input,
  },
  input: {
    ...typography.p,
    ...fontVariants.inter.regular,
    height: 46,
    paddingHorizontal: 14,
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 8,
    backgroundColor: colors.surface.default,
    color: colors.text.input,
  },
  inputMultiline: {
    height: 86,
    paddingTop: 11,
    paddingBottom: 11,
    textAlignVertical: "top",
  },
  inputError: {
    borderColor: colors.status.dangerBorder,
  },
  errorText: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.status.dangerText,
  },
  hintText: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.subtle,
  },
});
