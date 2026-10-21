import { useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import Button, {
  BUTTON_SIZES,
  BUTTON_STYLES,
} from "@/components/ui/Button";
import InlineSelect from "@/components/ui/InlineSelect";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Cartão de filtros: um `InlineSelect` por campo, com limpar e aplicar. `values`
 * é o rascunho; a lista só muda em `onApply`.
 *
 * @param {React.ReactNode} [leading] filtros de outro tipo antes dos seletores.
 * @param {React.ReactNode} [children] filtros de outro tipo depois dos
 *   seletores, antes dos botões.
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
          value={values[field.key]}
        />
      ))}

      {children}

      <View style={styles.actions}>
        <Button
          buttonStyle={BUTTON_STYLES.CLEAR}
          label={clearLabel}
          onPress={onClear}
          size={BUTTON_SIZES.MEDIUM}
          style={styles.actionButton}
        />
        <Button
          label={applyLabel}
          onPress={onApply}
          size={BUTTON_SIZES.MEDIUM}
          style={styles.actionButton}
        />
      </View>
    </View>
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
});
