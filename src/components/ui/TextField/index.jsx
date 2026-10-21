import { useRef } from "react";
import { StyleSheet, Text, TextInput, View } from "react-native";
import useKeyboardAwareInput from "@/hooks/useKeyboardAwareInput";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Campo de texto com rótulo, mensagem de erro e texto de apoio.
 *
 * Abaixo do campo aparece o erro ou a dica, nunca os dois: enquanto houver algo
 * errado, a correção é a única informação que interessa ali.
 *
 * Aceita as props nativas do `TextInput` — `keyboardType`, `maxLength`,
 * `autoCapitalize`, `onBlur` e afins chegam direto nele.
 *
 * @param {string} label rótulo acima do campo, também usado como
 *   `accessibilityLabel` do input.
 * @param {string} [error] mensagem de erro. Marca o campo como inválido.
 * @param {"error" | "warning"} [errorTone] "warning" troca o vermelho pelo
 *   destaque de aviso, para recusas que pedem outra ação e não uma correção
 *   de digitação (e-mail com convite pendente, por exemplo).
 * @param {string} [hint] texto de apoio, exibido só quando não há erro.
 */
export default function TextField({
  label,
  value,
  onChangeText,
  placeholder,
  error,
  errorTone = "error",
  hint,
  multiline = false,
  accessibilityState,
  inputRef,
  onFocus,
  style,
  ...textInputProps
}) {
  const internalRef = useRef(null);
  const effectiveRef = inputRef ?? internalRef;
  const handleFocus = useKeyboardAwareInput(effectiveRef, onFocus);

  return (
    <View style={[styles.container, style]}>
      <Text style={styles.label}>{label}</Text>

      <TextInput
        accessibilityLabel={label}
        accessibilityState={{ ...accessibilityState, invalid: Boolean(error) }}
        multiline={multiline}
        onChangeText={onChangeText}
        onFocus={handleFocus}
        placeholder={placeholder}
        placeholderTextColor={colors.text.subtle}
        ref={effectiveRef}
        style={[
          styles.input,
          multiline && styles.inputMultiline,
          error && styles.inputError,
          error && errorTone === "warning" && styles.inputWarning,
        ]}
        value={value}
        {...textInputProps}
      />

      {error ? (
        <Text
          accessibilityLiveRegion="polite"
          style={[styles.errorText, errorTone === "warning" && styles.warningText]}
        >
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
  inputWarning: {
    borderColor: colors.status.warningText,
  },
  errorText: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.status.dangerText,
  },
  warningText: {
    color: colors.status.warningText,
  },
  hintText: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.subtle,
  },
});
