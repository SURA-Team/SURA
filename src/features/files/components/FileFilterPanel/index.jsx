import { useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import InlineSelect from "@/components/ui/InlineSelect";
import TextField from "@/components/ui/TextField";
import {
  CONTENT_TYPE_FILTER_OPTIONS,
  maskDate,
} from "@/features/files/file-list-model";
import { colors, fontVariants, shadows, typography } from "@/theme";

/**
 * Painel "Filtrar arquivos" (ARQ 01.1): tipo, responsável pelo envio e data de
 * envio. `values` é o rascunho; a lista só muda em `onApply`.
 *
 * Tem campos de data, que o `FilterPanel` genérico não comporta, por isso
 * monta o mesmo cartão com os mesmos componentes.
 *
 * @param {{ uploadedFrom?: string, uploadedTo?: string }} [errors] mensagens
 *   das datas recusadas (ARQ 01.9).
 */
export default function FileFilterPanel({
  values,
  uploaderOptions = [],
  errors = {},
  onChange,
  onClear,
  onApply,
}) {
  // Um seletor aberto por vez, como no `FilterPanel`.
  const [openField, setOpenField] = useState(null);

  function selectProps(key) {
    return {
      isOpen: openField === key,
      onChange: (value) => onChange(key, value),
      onOpenChange: (isOpen) => setOpenField(isOpen ? key : null),
      value: values[key],
    };
  }

  return (
    <View style={styles.container}>
      <Text style={styles.title}>Filtrar arquivos</Text>

      <InlineSelect
        {...selectProps("contentType")}
        label="Tipo de arquivo"
        options={CONTENT_TYPE_FILTER_OPTIONS}
        placeholder="Todos os tipos"
      />
      <InlineSelect
        {...selectProps("uploadedById")}
        label="Responsável pelo envio"
        options={[{ label: "Todos os responsáveis", value: "" }, ...uploaderOptions]}
        placeholder="Todos os responsáveis"
      />

      <View style={styles.dateGroup}>
        <Text style={styles.groupLabel}>Data de envio</Text>
        <View style={styles.dateRow}>
          <TextField
            error={errors.uploadedFrom}
            keyboardType="number-pad"
            label="De"
            maxLength={10}
            onChangeText={(text) => onChange("uploadedFrom", maskDate(text))}
            placeholder="dd/mm/aaaa"
            style={styles.dateField}
            value={values.uploadedFrom}
          />
          <TextField
            error={errors.uploadedTo}
            keyboardType="number-pad"
            label="Até"
            maxLength={10}
            onChangeText={(text) => onChange("uploadedTo", maskDate(text))}
            placeholder="dd/mm/aaaa"
            style={styles.dateField}
            value={values.uploadedTo}
          />
        </View>
      </View>

      <View style={styles.actions}>
        <Button
          buttonStyle={BUTTON_STYLES.CLEAR}
          label="Limpar"
          onPress={onClear}
          size={BUTTON_SIZES.MEDIUM}
          style={styles.actionButton}
        />
        <Button
          label="Aplicar filtros"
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
  title: { ...typography.h6, ...fontVariants.inter.bold, color: colors.text.primary },
  dateGroup: { gap: 8 },
  groupLabel: {
    ...typography.small,
    ...fontVariants.inter.semiBold,
    color: colors.text.secondary,
    textTransform: "uppercase",
    letterSpacing: 0.6,
  },
  dateRow: { flexDirection: "row", alignItems: "flex-start", gap: 12 },
  dateField: { flex: 1 },
  actions: {
    paddingTop: 2,
    flexDirection: "row",
    justifyContent: "flex-end",
    gap: 8,
  },
  actionButton: { width: 148, maxWidth: "48%" },
});
