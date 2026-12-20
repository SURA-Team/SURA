import { useState } from "react";
import { Modal, Pressable, StyleSheet, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import Button, {
  BUTTON_SIZES,
  BUTTON_STYLES,
} from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import InlineSelect from "@/components/ui/InlineSelect";
import { colors, fontVariants, typography } from "@/theme";

// `CARD` (padrão): cartão na página, com um `InlineSelect` por campo. `SHEET`:
// folha que sobe do rodapé, com "x", as opções de cada campo em chips, "Ver N"
// em largura total e "Limpar" como link, como nos frames de cargo (CARG 07.04).
export const FILTER_PANEL_PRESENTATIONS = Object.freeze({
  CARD: "card",
  SHEET: "sheet",
});

/**
 * Cartão de filtros: um `InlineSelect` por campo, com limpar e aplicar. `values`
 * é o rascunho; a lista só muda em `onApply`.
 *
 * @param {React.ReactNode} [leading] filtros de outro tipo antes dos seletores.
 * @param {React.ReactNode} [children] filtros de outro tipo depois dos
 *   seletores, antes dos botões.
 * @param {string} [clearButtonStyle] estilo do botão de limpar, como
 *   `BUTTON_STYLES.OUTLINE`.
 * @param {boolean} [fillApply] o botão de aplicar ocupa o espaço que sobra e o
 *   de limpar fica do tamanho do texto, como no PROP 01.1 revisado.
 * @param {boolean} [applyDisabled] bloqueia o botão de aplicar enquanto o
 *   rascunho tem erro, como o período inválido do ARQ 01.9.
 * @param {"card" | "sheet"} [presentation] `FILTER_PANEL_PRESENTATIONS`.
 * @param {boolean} [visible] só na folha: se ela está aberta.
 * @param {() => void} [onClose] só na folha: "x", toque fora e voltar do
 *   Android; o rascunho não é aplicado.
 */
export default function FilterPanel({
  title = "Filtrar",
  fields = [],
  values = {},
  onChange,
  onClear,
  onApply,
  clearLabel = "Limpar",
  applyLabel = "Aplicar filtros",
  leading,
  children,
  clearButtonStyle = BUTTON_STYLES.CLEAR,
  fillApply = false,
  applyDisabled = false,
  presentation = FILTER_PANEL_PRESENTATIONS.CARD,
  visible = true,
  onClose,
  style,
}) {
  if (presentation === FILTER_PANEL_PRESENTATIONS.SHEET) {
    return (
      <FilterSheet
        applyDisabled={applyDisabled}
        applyLabel={applyLabel}
        clearLabel={clearLabel}
        fields={fields}
        leading={leading}
        onApply={onApply}
        onChange={onChange}
        onClear={onClear}
        onClose={onClose}
        title={title}
        values={values}
        visible={visible}
      >
        {children}
      </FilterSheet>
    );
  }

  return (
    <FilterCard
      applyDisabled={applyDisabled}
      applyLabel={applyLabel}
      clearButtonStyle={clearButtonStyle}
      clearLabel={clearLabel}
      fields={fields}
      fillApply={fillApply}
      leading={leading}
      onApply={onApply}
      onChange={onChange}
      onClear={onClear}
      style={style}
      title={title}
      values={values}
    >
      {children}
    </FilterCard>
  );
}

function FilterCard({
  title,
  fields,
  values,
  onChange,
  onClear,
  onApply,
  clearLabel,
  applyLabel,
  leading,
  children,
  clearButtonStyle,
  fillApply,
  applyDisabled,
  style,
}) {
  // Um seletor por vez: abrir um fecha o anterior, para que a lista expandida
  // não empurre os campos seguintes para fora da vista.
  const [openField, setOpenField] = useState(null);

  return (
    <View style={[styles.container, style]}>
      <Text style={styles.title}>{title}</Text>

      {leading}

      {fields.map((field) => (
        <InlineSelect
          isOpen={openField === field.key}
          key={field.key}
          label={field.label}
          onChange={(value) => onChange?.(field.key, value)}
          onOpenChange={(isOpen) => setOpenField(isOpen ? field.key : null)}
          options={field.options}
          placeholder={field.placeholder}
          hint={field.hint}
          value={values[field.key]}
        />
      ))}

      {children}

      <View style={styles.actions}>
        <Button
          buttonStyle={clearButtonStyle}
          label={clearLabel}
          onPress={onClear}
          size={BUTTON_SIZES.MEDIUM}
          style={fillApply ? styles.clearButtonFit : styles.actionButton}
        />
        <Button
          disabled={applyDisabled}
          label={applyLabel}
          onPress={onApply}
          size={BUTTON_SIZES.MEDIUM}
          style={fillApply ? styles.applyButtonFill : styles.actionButton}
        />
      </View>
    </View>
  );
}

/** A folha do CARG 07.04: cada campo vira uma linha de chips de escolha única. */
function FilterSheet({
  visible,
  title,
  fields,
  values,
  onChange,
  onClear,
  onApply,
  onClose,
  clearLabel,
  applyLabel,
  applyDisabled,
  leading,
  children,
}) {
  const insets = useSafeAreaInsets();

  return (
    <Modal
      animationType="fade"
      onRequestClose={onClose}
      statusBarTranslucent
      transparent
      visible={visible}
    >
      <Pressable accessibilityLabel="Fechar filtros" onPress={onClose} style={sheetStyles.overlay}>
        {/* O toque dentro da folha não pode fechar o modal junto com o de fora. */}
        <Pressable
          onPress={() => {}}
          style={[sheetStyles.sheet, { paddingBottom: Math.max(insets.bottom, 24) + 8 }]}
        >
          <View style={sheetStyles.handle} />
          <Text accessibilityRole="header" style={sheetStyles.title}>
            {title}
          </Text>
          {/* CARG 07.04: "x" de 20 numa área de 44, no canto, na altura do título. */}
          <Pressable
            accessibilityLabel="Fechar"
            accessibilityRole="button"
            onPress={onClose}
            style={({ pressed }) => [sheetStyles.close, pressed && sheetStyles.pressed]}
          >
            <Icon color={colors.palette.grey[900]} name="x" size={20} />
          </Pressable>

          {leading}

          {fields.map((field) => (
            <View key={field.key} style={sheetStyles.field}>
              <Text style={sheetStyles.fieldLabel}>{field.label.toUpperCase()}</Text>
              <View accessibilityLabel={field.label} accessibilityRole="radiogroup" style={sheetStyles.options}>
                {field.options.map((option) => {
                  const isSelected = values[field.key] === option.value;

                  return (
                    <Pressable
                      accessibilityLabel={option.label}
                      accessibilityRole="radio"
                      accessibilityState={{ checked: isSelected }}
                      key={String(option.value)}
                      onPress={() => onChange?.(field.key, option.value)}
                      style={({ pressed }) => [
                        sheetStyles.option,
                        isSelected && sheetStyles.optionSelected,
                        pressed && sheetStyles.pressed,
                      ]}
                    >
                      {isSelected ? (
                        <Icon color={colors.brand.primary} name="check" size={16} />
                      ) : null}
                      <Text style={[sheetStyles.optionText, isSelected && sheetStyles.optionTextSelected]}>
                        {option.label}
                      </Text>
                    </Pressable>
                  );
                })}
              </View>
            </View>
          ))}

          {children}

          <Button
            disabled={applyDisabled}
            label={applyLabel}
            onPress={onApply}
            size={BUTTON_SIZES.LARGE}
            style={sheetStyles.apply}
            textStyle={sheetStyles.applyText}
          />
          <Pressable
            accessibilityRole="button"
            hitSlop={4}
            onPress={onClear}
            style={({ pressed }) => [sheetStyles.clear, pressed && sheetStyles.pressed]}
          >
            <Text style={sheetStyles.clearText}>{clearLabel}</Text>
          </Pressable>
        </Pressable>
      </Pressable>
    </Modal>
  );
}

const styles = StyleSheet.create({
  // Painel do PROP 01.1.
  container: {
    padding: 16,
    gap: 16,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
    shadowColor: "#000000",
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.04,
    shadowRadius: 6,
    elevation: 1,
  },
  title: {
    ...typography.h6,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[900],
  },
  actions: {
    paddingTop: 2,
    flexDirection: "row",
    justifyContent: "flex-end",
    gap: 8,
  },
  actionButton: { width: 148, maxWidth: "48%" },
  clearButtonFit: { alignSelf: "auto", paddingHorizontal: 12, borderRadius: 8 },
  applyButtonFill: { flex: 1, alignSelf: "auto", borderRadius: 8 },
});

const sheetStyles = StyleSheet.create({
  overlay: {
    flex: 1,
    justifyContent: "flex-end",
    backgroundColor: colors.overlay.modal,
  },
  // No computador, a folha fica na largura da coluna de conteúdo.
  sheet: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 10,
    gap: 12,
    borderTopLeftRadius: 24,
    borderTopRightRadius: 24,
    backgroundColor: colors.surface.default,
  },
  handle: {
    width: 40,
    height: 4,
    borderRadius: 2,
    alignSelf: "center",
    backgroundColor: colors.palette.grey[300],
  },
  // CARG 07.04: o título fica numa caixa 20 mais estreita de cada lado,
  // deixando lugar para o "x".
  title: {
    ...fontVariants.inter.bold,
    alignSelf: "stretch",
    paddingHorizontal: 20,
    fontSize: 18,
    lineHeight: 26,
    color: colors.palette.grey[900],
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
  field: { alignSelf: "stretch", gap: 6 },
  fieldLabel: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  options: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  // Chips de 45 em pílula; o escolhido fica lavanda, com borda roxa e "✓".
  option: {
    padding: 12,
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 999,
    backgroundColor: colors.surface.default,
  },
  optionSelected: {
    borderColor: colors.brand.primary,
    backgroundColor: colors.palette.primary[50],
  },
  optionText: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  optionTextSelected: { color: colors.brand.primary },
  apply: { width: "100%", borderRadius: 12 },
  applyText: { ...fontVariants.inter.semiBold, fontSize: 16, lineHeight: 20 },
  // "Limpar": botão de texto da largura da folha, com 48 de altura.
  clear: {
    alignSelf: "stretch",
    alignItems: "center",
    paddingVertical: 14,
    borderRadius: 12,
  },
  clearText: {
    ...fontVariants.inter.semiBold,
    fontSize: 16,
    lineHeight: 20,
    color: colors.brand.primary,
  },
  pressed: { opacity: 0.72 },
});
