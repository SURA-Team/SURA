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
 * @param {string} [hint] texto de ajuda abaixo do campo.
 * @param {object} [labelStyle] @param {object} [selectStyle] @param {object} [textStyle]
 *   ajustes do rótulo, da moldura e do valor, para frames com outras medidas
 *   (USR 15.06).
 * @param {number} [iconSize] tamanho da seta, que nos frames das tarefas é 20
 *   (TAR 38.09).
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
  hint,
  style,
  labelStyle,
  selectStyle,
  textStyle,
  iconSize = 24,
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
      <Text style={[styles.fieldLabel, labelStyle]}>{label}</Text>

      <Pressable
        accessibilityLabel={label}
        accessibilityRole="button"
        accessibilityState={{ expanded: isExpanded }}
        accessibilityValue={{ text: selectedOption?.label ?? placeholder }}
        onPress={() => setExpanded(!isExpanded)}
        style={({ pressed }) => [
          styles.select,
          selectStyle,
          isExpanded && styles.selectOpen,
          pressed && styles.pressed,
        ]}
      >
        {/* Um valor vazio ou fora das opções cai no placeholder: melhor
            anunciar que nada está escolhido do que deixar o campo vazio. */}
        <Text
          numberOfLines={1}
          style={[styles.selectText, !selectedOption && styles.placeholderText, textStyle]}
        >
          {selectedOption?.label ?? placeholder}
        </Text>
        <Icon
          color={colors.palette.grey[500]}
          name="chevron-down"
          size={iconSize}
          style={isExpanded ? styles.chevronOpen : null}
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
                  {selected ? (
                    <Icon color={colors.brand.primary} name="check" size={18} />
                  ) : null}
                </Pressable>
              );
            })
          )}
        </View>
      )}

      {hint ? <Text style={styles.hint}>{hint}</Text> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  // Seletor e lista de opções do painel de filtros (PROP 01.1 e 01.7).
  fieldContainer: { gap: 6 },
  fieldLabel: {
    ...typography.label,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[900],
  },
  select: {
    minHeight: 46,
    padding: 12,
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    borderWidth: 1.5,
    borderColor: colors.palette.grey[200],
    borderRadius: 12,
    backgroundColor: colors.surface.default,
  },
  selectOpen: {
    borderColor: colors.brand.primary,
  },
  chevronOpen: { transform: [{ rotate: "180deg" }] },
  selectText: {
    ...typography.p,
    ...fontVariants.inter.regular,
    minWidth: 0,
    flex: 1,
    color: colors.palette.grey[900],
  },
  placeholderText: { color: colors.palette.grey[500] },
  // A dica segue a do TextField: texto pequeno, sem maiúsculas (USR 19.02).
  hint: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  options: {
    padding: 4,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 12,
    backgroundColor: colors.surface.default,
    shadowColor: "#000000",
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.1,
    shadowRadius: 12,
    elevation: 3,
  },
  option: {
    minHeight: 44,
    padding: 12,
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    borderRadius: 8,
  },
  optionSelected: { backgroundColor: colors.palette.primary[50] },
  optionText: {
    ...typography.p,
    ...fontVariants.inter.regular,
    flex: 1,
    color: colors.palette.grey[800],
  },
  optionTextSelected: {
    ...fontVariants.inter.semiBold,
    color: colors.brand.deep,
  },
  pressed: { opacity: 0.72 },
});
