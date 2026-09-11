import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Seleção de valor único que expande a lista no próprio lugar.
 *
 * Serve a listas curtas fora de uma área rolável, onde cobrir a tela com uma
 * folha seria desproporcional. Para listas longas ou dentro de uma rolagem,
 * `SelectField` abre em uma folha e evita criar uma segunda rolagem no mesmo
 * eixo.
 *
 * O estado de aberto pode ser controlado por quem usa — passando `isOpen` e
 * `onOpenChange` — quando vários seletores precisam se revezar, de modo que
 * abrir um feche o anterior. Sem essas props, o componente cuida disso sozinho.
 *
 * @param {{ label: string, value: unknown }[]} options opções disponíveis.
 * @param {unknown} [value] valor selecionado. String vazia, `null` e `undefined`
 *   contam como nada escolhido — é assim que um filtro representa "sem filtro",
 *   mesmo quando a lista traz uma opção neutra com esse valor. Um valor sem
 *   correspondência entre as opções também cai nesse caso.
 * @param {boolean} [isOpen] estado controlado. Omitir deixa o controle interno.
 * @param {(isOpen: boolean) => void} [onOpenChange] par de `isOpen`.
 */
export default function InlineSelect({
  label,
  placeholder,
  options = [],
  value,
  onChange,
  isOpen,
  onOpenChange,
  emptyLabel = "Nenhuma opção disponível",
  style,
}) {
  const [isOpenInternally, setIsOpenInternally] = useState(false);
  const isControlled = isOpen !== undefined;
  const isExpanded = isControlled ? isOpen : isOpenInternally;

  const hasValue = value !== undefined && value !== null && value !== "";
  const selectedOption = hasValue
    ? options.find((option) => option.value === value)
    : undefined;

  function setExpanded(nextIsExpanded) {
    if (isControlled) onOpenChange?.(nextIsExpanded);
    else setIsOpenInternally(nextIsExpanded);
  }

  function handleSelect(option) {
    onChange?.(option.value);
    setExpanded(false);
  }

  return (
    <View style={[styles.fieldContainer, style]}>
      <Text style={styles.fieldLabel}>{label}</Text>

      <Pressable
        accessibilityLabel={label}
        accessibilityRole="button"
        accessibilityState={{ expanded: isExpanded }}
        accessibilityValue={{ text: selectedOption?.label ?? placeholder }}
        onPress={() => setExpanded(!isExpanded)}
        style={({ pressed }) => [
          styles.select,
          isExpanded && styles.selectOpen,
          pressed && styles.pressed,
        ]}
      >
        {/* Um valor vazio ou fora das opções cai no placeholder: melhor
            anunciar que nada está escolhido do que deixar o campo vazio. */}
        <Text
          numberOfLines={1}
          style={[styles.selectText, !selectedOption && styles.placeholderText]}
        >
          {selectedOption?.label ?? placeholder}
        </Text>
        <Icon
          color={colors.icon.faint}
          name={isExpanded ? "arrow-up" : "arrow-down"}
          size={20}
        />
      </Pressable>

      {isExpanded && (
        <View style={styles.options}>
          {options.length === 0 ? (
            <View style={styles.option}>
              <Text style={[styles.optionText, styles.placeholderText]}>
                {emptyLabel}
              </Text>
            </View>
          ) : (
            options.map((option) => {
              const selected = option.value === value;

              return (
                <Pressable
                  accessibilityRole="button"
                  accessibilityState={{ selected }}
                  key={String(option.value)}
                  onPress={() => handleSelect(option)}
                  style={({ pressed }) => [
                    styles.option,
                    selected && styles.optionSelected,
                    pressed && styles.pressed,
                  ]}
                >
                  <Text
                    style={[
                      styles.optionText,
                      selected && styles.optionTextSelected,
                    ]}
                  >
                    {option.label}
                  </Text>
                </Pressable>
              );
            })
          )}
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  fieldContainer: { gap: 7 },
  fieldLabel: {
    ...typography.small,
    ...fontVariants.inter.medium,
    color: colors.text.primary,
  },
  select: {
    minHeight: 46,
    paddingHorizontal: 12,
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 12,
    backgroundColor: colors.surface.default,
  },
  selectOpen: {
    borderColor: colors.brand.primaryAlt,
  },
  selectText: {
    ...typography.h6,
    ...fontVariants.inter.regular,
    minWidth: 0,
    flex: 1,
    color: colors.text.primary,
  },
  placeholderText: { color: colors.text.placeholder },
  options: {
    overflow: "hidden",
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 12,
    backgroundColor: colors.surface.default,
  },
  option: {
    minHeight: 40,
    paddingHorizontal: 12,
    justifyContent: "center",
  },
  optionSelected: { backgroundColor: colors.surface.tintAlt },
  optionText: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.faint,
  },
  optionTextSelected: {
    ...fontVariants.inter.semiBold,
    color: colors.brand.primaryVivid,
  },
  pressed: { opacity: 0.72 },
});
