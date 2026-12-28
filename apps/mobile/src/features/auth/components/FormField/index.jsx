import { useRef, useState } from "react";
import {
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
          <Text style={[styles.label, styles.labelText]}>{label}</Text>
          <Text style={styles.optional}>Opcional</Text>
        </View>
      ) : (
        <Text style={styles.label}>{label}</Text>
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
          placeholderTextColor={colors.text.input}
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
            <Icon
              name={isPasswordVisible ? "eye-off" : "eye"}
              size={21}
              color={colors.icon.muted}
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
    ...typography.p,
    ...fontVariants.montserrat.medium,
    color: colors.text.input,
  },
  labelRow: { flexDirection: "row", alignItems: "center", gap: 8 },
  labelText: { flex: 1 },
  optional: {
    ...typography.small,
    ...fontVariants.montserrat.regular,
    color: colors.text.secondary,
  },
  inputContainer: {
    flexDirection: "row",
    alignItems: "center",
    height: 48,
    borderWidth: 1,
    borderColor: colors.brand.primary,
    borderRadius: 14,
    paddingHorizontal: 12,
  },
  inputContainerError: {
    borderColor: colors.status.dangerBorder,
    borderWidth: 2,
  },
  input: {
    ...typography.p,
    ...fontVariants.montserrat.regular,
    flex: 1,
    height: "100%",
    color: colors.text.input,
  },
  iconButton: {
    alignItems: "center",
    justifyContent: "center",
    height: "100%",
    marginRight: -2,
  },
  trailingIcon: {
    marginLeft: 8,
  },
  errorText: {
    ...typography.small,
    ...fontVariants.montserrat.regular,
    marginTop: -2,
    color: colors.status.dangerText,
  },
});
