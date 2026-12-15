import { StyleSheet, Text, View } from "react-native";
import { BUTTON_STYLES } from "@/components/ui/Button";
import ChipGroup from "@/components/ui/ChipGroup";
import FilterPanel from "@/components/ui/FilterPanel";
import TextField from "@/components/ui/TextField";
import {
  CONTENT_TYPE_CHIP_OPTIONS,
  contentTypeChipKey,
  contentTypeFromChipKey,
  formatClearFiltersLabel,
  formatPreviewLabel,
  maskDate,
} from "@/features/files/file-list-model";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Painel "Filtrar arquivos" (ARQ 01.1, 01.7 e 01.9): tipo de arquivo em chips,
 * responsável pelo envio (opções e aviso do ARQ 01.33) e data de envio. `values` é o rascunho; a lista só
 * muda em `onApply`.
 *
 * @param {number | null} [previewTotal] arquivos que a lista terá com o
 *   rascunho, para "Ver N arquivos" (seção 4.4 da especificação de UX/UI).
 * @param {{ uploadedFrom?: string, uploadedTo?: string }} [errors] mensagens
 *   das datas recusadas (ARQ 01.9).
 * @param {boolean} [applyDisabled] o rascunho tem um período inválido.
 */
export default function FileFilterPanel({
  values,
  uploaderOptions = [],
  previewTotal = null,
  errors = {},
  applyDisabled = false,
  onChange,
  onClear,
  onApply,
}) {
  return (
    <FilterPanel
      applyDisabled={applyDisabled}
      applyLabel={formatPreviewLabel(previewTotal)}
      clearButtonStyle={BUTTON_STYLES.OUTLINE}
      clearLabel={formatClearFiltersLabel(values)}
      fields={[
        {
          key: "uploadedById",
          label: "Responsável pelo envio",
          options: [{ label: "Todos os responsáveis", value: "" }, ...uploaderOptions],
          placeholder: "Todos os responsáveis",
          hint: "Aparecem só as pessoas que enviaram arquivos que você pode ver.",
        },
      ]}
      fillApply
      leading={
        <ChipGroup
          label="Tipo de arquivo"
          onChange={(key) => onChange("contentType", contentTypeFromChipKey(key))}
          options={CONTENT_TYPE_CHIP_OPTIONS}
          value={contentTypeChipKey(values.contentType)}
        />
      }
      onApply={onApply}
      onChange={onChange}
      onClear={onClear}
      title="Filtrar arquivos"
      values={values}
    >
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
    </FilterPanel>
  );
}

const styles = StyleSheet.create({
  dateGroup: { gap: 8 },
  // Mesmo estilo do rótulo dos chips e dos seletores do painel.
  groupLabel: {
    ...typography.label,
    ...fontVariants.inter.semiBold,
    color: colors.text.input,
  },
  dateRow: { flexDirection: "row", alignItems: "flex-start", gap: 12 },
  dateField: { flex: 1 },
});
