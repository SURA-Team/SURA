import { useRef, useState } from "react";
import { Platform, Pressable, StyleSheet, TextInput, View } from "react-native";
import Icon from "@/components/ui/Icon";
import useKeyboardAwareInput from "@/hooks/useKeyboardAwareInput";
import { colors, fontVariants, typography } from "@/theme";

export const SEARCH_FIELD_APPEARANCES = Object.freeze({
  DEFAULT: "default",
  // Busca dos frames de cargo (CARG 07.01, 07.09 e 07.13): raio 12, lupa e
  // texto de exemplo em #6D717F, texto digitado em #131927 e o "x" de 20 em
  // #9EA2AE (SPEC-007, D18).
  FRAME: "frame",
});

/**
 * Campo de busca: ícone e entrada de texto dentro da mesma moldura.
 *
 * Traz só o campo. O que costuma acompanhá-lo — botão de filtros, atalhos,
 * contagem de resultados — pertence à tela, que compõe do lado de fora.
 *
 * Nasce com 48 de altura e a largura de quem o contém. Para dividir uma linha com
 * um botão, quem monta a linha passa `flex: 1` no `style`: numa coluna, o `flex`
 * vale para a altura e achataria o campo.
 *
 * @param {(value: string) => void} [onSubmit] chamado com o valor atual quando o
 *   teclado confirma a busca.
 * @param {() => void} [onClear] com ele, o campo preenchido mostra o "x" que
 *   apaga a busca (CHAT 22.04 e 22.05).
 * @param {boolean} [highlightOnFocus] com foco, a moldura fica roxa e mais
 *   grossa, sem o contorno do navegador na web (CARG 07.09 e 07.13).
 * @param {"default" | "frame"} [appearance] `SEARCH_FIELD_APPEARANCES`.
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
  highlightOnFocus = false,
  appearance = SEARCH_FIELD_APPEARANCES.DEFAULT,
  variant = "default",
  style,
  onBlur,
  ...textInputProps
}) {
  // Os frames de cargo (`appearance`) e os das SPEC 009 e 013 (`variant`)
  // dividem as cores e o "x"; o raio 12 é só dos de cargo.
  const isCargoFrame = appearance === SEARCH_FIELD_APPEARANCES.FRAME;
  const isVariantFrame = variant === "frame";
  const isFrame = isCargoFrame || isVariantFrame;
  const internalRef = useRef(null);
  const effectiveRef = inputRef ?? internalRef;
  const [isFocused, setIsFocused] = useState(false);
  const handleFocus = useKeyboardAwareInput(effectiveRef, (event) => {
    if (highlightOnFocus) setIsFocused(true);
    onFocus?.(event);
  });

  return (
    <View
      style={[
        styles.container,
        isCargoFrame && frameStyles.container,
        highlightOnFocus && isFocused && styles.containerFocused,
        style,
      ]}
    >
      <Icon color={isFrame ? colors.palette.grey[500] : colors.icon.subtle} name="search" size={20} />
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
        placeholderTextColor={isFrame ? colors.palette.grey[500] : colors.palette.grey[800]}
        returnKeyType="search"
        style={[
          styles.input,
          isFrame && styles.inputFrame,
          highlightOnFocus && styles.inputWithoutOutline,
        ]}
        value={value}
        {...textInputProps}
      />
      {onClear && value ? (
        <Pressable
          accessibilityLabel="Limpar busca"
          accessibilityRole="button"
          hitSlop={isFrame ? 12 : 8}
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
    // No navegador, o contorno de foco preto aparecia por dentro da moldura.
    ...(Platform.OS === "web" ? { outlineStyle: "none" } : null),
  },
  inputFrame: { color: colors.palette.grey[900] },
});

// `SEARCH_FIELD_APPEARANCES.FRAME` (CARG 07.01 e 07.09).
const frameStyles = StyleSheet.create({
  container: { borderRadius: 12 },
});
