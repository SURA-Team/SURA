import { useRef, useState } from "react";
import { Pressable, StyleSheet, Text, TextInput, View } from "react-native";
import {
  RESET_CODE_LENGTH,
  sanitizeResetCode,
} from "@/features/auth/password-reset-model";
import useKeyboardAwareInput from "@/hooks/useKeyboardAwareInput";
import { colors, fontVariants, typography } from "@/theme";

const SLOTS = Array.from({ length: RESET_CODE_LENGTH }, (_, index) => index);

/**
 * Código de verificação em seis caixas (frame AUTH 03.2). Um único campo
 * invisível recebe a digitação, a colagem e o preenchimento automático do
 * código; as caixas só mostram os dígitos e a posição atual.
 */
export default function ResetCodeInput({ label, value, onChangeText, error, onSubmitEditing }) {
  const inputRef = useRef(null);
  const [isFocused, setIsFocused] = useState(false);
  const handleFocus = useKeyboardAwareInput(inputRef, () => setIsFocused(true));
  const activeIndex = Math.min(value.length, RESET_CODE_LENGTH - 1);

  return (
    <View style={styles.container}>
      <Text style={styles.label}>{label}</Text>
      <Pressable
        accessible={false}
        onPress={() => inputRef.current?.focus()}
        style={styles.boxes}
      >
        {SLOTS.map((index) => {
          const isActive = isFocused && index === activeIndex;
          return (
            <View
              key={index}
              testID="reset-code-box"
              style={[
                styles.box,
                index < value.length && styles.boxFilled,
                isActive && styles.boxActive,
                error && styles.boxError,
              ]}
            >
              {isActive && !value[index] ? (
                <View style={styles.cursor} testID="reset-code-cursor" />
              ) : (
                <Text style={styles.digit}>{value[index] ?? ""}</Text>
              )}
            </View>
          );
        })}
        <TextInput
          ref={inputRef}
          accessibilityLabel={label}
          accessibilityState={{ invalid: Boolean(error) }}
          autoComplete="one-time-code"
          caretHidden
          keyboardType="number-pad"
          maxLength={RESET_CODE_LENGTH}
          onBlur={() => setIsFocused(false)}
          onChangeText={(text) => onChangeText(sanitizeResetCode(text))}
          onFocus={handleFocus}
          onSubmitEditing={onSubmitEditing}
          style={styles.hiddenInput}
          textContentType="oneTimeCode"
          value={value}
        />
      </Pressable>
      {error ? (
        <Text accessibilityLiveRegion="polite" style={styles.errorText}>
          {error}
        </Text>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 8 },
  label: {
    ...fontVariants.inter.medium,
    fontSize: 16,
    lineHeight: 24,
    color: colors.text.input,
  },
  boxes: {
    flexDirection: "row",
    gap: 10,
  },
  // Sem fundo próprio: aparece o da tela (AUTH 03.2).
  box: {
    flex: 1,
    height: 56,
    alignItems: "center",
    justifyContent: "center",
    borderWidth: 1,
    borderColor: colors.border.violet,
    borderRadius: 12,
  },
  boxFilled: {
    borderColor: colors.brand.primary,
    borderWidth: 1.5,
  },
  boxActive: {
    borderColor: colors.brand.primary,
    borderWidth: 2,
  },
  boxError: {
    borderColor: colors.status.dangerBorder,
    borderWidth: 2,
  },
  digit: {
    ...fontVariants.inter.semiBold,
    fontSize: 20,
    lineHeight: 24,
    color: colors.text.input,
  },
  cursor: { width: 2, height: 24, backgroundColor: colors.brand.primary },
  // Cobre as caixas para receber o toque e o foco, sem aparecer.
  hiddenInput: {
    position: "absolute",
    top: 0,
    right: 0,
    bottom: 0,
    left: 0,
    opacity: 0,
    color: "transparent",
  },
  errorText: {
    ...typography.small,
    ...fontVariants.inter.regular,
    marginTop: -2,
    color: colors.status.dangerText,
  },
});
