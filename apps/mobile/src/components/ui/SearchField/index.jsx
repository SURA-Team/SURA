import { useRef } from "react";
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
 * @param {"default" | "frame"} [variant] `frame` segue o "Campo de busca" das
 *   páginas SPEC 009 e SPEC 013 do Figma (PROP 09.15 e 09.48): lupa cinza 500,
 *   texto cinza 900 e o "x" num círculo vazado cinza 400, de 20.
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
  variant = "default",
  style,
  ...textInputProps
}) {
  const isFrame = variant === "frame";
  const internalRef = useRef(null);
  const effectiveRef = inputRef ?? internalRef;
  const handleFocus = useKeyboardAwareInput(effectiveRef, onFocus);

  return (
    <View style={[styles.container, style]}>
      <Icon color={isFrame ? colors.palette.grey[500] : colors.icon.subtle} name="search" size={20} />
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
        style={[styles.input, isFrame && styles.inputFrame]}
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
          {isFrame ? (
            <Icon color={colors.palette.grey[400]} name="x-circle" size={20} />
          ) : (
            <Icon color={colors.icon.subtle} name="close-circle-fill" size={18} />
          )}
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
  input: {
    ...typography.p,
    ...fontVariants.inter.regular,
    minWidth: 0,
    flex: 1,
    height: "100%",
    paddingVertical: 0,
    color: colors.palette.grey[800],
    // No navegador, o contorno de foco preto aparecia por dentro da moldura.
    ...(Platform.OS === "web" ? { outlineStyle: "none" } : null),
  },
  inputFrame: { color: colors.palette.grey[900] },
});
