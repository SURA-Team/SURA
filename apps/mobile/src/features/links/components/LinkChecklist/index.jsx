import { Pressable, StyleSheet, Text, View } from "react-native";
import Card, { CARD_VARIANTS } from "@/components/ui/Card";
import FieldError from "@/components/ui/FieldError";
import Icon from "@/components/ui/Icon";
import { formatSelectionCounter } from "@/features/links/link-messages";
import { colors, fontVariants, typography } from "@/theme";

function ChecklistOption({ item, checked, disabled, single, onToggle }) {
  return (
    <Pressable
      accessibilityLabel={item.name}
      accessibilityRole={single ? "radio" : "checkbox"}
      accessibilityState={{ checked, disabled }}
      disabled={disabled}
      onPress={() => onToggle(item.id)}
      style={({ pressed }) => [styles.option, pressed && !disabled && styles.pressed]}
    >
      {single ? (
        <View style={[styles.radio, disabled && styles.boxDisabled]}>
          {checked ? <View style={styles.radioDot} /> : null}
        </View>
      ) : (
        <View style={[styles.box, checked && styles.boxChecked, disabled && styles.boxDisabled]}>
          {checked ? <Icon color={colors.text.onBrand} name="check" size={14} /> : null}
        </View>
      )}
      <Text style={[styles.optionText, disabled && styles.optionTextDisabled]}>{item.name}</Text>
    </Pressable>
  );
}

/**
 * Bloco de seleção de Vínculos (VINC 03.2, 04.2 e 05.2): título, descrição, o
 * contador "<n> de <total> selecionados" e uma caixa por item. Sem permissão de
 * edição, as caixas ficam desabilitadas (seção 4 da especificação).
 *
 * @param {{ id: string, name: string }[]} choices itens oferecidos.
 * @param {string[]} selectedIds itens marcados.
 * @param {React.ReactNode} [headerRight] o "+ Adicionar", quando a pessoa pode cadastrar.
 * @param {boolean} [single] escolha de um só item, com botões de opção e sem o
 *   contador, como os perfis do cargo.
 * @param {React.ReactNode} [children] avisos do bloco, acima das caixas.
 */
export default function LinkChecklist({
  title,
  description,
  choices,
  selectedIds,
  onToggle,
  disabled = false,
  single = false,
  error,
  headerRight,
  children,
}) {
  return (
    <Card description={description} headerRight={headerRight} title={title} variant={CARD_VARIANTS.WARM}>
      {children}
      {single ? null : (
        <Text accessibilityLiveRegion="polite" style={styles.counter}>
          {formatSelectionCounter(selectedIds.length, choices.length)}
        </Text>
      )}
      {error ? <FieldError message={error} /> : null}
      <View
        accessibilityLabel={title}
        accessibilityRole={single ? "radiogroup" : "list"}
        style={styles.options}
      >
        {choices.map((item) => (
          <ChecklistOption
            checked={selectedIds.includes(item.id)}
            disabled={disabled}
            item={item}
            key={item.id}
            onToggle={onToggle}
            single={single}
          />
        ))}
      </View>
    </Card>
  );
}

const styles = StyleSheet.create({
  counter: {
    ...typography.small,
    ...fontVariants.inter.semiBold,
    color: colors.text.primary,
  },
  options: { gap: 4 },
  option: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    minHeight: 44,
    paddingVertical: 6,
  },
  pressed: { opacity: 0.7 },
  box: {
    width: 22,
    height: 22,
    borderRadius: 6,
    borderWidth: 2,
    borderColor: colors.brand.primary,
    alignItems: "center",
    justifyContent: "center",
  },
  boxChecked: { backgroundColor: colors.brand.primary },
  radio: {
    width: 22,
    height: 22,
    borderRadius: 11,
    borderWidth: 2,
    borderColor: colors.brand.primary,
    alignItems: "center",
    justifyContent: "center",
  },
  radioDot: {
    width: 10,
    height: 10,
    borderRadius: 5,
    backgroundColor: colors.brand.primary,
  },
  boxDisabled: { opacity: 0.5 },
  optionText: {
    ...typography.p,
    ...fontVariants.inter.regular,
    flex: 1,
    color: colors.text.primary,
  },
  optionTextDisabled: { color: colors.palette.grey[800] },
});
