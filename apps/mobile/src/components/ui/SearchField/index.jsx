import { useRef } from "react";
import { StyleSheet, TextInput, View } from "react-native";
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
 */
export default function SearchField({
  value = "",
  onChangeText,
  onSubmit,
  placeholder = "Buscar",
  accessibilityLabel,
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
      <Icon color={colors.icon.subtle} name="search" size={20} />
      <TextInput
        accessibilityLabel={accessibilityLabel ?? placeholder}
        autoCapitalize="none"
        autoCorrect={false}
        onChangeText={onChangeText}
        onFocus={handleFocus}
        onSubmitEditing={() => onSubmit?.(value)}
        ref={effectiveRef}
        placeholder={placeholder}
        placeholderTextColor={colors.palette.grey[800]}
        returnKeyType="search"
        style={styles.input}
        value={value}
        {...textInputProps}
      />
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
