import { useRef, useState } from "react";
import { Platform, Pressable, StyleSheet, TextInput, View } from "react-native";
import Icon from "@/components/ui/Icon";
import useKeyboardAwareInput from "@/hooks/useKeyboardAwareInput";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Campo de busca: ícone e entrada de texto dentro da mesma moldura.
 *
 * Traz só o campo. O que costuma acompanhá-lo — botão de filtros, atalhos,
 * contagem de resultados — pertence à tela, que compõe do lado de fora.
 *
 * @param {(value: string) => void} [onSubmit] chamado com o valor atual quando o
 *   teclado confirma a busca.
 * @param {() => void} [onClear] com ele, o campo preenchido mostra o "x" que
 *   apaga a busca (CHAT 22.04 e 22.05).
 * @param {boolean} [highlightOnFocus] com foco, a moldura fica roxa e mais
 *   grossa, sem o contorno do navegador na web (CARG 07.09 e 07.13).
 */
export default function SearchField({
  value = "",
  onChangeText,
  onSubmit,
  placeholder = "Buscar",
  accessibilityLabel,
  inputRef,
  onFocus,
  onClear,
  highlightOnFocus = false,
  style,
  onBlur,
  ...textInputProps
}) {
  const internalRef = useRef(null);
  const effectiveRef = inputRef ?? internalRef;
  const [isFocused, setIsFocused] = useState(false);
  const handleFocus = useKeyboardAwareInput(effectiveRef, (event) => {
    if (highlightOnFocus) setIsFocused(true);
    onFocus?.(event);
  });

  return (
    <View
      style={[styles.container, highlightOnFocus && isFocused && styles.containerFocused, style]}
    >
      <Icon color={colors.icon.subtle} name="search" size={20} />
      <TextInput
        accessibilityLabel={accessibilityLabel ?? placeholder}
        autoCapitalize="none"
        autoCorrect={false}
        onChangeText={onChangeText}
        onBlur={(event) => {
          if (highlightOnFocus) setIsFocused(false);
          onBlur?.(event);
        }}
        onFocus={handleFocus}
        onSubmitEditing={() => onSubmit?.(value)}
        ref={effectiveRef}
        placeholder={placeholder}
        placeholderTextColor={colors.palette.grey[800]}
        returnKeyType="search"
        style={[styles.input, highlightOnFocus && styles.inputWithoutOutline]}
        value={value}
        {...textInputProps}
      />
      {onClear && value ? (
        <Pressable
          accessibilityLabel="Limpar busca"
          accessibilityRole="button"
          hitSlop={8}
          onPress={onClear}
        >
          <Icon color={colors.icon.subtle} name="close-circle-fill" size={18} />
        </Pressable>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    minWidth: 0,
    flex: 1,
    height: 48,
    paddingHorizontal: 14,
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 8,
    backgroundColor: colors.surface.default,
  },
  // A borda cresce 1 para dentro: o padding compensa, e o texto não pula.
  containerFocused: {
    paddingHorizontal: 13,
    borderWidth: 2,
    borderColor: colors.brand.primary,
  },
  inputWithoutOutline: Platform.OS === "web" ? { outlineStyle: "none" } : {},
  input: {
    ...typography.p,
    ...fontVariants.inter.regular,
    minWidth: 0,
    flex: 1,
    height: "100%",
    paddingVertical: 0,
    color: colors.palette.grey[800],
  },
});
