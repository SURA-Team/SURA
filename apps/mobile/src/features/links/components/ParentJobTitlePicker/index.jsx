import { useState } from "react";
import { Modal, Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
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
 * nível, com "↳" abaixo do topo e o próprio cargo destacado com "Este cargo".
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
          {row.depth > 0 ? <Text style={styles.treeBranch}>↳</Text> : null}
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
 */
export function ParentJobTitleField({ valueLabel, onPress, error, disabled = false }) {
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
  const insets = useSafeAreaInsets();
  const [draft, setDraft] = useState(value);

  return (
    <Modal
      animationType="fade"
      onRequestClose={onClose}
      statusBarTranslucent
      transparent
      visible
    >
      <Pressable accessibilityLabel="Fechar" onPress={onClose} style={styles.overlay}>
        {/* O toque dentro da folha não pode fechar o modal junto com o de fora. */}
        <Pressable
          onPress={() => {}}
          style={[styles.sheet, { paddingBottom: Math.max(insets.bottom, 16) }]}
        >
          <View style={styles.handle} />
          <View style={styles.sheetHeader}>
            <Text accessibilityRole="header" style={styles.sheetTitle}>
              {PARENT_FIELD_LABEL}
            </Text>
            <Pressable
              accessibilityLabel="Fechar"
              accessibilityRole="button"
              hitSlop={8}
              onPress={onClose}
            >
              <Icon color={colors.palette.grey[900]} name="close" size={20} />
            </Pressable>
          </View>
          <Text style={styles.sheetSubtitle}>{PARENT_SHEET_SUBTITLE.toUpperCase()}</Text>

          <ScrollView bounces={false} showsVerticalScrollIndicator={false} style={styles.sheetList}>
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
          </ScrollView>

          <Text style={styles.help}>{PARENT_SHEET_HELP}</Text>
          <Button
            label="Confirmar"
            onPress={() => onConfirm(draft)}
            size={BUTTON_SIZES.LARGE}
            style={styles.confirm}
          />
        </Pressable>
      </Pressable>
    </Modal>
  );
}

const styles = StyleSheet.create({
  tree: { gap: 4 },
  treeRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    minHeight: 36,
    paddingRight: 10,
    borderRadius: 8,
  },
  treeRowCurrent: { backgroundColor: colors.palette.primary[50] },
  treeBranch: { fontSize: 14, color: colors.palette.grey[400] },
  treeName: {
    flex: 1,
    fontSize: 14,
    lineHeight: 20,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
  treeNameCurrent: { ...fontVariants.inter.semiBold, color: colors.brand.deep },
  treeCurrentTag: { fontSize: 11, ...fontVariants.inter.semiBold, color: colors.brand.primary },
  field: { gap: 8 },
  fieldLabel: {
    fontSize: 12,
    lineHeight: 16,
    letterSpacing: 0.4,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[600],
  },
  fieldBox: {
    minHeight: 52,
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    paddingHorizontal: 14,
    borderWidth: 1,
    borderRadius: 12,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  fieldBoxError: { borderColor: colors.status.danger },
  fieldValue: {
    flex: 1,
    fontSize: 16,
    lineHeight: 24,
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
    fontSize: 12,
    lineHeight: 18,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  pressed: { opacity: 0.72 },
  overlay: { flex: 1, justifyContent: "flex-end", backgroundColor: colors.overlay.modal },
  sheet: {
    maxHeight: "80%",
    gap: 12,
    paddingHorizontal: 16,
    paddingTop: 10,
    borderTopLeftRadius: 20,
    borderTopRightRadius: 20,
    backgroundColor: colors.surface.default,
  },
  handle: {
    width: 40,
    height: 4,
    borderRadius: 2,
    alignSelf: "center",
    backgroundColor: colors.border.default,
  },
  sheetHeader: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: 4,
  },
  sheetTitle: { fontSize: 18, lineHeight: 26, ...fontVariants.inter.bold, color: colors.palette.grey[900] },
  sheetSubtitle: {
    fontSize: 12,
    lineHeight: 16,
    letterSpacing: 0.4,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[600],
  },
  sheetList: { flexGrow: 0 },
  optionsCard: {
    borderWidth: 1,
    borderRadius: 12,
    borderColor: colors.palette.grey[200],
    paddingHorizontal: 16,
  },
  option: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    minHeight: 48,
    paddingVertical: 10,
  },
  optionDivider: { borderTopWidth: 1, borderTopColor: colors.palette.grey[200] },
  optionText: {
    flex: 1,
    fontSize: 15,
    lineHeight: 22,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[900],
  },
  optionTextChecked: { ...fontVariants.inter.semiBold },
  radio: {
    width: 22,
    height: 22,
    borderRadius: 11,
    borderWidth: 1.5,
    borderColor: colors.palette.grey[400],
    alignItems: "center",
    justifyContent: "center",
  },
  radioChecked: { borderColor: colors.brand.primary },
  radioDot: { width: 10, height: 10, borderRadius: 5, backgroundColor: colors.brand.primary },
  confirm: { width: "100%", borderRadius: 12 },
});
