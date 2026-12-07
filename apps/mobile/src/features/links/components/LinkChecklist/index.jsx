import { Pressable, StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import FieldError from "@/components/ui/FieldError";
import Icon from "@/components/ui/Icon";
import LinkSection from "@/features/links/components/LinkSection";
import { formatSelectionCounter } from "@/features/links/link-messages";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Uma linha de seleção. `label` troca o texto mostrado, como o
 * "{nome} · já vinculado" da lista completa, e `locked` a mostra marcada,
 * esmaecida e sem toque (VINC 15 e 16; DEC-045).
 */
export function ChecklistOption({ item, checked, disabled, single, onToggle, label, locked = false }) {
  const isChecked = checked || locked;
  const isDisabled = disabled || locked;

  return (
    <Pressable
      accessibilityLabel={label ?? item.name}
      accessibilityRole={single ? "radio" : "checkbox"}
      accessibilityState={{ checked: isChecked, disabled: isDisabled }}
      disabled={isDisabled}
      onPress={() => onToggle(item.id)}
      style={({ pressed }) => [
        single ? styles.option : styles.row,
        !single && (isChecked ? styles.rowChecked : styles.rowUnchecked),
        locked && styles.rowLocked,
        pressed && !isDisabled && styles.pressed,
      ]}
    >
      {single ? (
        <View style={[styles.radio, disabled && styles.boxDisabled]}>
          {checked ? <View style={styles.radioDot} /> : null}
        </View>
      ) : (
        <View style={[styles.box, isChecked && styles.boxChecked, disabled && styles.boxDisabled]}>
          {isChecked ? <Icon color={colors.text.onBrand} name="check" size={16} /> : null}
        </View>
      )}
      <Text style={[single ? styles.optionText : styles.rowText, disabled && styles.optionTextDisabled]}>
        {label ?? item.name}
      </Text>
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
 * @param {React.ReactNode} [headerRight] ação no cabeçalho do bloco.
 * @param {React.ReactNode} [footer] mostrado depois das caixas, como o
 *   "+ Adicionar setor" dos VINC 03.2 e 04.2 (D5 da SPEC-008).
 * @param {() => void} [onClear] mostra "Limpar seleção" ao lado do contador,
 *   desabilitado com 0 marcados ou com `disabled` (FR-005 da SPEC-008; DEC-033
 *   q2). A tela só o passa a quem pode editar.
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
  footer,
  onClear,
  children,
}) {
  const counter = (
    <Text accessibilityLiveRegion="polite" style={styles.counter}>
      {formatSelectionCounter(selectedIds.length, choices.length)}
    </Text>
  );

  return (
    <LinkSection description={description} headerRight={headerRight} title={title}>
      {children}
      {single ? null : onClear ? (
        <View style={styles.counterRow}>
          {counter}
          <Button
            buttonStyle={BUTTON_STYLES.CLEAR}
            disabled={disabled || selectedIds.length === 0}
            label="Limpar seleção"
            onPress={onClear}
            size={BUTTON_SIZES.SMALL}
          />
        </View>
      ) : (
        counter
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
      {footer}
    </LinkSection>
  );
}

const styles = StyleSheet.create({
  // "4 de 6 selecionados": 12 px, médio, roxo (VINC 03.2 e 04.2).
  counter: {
    fontSize: 12,
    ...fontVariants.inter.medium,
    color: colors.brand.primary,
  },
  counterRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
  },
  options: { gap: 10 },
  // Linha da seleção múltipla: borda e raio 12; marcada, fundo lilás e borda
  // roxa; desmarcada, fundo branco e borda grey 200.
  row: {
    flexDirection: "row",
    alignItems: "center",
    gap: 16,
    minHeight: 48,
    paddingHorizontal: 14,
    paddingVertical: 12,
    borderWidth: 1,
    borderRadius: 12,
  },
  rowChecked: { borderColor: colors.brand.primary, backgroundColor: colors.palette.primary[50] },
  rowUnchecked: { borderColor: colors.palette.grey[200], backgroundColor: colors.surface.default },
  // "Já vinculado" na lista completa: marcada e esmaecida (VINC 15 e 16).
  rowLocked: { opacity: 0.6 },
  rowText: {
    fontSize: 16,
    lineHeight: 24,
    ...fontVariants.inter.regular,
    flex: 1,
    color: colors.palette.grey[900],
  },
  option: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    minHeight: 44,
    paddingVertical: 6,
  },
  pressed: { opacity: 0.7 },
  box: {
    width: 24,
    height: 24,
    borderRadius: 8,
    borderWidth: 1.5,
    borderColor: colors.palette.primary[500],
    alignItems: "center",
    justifyContent: "center",
  },
  boxChecked: { backgroundColor: colors.palette.primary[500] },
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
