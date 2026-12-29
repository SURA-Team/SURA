import { useRef, useState } from "react";
import {
  ActivityIndicator,
  Platform,
  Pressable,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import FieldError, { FIELD_ERROR_TONES } from "@/components/ui/FieldError";
import Icon from "@/components/ui/Icon";
import { FIELD_APPEARANCES, fieldStyles, frameFieldStyles } from "@/components/ui/TextField";
import useKeyboardAwareInput from "@/hooks/useKeyboardAwareInput";
import useAsyncSuggestions from "./useAsyncSuggestions";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Campo de texto que busca sugestões enquanto se digita.
 *
 * Texto e seleção são coisas separadas: `query` é o que está escrito, `selected`
 * é quem foi de fato escolhido. Digitar depois de escolher desfaz a seleção —
 * texto solto não identifica ninguém, e deixar o identificador antigo para trás
 * faria o campo mostrar um nome e enviar outro.
 *
 * A busca é assíncrona e cada requisição carrega um número de ordem: só a mais
 * recente pode escrever no estado, então uma resposta lenta que chega depois de
 * uma rápida é descartada em vez de sobrescrevê-la.
 *
 * @param {string} query texto digitado.
 * @param {(query: string) => void} onQueryChange
 * @param {{ id: string, name: string } | null} [selected] item escolhido.
 * @param {(item: { id: string, name: string } | null) => void} onSelect chamado
 *   com o item escolhido, e com `null` quando o texto muda ou o campo é limpo.
 * @param {(query: string) => Promise<{ id: string, name: string }[]>} onSearch
 *   consulta de fato. Recebe o texto já com espaços aparados.
 * @param {number} [minQueryLength] a partir de quantos caracteres buscar.
 * @param {"default" | "edit" | "frame"} [appearance] `FIELD_APPEARANCES`, como no
 *   `TextField`.
 */
export default function AutocompleteField({
  label,
  query = "",
  onQueryChange,
  selected = null,
  onSelect,
  onSearch,
  placeholder,
  error,
  hint,
  appearance = FIELD_APPEARANCES.DEFAULT,
  minQueryLength = 0,
  emptyMessage = "Nenhum resultado encontrado.",
  errorMessage = "Não foi possível buscar agora.",
  retryLabel = "Tentar novamente",
  clearAccessibilityLabel = "Limpar campo",
  accessibilityState,
  inputRef,
  onFocus,
  style,
  ...textInputProps
}) {
  const [isOpen, setIsOpen] = useState(false);
  const isFrame = appearance === FIELD_APPEARANCES.FRAME;
  const internalRef = useRef(null);
  const effectiveRef = inputRef ?? internalRef;
  const notifyFocus = useKeyboardAwareInput(effectiveRef, onFocus);

  const trimmedQuery = query.trim();
  const {
    suggestions,
    isSearching,
    hasFailed: searchFailed,
    retry,
  } = useAsyncSuggestions({
    enabled: isOpen && trimmedQuery.length >= minQueryLength,
    onSearch,
    query: trimmedQuery,
  });

  function handleChangeText(nextQuery) {
    onQueryChange?.(nextQuery);
    setIsOpen(true);
    // Mexeu no texto, a escolha anterior deixa de valer.
    if (selected) onSelect?.(null);
  }

  function handleSelect(item) {
    onSelect?.(item);
    onQueryChange?.(item.name);
    setIsOpen(false);
  }

  function handleClear() {
    onSelect?.(null);
    onQueryChange?.("");
    setIsOpen(false);
  }

  function handleFocus(event) {
    setIsOpen(true);
    notifyFocus(event);
  }

  const showList = isOpen && (isSearching || searchFailed || suggestions.length > 0 || trimmedQuery.length >= minQueryLength);

  return (
    <View style={[styles.container, style]}>
      <Text style={[styles.label, isFrame && frameFieldStyles.label]}>{label}</Text>

      <View
        style={[
          styles.inputContainer,
          appearance === FIELD_APPEARANCES.EDIT && fieldStyles.inputEdit,
          isFrame && frameFieldStyles.input,
          error && styles.inputContainerError,
          isFrame && error && [frameFieldStyles.inputError, frameFieldStyles.inputErrorSingleLine],
        ]}
      >
        <TextInput
          accessibilityLabel={label}
          accessibilityState={{ ...accessibilityState, invalid: Boolean(error) }}
          autoCorrect={false}
          onChangeText={handleChangeText}
          onFocus={handleFocus}
          placeholder={placeholder}
          placeholderTextColor={colors.palette.grey[500]}
          ref={effectiveRef}
          style={[styles.input, isFrame && frameFieldStyles.inputText]}
          value={query}
          {...textInputProps}
        />

        {isSearching ? (
          <ActivityIndicator color={colors.brand.primary} size="small" />
        ) : query.length > 0 ? (
          <Pressable
            accessibilityLabel={clearAccessibilityLabel}
            accessibilityRole="button"
            hitSlop={8}
            onPress={handleClear}
            style={({ pressed }) => pressed && styles.pressed}
          >
            <Icon color={colors.icon.muted} name="x-circle" size={18} />
          </Pressable>
        ) : null}
      </View>

      {showList ? (
        <View style={styles.suggestions}>
          {isSearching ? (
            <View style={styles.state}>
              <Text style={styles.stateText}>Buscando…</Text>
            </View>
          ) : searchFailed ? (
            <View style={styles.state}>
              <Text style={styles.stateText}>{errorMessage}</Text>
              <Pressable
                accessibilityRole="button"
                hitSlop={6}
                onPress={retry}
                style={({ pressed }) => pressed && styles.pressed}
              >
                <Text style={styles.retryText}>{retryLabel}</Text>
              </Pressable>
            </View>
          ) : suggestions.length === 0 ? (
            <View style={styles.state}>
              <Text style={styles.stateText}>{emptyMessage}</Text>
            </View>
          ) : (
            suggestions.map((item) => {
              const isSelected = item.id === selected?.id;

              return (
                <Pressable
                  accessibilityRole="button"
                  accessibilityState={{ selected: isSelected }}
                  key={item.id}
                  onPress={() => handleSelect(item)}
                  style={({ pressed }) => [
                    styles.suggestion,
                    isSelected && styles.suggestionSelected,
                    pressed && styles.pressed,
                  ]}
                >
                  <Text
                    numberOfLines={1}
                    style={[
                      styles.suggestionText,
                      isSelected && styles.suggestionTextSelected,
                    ]}
                  >
                    {item.name}
                  </Text>
                </Pressable>
              );
            })
          )}
        </View>
      ) : null}

      {error ? (
        <FieldError
          message={error}
          tone={isFrame ? FIELD_ERROR_TONES.FRAME : FIELD_ERROR_TONES.ERROR}
        />
      ) : hint ? (
        <Text style={[styles.hintText, isFrame && frameFieldStyles.hintText]}>{hint}</Text>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 6 },
  label: fieldStyles.label,
  // A moldura fica no contêiner, e não no campo, porque o indicador de busca e o
  // botão de limpar ficam dentro dela.
  inputContainer: {
    height: 46,
    paddingHorizontal: 14,
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 8,
    backgroundColor: colors.surface.default,
  },
  inputContainerError: fieldStyles.inputError,
  input: {
    ...typography.p,
    ...fontVariants.inter.regular,
    minWidth: 0,
    flex: 1,
    height: "100%",
    paddingVertical: 0,
    color: colors.palette.grey[800],
    // O texto que não cabe termina com "…", como no celular.
    ...(Platform.OS === "web" ? { textOverflow: "ellipsis" } : null),
  },
  suggestions: {
    overflow: "hidden",
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 8,
    backgroundColor: colors.surface.default,
  },
  suggestion: {
    minHeight: 44,
    paddingHorizontal: 12,
    justifyContent: "center",
  },
  suggestionSelected: { backgroundColor: colors.surface.tintAlt },
  suggestionText: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.secondary,
  },
  suggestionTextSelected: {
    ...fontVariants.inter.semiBold,
    color: colors.brand.primaryVivid,
  },
  state: {
    padding: 12,
    gap: 4,
  },
  stateText: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.subtle,
  },
  retryText: {
    ...typography.small,
    ...fontVariants.inter.semiBold,
    color: colors.brand.primary,
  },
  errorText: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.status.dangerText,
  },
  hintText: fieldStyles.hintText,
  pressed: { opacity: 0.72 },
});
