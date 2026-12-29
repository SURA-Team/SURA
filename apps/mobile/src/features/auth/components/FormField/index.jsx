import { useRef, useState } from "react";
import {
  Platform,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from "react-native";
import Icon from "@/components/ui/Icon";
import useKeyboardAwareInput from "@/hooks/useKeyboardAwareInput";
import { colors, fontVariants, typography } from "@/theme";

/**
 * @param {boolean} [optional] mostra "Opcional" à direita do rótulo, como no
 *   complemento do USR 17.08.
 * @param {string} [iconRightColor] cor de `iconRight`; o padrão é a da marca.
 * @param {number} [iconRightSize] tamanho de `iconRight`.
 * @param {string} [placeholderTextColor] cor do exemplo; o padrão é a dos frames
 *   do primeiro acesso (USR 17.01).
 * @param {object} [labelStyle] acrescentado ao estilo do rótulo.
 * @param {number} [eyeSize] tamanho do olho da senha; o padrão é o do AUTH 03.3.
 * @param {string} [eyeColor] cor do olho da senha.
 */
export default function FormField({
  label,
  optional = false,
  iconRightColor = colors.brand.primary,
  iconRightSize = 20,
  placeholder,
  value,
  onChangeText,
  secureTextEntry = false,
  keyboardType = "default",
  autoCapitalize = "sentences",
  inputRef,
  onFocus,
  iconRight,
  error,
  inputContainerStyle,
  inputStyle,
  labelStyle,
  placeholderTextColor = colors.palette.grey[500],
  eyeSize = 24,
  eyeColor = colors.text.secondary,
  accessibilityState,
  ...textInputProps
}) {
  const [isPasswordVisible, setIsPasswordVisible] = useState(false);
  const internalRef = useRef(null);
  const effectiveRef = inputRef ?? internalRef;
  const handleFocus = useKeyboardAwareInput(effectiveRef, onFocus);

  return (
    <View style={styles.container}>
      {optional ? (
        <View style={styles.labelRow}>
          <Text style={[styles.label, styles.labelText, labelStyle]}>{label}</Text>
          <Text style={styles.optional}>Opcional</Text>
        </View>
      ) : (
        <Text style={[styles.label, labelStyle]}>{label}</Text>
      )}
      <View
        style={[
          styles.inputContainer,
          inputContainerStyle,
          error && styles.inputContainerError,
        ]}
      >
        <TextInput
          ref={effectiveRef}
          style={[styles.input, inputStyle]}
          placeholder={placeholder}
          placeholderTextColor={placeholderTextColor}
          value={value}
          onChangeText={onChangeText}
          secureTextEntry={secureTextEntry && !isPasswordVisible}
          keyboardType={keyboardType}
          autoCapitalize={autoCapitalize}
          accessibilityState={{
            ...accessibilityState,
            invalid: Boolean(error),
          }}
          onFocus={handleFocus}
          {...textInputProps}
        />

        {secureTextEntry && (
          <TouchableOpacity
            style={styles.iconButton}
            activeOpacity={0.7}
            accessibilityRole="button"
            accessibilityLabel={
              isPasswordVisible ? "Ocultar senha" : "Mostrar senha"
            }
            onPress={() => setIsPasswordVisible((currentValue) => !currentValue)}
          >
            {/* O olho mostra como a senha está; o rótulo diz o que o toque faz. */}
            <Icon
              name={isPasswordVisible ? "eye" : "eye-off"}
              size={eyeSize}
              color={eyeColor}
            />
          </TouchableOpacity>
        )}

        {!secureTextEntry && iconRight ? (
          <Icon
            name={iconRight}
            size={iconRightSize}
            color={iconRightColor}
            style={styles.trailingIcon}
          />
        ) : null}
      </View>
      {error ? (
        <Text accessibilityLiveRegion="polite" style={styles.errorText}>
          {error}
        </Text>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    gap: 8,
  },
  label: {
    ...fontVariants.inter.medium,
    fontSize: 16,
    lineHeight: 24,
    color: colors.text.input,
  },
  // Com a letra grande do sistema, "Opcional" desce em vez de partir o rótulo.
  labelRow: { flexDirection: "row", flexWrap: "wrap", alignItems: "center", columnGap: 8 },
  labelText: { flexGrow: 1 },
  optional: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  inputContainer: {
    flexDirection: "row",
    alignItems: "center",
    height: 48,
    borderWidth: 1,
    borderColor: colors.brand.primary,
    borderRadius: 12,
    paddingHorizontal: 12,
  },
  inputContainerError: {
    borderColor: colors.status.dangerBorder,
    borderWidth: 2,
  },
  input: {
    ...fontVariants.inter.regular,
    fontSize: 15,
    lineHeight: 20,
    flex: 1,
    // Sem isto, no navegador o campo estreito empurra o ícone para fora da caixa.
    minWidth: 0,
    height: "100%",
    color: colors.text.input,
    // O texto que não cabe termina com "…", como no celular.
    ...(Platform.OS === "web" ? { textOverflow: "ellipsis" } : null),
  },
  iconButton: {
    alignItems: "center",
    justifyContent: "center",
    width: 44,
    height: "100%",
    // O centro do olho fica a 24 da ponta do campo, como nos frames.
    marginRight: -11,
  },
  trailingIcon: {
    marginLeft: 8,
  },
  errorText: {
    ...typography.small,
    ...fontVariants.inter.regular,
    marginTop: -2,
    color: colors.status.dangerText,
  },
});
