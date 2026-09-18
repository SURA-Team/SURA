import { useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import Button, {
  BUTTON_SIZES,
  BUTTON_STYLES,
} from "@/components/ui/Button";
import InlineSelect from "@/components/ui/InlineSelect";
import { colors, fontVariants, shadows, typography } from "@/theme";

/**
 * Cartão de filtros de uma listagem: um `InlineSelect` por campo, mais as ações
 * de limpar e aplicar.
 *
 * Os valores são de rascunho: quem usa guarda o que foi escolhido em `values` e
 * só filtra a lista em `onApply`.
 *
 * @param {{ key: string, label: string, placeholder: string,
 *   options: { label: string, value: unknown }[] }[]} fields campos do filtro.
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
  style,
}) {
  // Um seletor por vez: abrir um fecha o anterior, para que a lista expandida
  // não empurre os campos seguintes para fora da vista.
  const [openField, setOpenField] = useState(null);

  return (
    <View style={[styles.container, style]}>
      <Text style={styles.title}>{title}</Text>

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
  container: {
    padding: 15,
    gap: 14,
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 17,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  title: {
    ...typography.h6,
    ...fontVariants.inter.bold,
    color: colors.text.primary,
  },
  actions: {
    paddingTop: 2,
    flexDirection: "row",
    justifyContent: "flex-end",
    gap: 8,
  },
  actionButton: { width: 148, maxWidth: "48%" },
});
