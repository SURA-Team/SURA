import { useState } from "react";
import {
  Modal,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import Button, { BUTTON_SIZES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

// `LIST` (padrão): opções soltas, a escolhida em destaque com "✓". `CHECKLIST`:
// "x" no topo, subtítulo, opções num cartão com divisórias e caixas de seleção à
// direita, nota abaixo e a folha na largura da coluna no computador, como nos
// frames de cargo (CARG 07.15).
export const OPTION_SHEET_APPEARANCES = Object.freeze({
  LIST: "list",
  CHECKLIST: "checklist",
});

/**
 * Folha ancorada na base da tela com uma lista de opções de escolha única. É a
 * lista do `SelectField` e serve a qualquer escolha disparada por um botão, como
 * "Adicionar novo responsável" (PROP 05.1).
 *
 * @param {{ label: string, value: unknown, description?: string }[]} options
 * @param {(option) => void} onSelect chamado com a opção; a folha não fecha
 *   sozinha, `onClose` fica com quem usa.
 *
 * Seleção múltipla (SPEC-007, D16): com `selectedValues` e `onConfirm`, tocar
 * marca e desmarca as opções, e **Confirmar (N)** entrega a lista escolhida, na
 * ordem das opções. Fechar sem confirmar não muda nada, e a folha reabre com
 * `selectedValues`. Sem as duas, a folha é de escolha única, como antes.
 *
 * @param {unknown[]} [selectedValues] valores já escolhidos (seleção múltipla).
 * @param {(values: unknown[]) => void} [onConfirm] chamado com os escolhidos;
 *   a folha não fecha sozinha.
 * @param {"list" | "checklist"} [appearance] `OPTION_SHEET_APPEARANCES`.
 * @param {string} [subtitle] na `CHECKLIST`, linha em caixa alta acima das
 *   opções, como "Escolha um ou mais".
 * @param {string} [note] na `CHECKLIST`, texto abaixo das opções.
 */
export default function OptionSheet({
  visible,
  title,
  options = [],
  value,
  onSelect,
  onClose,
  emptyLabel = "Nenhuma opção disponível",
  selectedValues,
  onConfirm,
  appearance = OPTION_SHEET_APPEARANCES.LIST,
  subtitle,
  note,
}) {
  const insets = useSafeAreaInsets();
  const isChecklist = appearance === OPTION_SHEET_APPEARANCES.CHECKLIST;
  const isMultiple = Array.isArray(selectedValues) && typeof onConfirm === "function";
  // Escolha em andamento: volta à recebida cada vez que a folha abre.
  const [draft, setDraft] = useState(selectedValues ?? []);
  const [wasVisible, setWasVisible] = useState(visible);
  if (visible !== wasVisible) {
    setWasVisible(visible);
    if (visible) setDraft(selectedValues ?? []);
  }

  function toggle(optionValue) {
    setDraft((current) =>
      current.includes(optionValue)
        ? current.filter((item) => item !== optionValue)
        : [...current, optionValue],
    );
  }

  function confirm() {
    onConfirm(options.map((option) => option.value).filter((item) => draft.includes(item)));
  }

  return (
    <Modal
      animationType="fade"
      onRequestClose={onClose}
      statusBarTranslucent
      transparent
      visible={visible}
    >
      <Pressable accessibilityLabel="Fechar lista" onPress={onClose} style={styles.overlay}>
        {/* O toque dentro da folha não pode fechar o modal junto com o de fora. */}
        <Pressable
          accessibilityRole="menu"
          onPress={() => {}}
          style={[
            styles.sheet,
            isChecklist && styles.sheetChecklist,
            { paddingBottom: isChecklist ? Math.max(insets.bottom, 24) + 8 : Math.max(insets.bottom, 12) },
          ]}
        >
          <View style={[styles.handle, isChecklist && styles.handleChecklist]} />
          {isChecklist ? (
            <>
              <Text accessibilityRole="header" style={[styles.title, styles.titleChecklist]}>
                {title}
              </Text>
              {/* CARG 07.15: "x" de 20 numa área de 44, no canto, na altura do título. */}
              <Pressable
                accessibilityLabel="Fechar"
                accessibilityRole="button"
                onPress={onClose}
                style={({ pressed }) => [styles.close, pressed && styles.pressed]}
              >
                <Icon color={colors.palette.grey[900]} name="x" size={20} />
              </Pressable>
            </>
          ) : (
            <Text style={styles.title}>{title}</Text>
          )}
          {isChecklist && subtitle ? (
            <Text style={styles.subtitle}>{subtitle.toUpperCase()}</Text>
          ) : null}

          <ScrollView
            bounces={false}
            contentContainerStyle={isChecklist ? styles.checklist : styles.list}
            showsVerticalScrollIndicator={false}
            style={isChecklist && styles.checklistScroll}
          >
            {options.length === 0 ? (
              <Text style={styles.empty}>{emptyLabel}</Text>
            ) : null}
            {options.map((option, index) => {
              const isSelected = isMultiple
                ? draft.includes(option.value)
                : option.value === value;

              if (isChecklist) {
                return (
                  <Pressable
                    accessibilityLabel={option.label}
                    accessibilityRole={isMultiple ? "checkbox" : "menuitem"}
                    accessibilityState={
                      isMultiple ? { checked: isSelected } : { selected: isSelected }
                    }
                    key={String(option.value)}
                    onPress={() => (isMultiple ? toggle(option.value) : onSelect(option))}
                    style={({ pressed }) => [
                      styles.checkRow,
                      index > 0 && styles.checkRowDivided,
                      pressed && styles.pressed,
                    ]}
                  >
                    <View style={styles.optionTexts}>
                      <Text style={[styles.checkText, isSelected && styles.checkTextSelected]}>
                        {option.label}
                      </Text>
                      {option.description ? (
                        <Text style={styles.optionDescription}>{option.description}</Text>
                      ) : null}
                    </View>
                    <View style={[styles.checkbox, isSelected && styles.checkboxChecked]}>
                      {isSelected ? (
                        <Icon color={colors.text.onBrand} name="check" size={16} />
                      ) : null}
                    </View>
                  </Pressable>
                );
              }

              return (
                <Pressable
                  accessibilityLabel={option.label}
                  accessibilityRole={isMultiple ? "checkbox" : "menuitem"}
                  accessibilityState={isMultiple ? { checked: isSelected } : { selected: isSelected }}
                  key={String(option.value)}
                  onPress={() => (isMultiple ? toggle(option.value) : onSelect(option))}
                  style={({ pressed }) => [
                    styles.option,
                    isSelected && styles.optionSelected,
                    pressed && styles.pressed,
                  ]}
                >
                  <View style={styles.optionTexts}>
                    <Text style={[styles.optionText, isSelected && styles.optionTextSelected]}>
                      {option.label}
                    </Text>
                    {option.description ? (
                      <Text style={styles.optionDescription}>{option.description}</Text>
                    ) : null}
                  </View>
                  {isSelected ? (
                    <Icon color={colors.brand.primary} name="check" size={18} />
                  ) : null}
                </Pressable>
              );
            })}
          </ScrollView>
          {isChecklist && note ? <Text style={styles.note}>{note}</Text> : null}
          {isMultiple ? (
            <Button
              label={`Confirmar (${draft.length})`}
              onPress={confirm}
              size={BUTTON_SIZES.LARGE}
              style={isChecklist ? styles.confirmChecklist : styles.confirm}
              textStyle={isChecklist && styles.confirmChecklistText}
            />
          ) : null}
        </Pressable>
      </Pressable>
    </Modal>
  );
}

const styles = StyleSheet.create({
  overlay: {
    flex: 1,
    justifyContent: "flex-end",
    backgroundColor: colors.overlay.modal,
  },
  sheet: {
    maxHeight: "70%",
    paddingHorizontal: 16,
    paddingTop: 10,
    borderTopLeftRadius: 20,
    borderTopRightRadius: 20,
    backgroundColor: colors.surface.default,
  },
  handle: {
    width: 40,
    height: 4,
    marginBottom: 12,
    borderRadius: 2,
    alignSelf: "center",
    backgroundColor: colors.border.default,
  },
  title: {
    ...typography.h6,
    ...fontVariants.inter.bold,
    marginBottom: 8,
    color: colors.palette.grey[900],
  },
  list: { paddingBottom: 8 },
  empty: {
    ...typography.p,
    ...fontVariants.inter.regular,
    paddingVertical: 12,
    color: colors.palette.grey[500],
  },
  option: {
    minHeight: 48,
    paddingHorizontal: 12,
    paddingVertical: 8,
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    borderRadius: 8,
  },
  optionSelected: { backgroundColor: colors.palette.primary[50] },
  optionTexts: { flex: 1 },
  optionText: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
  optionTextSelected: { ...fontVariants.inter.semiBold, color: colors.brand.deep },
  optionDescription: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  pressed: { opacity: 0.72 },
  confirm: { marginTop: 8, borderRadius: 8 },
  // CARG 07.15: 12 entre o puxador, o título, o campo, a nota e o botão.
  sheetChecklist: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    borderTopLeftRadius: 24,
    borderTopRightRadius: 24,
  },
  handleChecklist: { backgroundColor: colors.palette.grey[300] },
  // O título fica numa caixa 20 mais estreita de cada lado, deixando lugar
  // para o "x".
  titleChecklist: {
    marginBottom: 12,
    paddingHorizontal: 20,
    fontSize: 18,
    lineHeight: 26,
  },
  close: {
    position: "absolute",
    top: 17,
    right: 4,
    width: 44,
    height: 44,
    alignItems: "center",
    justifyContent: "center",
  },
  subtitle: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 19,
    marginBottom: 6,
    color: colors.palette.grey[600],
  },
  checklistScroll: { flexGrow: 0 },
  checklist: {
    paddingHorizontal: 16,
    paddingVertical: 4,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
  },
  // Linha de 47: 12 em cima e embaixo do texto de 16.
  checkRow: {
    paddingVertical: 12,
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
  },
  checkRowDivided: { borderTopWidth: 1, borderTopColor: colors.palette.grey[200] },
  checkText: {
    ...fontVariants.inter.regular,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  checkTextSelected: { ...fontVariants.inter.semiBold },
  checkbox: {
    width: 22,
    height: 22,
    alignItems: "center",
    justifyContent: "center",
    borderWidth: 2,
    borderColor: colors.palette.grey[400],
    borderRadius: 6,
    backgroundColor: colors.surface.default,
  },
  checkboxChecked: { borderColor: colors.brand.primary, backgroundColor: colors.brand.primary },
  note: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    marginTop: 12,
    color: colors.palette.grey[500],
  },
  confirmChecklist: { marginTop: 12, borderRadius: 12 },
  confirmChecklistText: { ...fontVariants.inter.semiBold, fontSize: 16, lineHeight: 20 },
});
