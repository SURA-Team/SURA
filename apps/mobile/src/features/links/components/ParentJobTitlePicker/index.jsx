import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import BottomSheet from "@/components/ui/BottomSheet";
import Button, { BUTTON_SIZES } from "@/components/ui/Button";
import FieldError from "@/components/ui/FieldError";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

export const PARENT_FIELD_LABEL = "Cargo superior";
export const PARENT_FIELD_HELP = "Quem fica acima deste cargo na árvore de cargos.";
export const PARENT_SHEET_SUBTITLE = "Escolha quem fica acima";
export const PARENT_SHEET_HELP = "O próprio cargo e os que estão abaixo dele não aparecem aqui.";
export const CURRENT_JOB_TITLE_LABEL = "Este cargo";

// Recuo de cada nível da árvore (VINC 08.50).
const TREE_INDENT = 20;

/**
 * Bloco "Árvore de cargos" (VINC 08.50): uma linha por cargo, recuada pelo
 * nível, com a seta abaixo do topo e o próprio cargo destacado com "Este cargo".
 * `rows` vem de `buildJobTitleTree`.
 */
export function JobTitleTree({ rows = [] }) {
  return (
    <View accessibilityLabel="Árvore de cargos" accessibilityRole="list" style={styles.tree}>
      {rows.map((row) => (
        <View
          key={row.id}
          style={[
            styles.treeRow,
            { paddingLeft: 10 + row.depth * TREE_INDENT },
            row.isCurrent && styles.treeRowCurrent,
          ]}
        >
          {row.depth > 0 ? (
            <Icon color={colors.palette.grey[400]} name="arrow-elbow-down-right" size={16} />
          ) : null}
          <Text
            numberOfLines={1}
            style={[styles.treeName, row.isCurrent && styles.treeNameCurrent]}
          >
            {row.name}
          </Text>
          {row.isCurrent ? <Text style={styles.treeCurrentTag}>{CURRENT_JOB_TITLE_LABEL}</Text> : null}
        </View>
      ))}
    </View>
  );
}

/**
 * Campo "Cargo superior" (VINC 08.50, 08.55 e 08.56): rótulo, a caixa com a
 * escolha e a seta, que abre a folha, a ajuda e o erro do campo. Sem
 * `onPress`, mostra só o valor, para quem não pode editar.
 *
 * @param {boolean} [changed] a escolha difere da gravada: borda roxa (VINC
 *   08.52). O erro prevalece.
 */
export function ParentJobTitleField({
  valueLabel,
  onPress,
  error,
  changed = false,
  disabled = false,
}) {
  return (
    <View style={styles.field}>
      <Text style={styles.fieldLabel}>{PARENT_FIELD_LABEL.toUpperCase()}</Text>
      {onPress ? (
        <Pressable
          accessibilityLabel={PARENT_FIELD_LABEL}
          accessibilityRole="button"
          accessibilityState={{ disabled, invalid: Boolean(error) }}
          accessibilityValue={{ text: valueLabel }}
          disabled={disabled}
          onPress={onPress}
          style={({ pressed }) => [
            styles.fieldBox,
            changed && !error && styles.fieldBoxChanged,
            error && styles.fieldBoxError,
            pressed && styles.pressed,
          ]}
        >
          <Text numberOfLines={1} style={styles.fieldValue}>
            {valueLabel}
          </Text>
          <Icon color={colors.palette.grey[500]} name="chevron-down" size={20} />
        </Pressable>
      ) : (
        <Text style={styles.fieldReadOnly}>{valueLabel}</Text>
      )}
      {error ? <FieldError message={error} /> : null}
      <Text style={styles.help}>{PARENT_FIELD_HELP}</Text>
    </View>
  );
}

/**
 * Folha "Cargo superior" (VINC 08.51): "Escolha quem fica acima", uma linha
 * por opção com botão de opção, a ajuda e **Confirmar**, que só muda a escolha
 * na tela (nada é gravado). Fechar sem confirmar mantém a escolha anterior. A
 * tela só a monta aberta, e cada abertura parte da escolha em andamento.
 *
 * @param {{ label: string, value: string }[]} options as opções do seletor,
 *   com "Sem cargo superior" primeiro.
 * @param {(value: string) => void} onConfirm
 */
export function ParentJobTitleSheet({ options = [], value, onConfirm, onClose }) {
  const [draft, setDraft] = useState(value);

  return (
    <BottomSheet
      footer={
        <>
          <Text style={[styles.help, styles.sheetHelp]}>{PARENT_SHEET_HELP}</Text>
          <Button
            label="Confirmar"
            onPress={() => onConfirm(draft)}
            size={BUTTON_SIZES.LARGE}
            style={styles.confirm}
            textStyle={styles.confirmText}
          />
        </>
      }
      onClose={onClose}
      title={PARENT_FIELD_LABEL}
      visible
    >
      <View style={styles.field}>
        <Text style={styles.fieldLabel}>{PARENT_SHEET_SUBTITLE.toUpperCase()}</Text>
        <View accessibilityRole="radiogroup" style={styles.optionsCard}>
          {options.map((option, index) => {
            const checked = option.value === draft;

            return (
              <Pressable
                accessibilityLabel={option.label}
                accessibilityRole="radio"
                accessibilityState={{ checked }}
                key={option.value || "none"}
                onPress={() => setDraft(option.value)}
                style={({ pressed }) => [
                  styles.option,
                  index > 0 && styles.optionDivider,
                  pressed && styles.pressed,
                ]}
              >
                <Text style={[styles.optionText, checked && styles.optionTextChecked]}>
                  {option.label}
                </Text>
                <View style={[styles.radio, checked && styles.radioChecked]}>
                  {checked ? <View style={styles.radioDot} /> : null}
                </View>
              </Pressable>
            );
          })}
        </View>
      </View>
    </BottomSheet>
  );
}

const styles = StyleSheet.create({
  tree: { gap: 8 },
  treeRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    minHeight: 32,
    paddingVertical: 6,
    paddingRight: 10,
    borderRadius: 8,
  },
  treeRowCurrent: { backgroundColor: colors.palette.primary[50] },
  treeName: {
    flex: 1,
    fontSize: 14,
    lineHeight: 20,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[900],
  },
  treeNameCurrent: { ...fontVariants.inter.bold, color: colors.brand.deep },
  treeCurrentTag: {
    paddingHorizontal: 8,
    fontSize: 11,
    lineHeight: 16,
    ...fontVariants.inter.semiBold,
    color: colors.brand.primary,
  },
  field: { gap: 6 },
  fieldLabel: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[600],
  },
  fieldBox: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    paddingHorizontal: 14,
    paddingVertical: 13,
    borderWidth: 1,
    borderRadius: 12,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  fieldBoxChanged: { borderWidth: 2, borderColor: colors.brand.primary },
  fieldBoxError: { borderColor: colors.status.danger },
  fieldValue: {
    flex: 1,
    fontSize: 16,
    lineHeight: 23,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[900],
  },
  fieldReadOnly: {
    fontSize: 16,
    lineHeight: 24,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[900],
  },
  help: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  // A ajuda fica a 6 da lista, e o rodapé da folha dá 12 (VINC 08.51).
  sheetHelp: { marginTop: -6 },
  pressed: { opacity: 0.72 },
  optionsCard: {
    borderWidth: 1,
    borderRadius: 16,
    borderColor: colors.palette.grey[200],
    paddingHorizontal: 16,
    paddingVertical: 4,
    backgroundColor: colors.surface.default,
  },
  option: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    minHeight: 47,
    paddingVertical: 12,
  },
  optionDivider: { borderTopWidth: 1, borderTopColor: colors.palette.grey[200] },
  optionText: {
    flex: 1,
    fontSize: 16,
    lineHeight: 23,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[900],
  },
  optionTextChecked: { ...fontVariants.inter.semiBold },
  radio: {
    width: 22,
    height: 22,
    borderRadius: 11,
    borderWidth: 2,
    borderColor: colors.palette.grey[400],
    alignItems: "center",
    justifyContent: "center",
  },
  radioChecked: { borderColor: colors.brand.primary },
  radioDot: { width: 10, height: 10, borderRadius: 5, backgroundColor: colors.brand.primary },
  confirm: { borderRadius: 12 },
  confirmText: { ...fontVariants.inter.semiBold, lineHeight: 20 },
});
