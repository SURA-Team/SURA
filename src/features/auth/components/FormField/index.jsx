import { useRef, useState } from "react";
import {
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from "react-native";
import Icon from "@/components/ui/Icon";
import { useLoginPanelKeyboard } from "@/features/auth/components/LoginPanel/KeyboardContext";
import { colors, fontVariants, radii, spacing, typography } from "@/theme";

export default function FormField({
  label,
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
  const internalInputRef = useRef(null);
  const effectiveInputRef = inputRef ?? internalInputRef;
  const registerFocusedInput = useLoginPanelKeyboard();

  function handleFocus(event) {
    registerFocusedInput?.(effectiveInputRef.current);
    onFocus?.(event);
  }

  return (
    <View style={styles.container}>
      <Text style={styles.label}>{label}</Text>
      <View
        style={[
          styles.inputContainer,
          inputContainerStyle,
          error && styles.inputContainerError,
        ]}
      >
        <TextInput
          ref={effectiveInputRef}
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
            size={20}
            color={colors.brand.primary}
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
    gap: spacing.sm,
  },
  label: {
    ...typography.h6,
    ...fontVariants.montserrat.medium,
    color: colors.text.input,
  },
  inputContainer: {
    flexDirection: "row",
    alignItems: "center",
    height: 48,
    borderWidth: 1,
    borderColor: colors.brand.primary,
    borderRadius: radii.r14,
    paddingHorizontal: spacing.md,
  },
  inputContainerError: {
    borderColor: colors.status.dangerBorder,
    borderWidth: 2,
  },
  input: {
    ...typography.h6,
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
    marginLeft: spacing.sm,
  },
  errorText: {
    ...typography.small,
    ...fontVariants.montserrat.regular,
    marginTop: -2,
    color: colors.text.secondary,
  },
});
