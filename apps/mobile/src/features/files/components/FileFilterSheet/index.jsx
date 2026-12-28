import { Pressable, StyleSheet, Text, View, useWindowDimensions } from "react-native";
import BottomSheet from "@/components/ui/BottomSheet";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import SelectField from "@/components/ui/SelectField";
import TextField, {
  FIELD_APPEARANCES,
  FieldLabel,
  frameFieldStyles,
} from "@/components/ui/TextField";
import {
  CONTENT_TYPE_CHIP_OPTIONS,
  contentTypeFromChipKey,
  formatClearFiltersLabel,
  formatPreviewLabel,
  maskDate,
} from "@/features/files/file-list-model";
import { colors, fontVariants } from "@/theme";

const TEXTS = Object.freeze({
  title: "Filtrar arquivos",
  contentType: "Tipo de arquivo",
  allContentTypes: "Todos os tipos",
  uploader: "Responsável pelo envio",
  allUploaders: "Todos os responsáveis",
  uploaderHint: "Aparecem só as pessoas que enviaram arquivos que você pode ver.",
  from: "De",
  to: "Até",
  datePlaceholder: "dd/mm/aaaa",
});

const CONTENT_TYPE_OPTIONS = CONTENT_TYPE_CHIP_OPTIONS.map((option) => {
  const value = contentTypeFromChipKey(option.key);
  return { value, label: value ? option.label : TEXTS.allContentTypes };
});

// Largura do campo de data: o ícone, os espaços e a borda, e "dd/mm/aaaa" em letra 16.
const DATE_FIELD_CHROME = 58;
const DATE_TEXT_WIDTH = 95;

/**
 * Folha "Filtrar arquivos" (ARQ 01.33): tipo de arquivo, responsável pelo envio
 * (FR-020) e data de envio. `values` é o rascunho; a lista só muda em `onApply`.
 *
 * @param {{ value: string, label: string }[]} [uploaderOptions] quem enviou
 *   arquivos que a pessoa pode ver, já em ordem alfabética.
 * @param {number | null} [previewTotal] arquivos que a lista terá com o
 *   rascunho, para "Ver N arquivos".
 * @param {{ uploadedFrom?: string, uploadedTo?: string }} [errors] mensagens
 *   das datas recusadas.
 * @param {boolean} [applyDisabled] o rascunho tem um período inválido.
 */
export default function FileFilterSheet({
  visible,
  values,
  uploaderOptions = [],
  previewTotal = null,
  errors = {},
  applyDisabled = false,
  onChange,
  onClear,
  onApply,
  onClose,
}) {
  return (
    <BottomSheet
      footer={
        <>
          <Button
            disabled={applyDisabled}
            label={formatPreviewLabel(previewTotal)}
            onPress={onApply}
            size={BUTTON_SIZES.LARGE}
          />
          <Button
            buttonStyle={BUTTON_STYLES.CLEAR}
            label={formatClearFiltersLabel(values)}
            onPress={onClear}
            size={BUTTON_SIZES.LARGE}
          />
        </>
      }
      onClose={onClose}
      title={TEXTS.title}
      visible={visible}
    >
      <SelectField
        appearance={FIELD_APPEARANCES.FRAME}
        label={TEXTS.contentType}
        onChange={(value) => onChange("contentType", value)}
        options={CONTENT_TYPE_OPTIONS}
        placeholder={TEXTS.allContentTypes}
        value={values.contentType ?? ""}
      />

      <View style={styles.group}>
        <UploaderRadioList
          label={TEXTS.uploader}
          onChange={(value) => onChange("uploadedById", value)}
          options={[{ value: "", label: TEXTS.allUploaders }, ...uploaderOptions]}
          value={values.uploadedById ?? ""}
        />
        <Text style={styles.hint}>{TEXTS.uploaderHint}</Text>
      </View>

      <View style={styles.dateRow}>
        <DateField
          error={errors.uploadedFrom}
          label={TEXTS.from}
          onChangeText={(text) => onChange("uploadedFrom", maskDate(text))}
          value={values.uploadedFrom}
        />
        <DateField
          error={errors.uploadedTo}
          label={TEXTS.to}
          onChangeText={(text) => onChange("uploadedTo", maskDate(text))}
          value={values.uploadedTo}
        />
      </View>
    </BottomSheet>
  );
}

/** "Responsável pelo envio" como lista de escolha única (ARQ 01.33). */
function UploaderRadioList({ label, options, value, onChange }) {
  return (
    <View accessibilityLabel={label} accessibilityRole="radiogroup" style={styles.group}>
      <FieldLabel label={label} style={frameFieldStyles.label} />
      <View style={styles.radioCard}>
        {options.map((option, index) => {
          const isSelected = option.value === value;
          return (
            <Pressable
              accessibilityLabel={option.label}
              accessibilityRole="radio"
              accessibilityState={{ checked: isSelected }}
              key={option.value || "todos"}
              onPress={() => onChange(option.value)}
              style={({ pressed }) => [
                styles.radioRow,
                index > 0 && styles.radioDivider,
                pressed && styles.pressed,
              ]}
            >
              <Text
                numberOfLines={1}
                style={[styles.radioLabel, isSelected && styles.radioLabelSelected]}
              >
                {option.label}
              </Text>
              <View style={[styles.radio, isSelected && styles.radioSelected]}>
                {isSelected ? <View style={styles.radioDot} /> : null}
              </View>
            </Pressable>
          );
        })}
      </View>
    </View>
  );
}

/**
 * Campo de data com o calendário à esquerda (ARQ 01.33). "De" e "Até" ficam lado a
 * lado enquanto a data cabe inteira; numa tela estreita ou com a letra do sistema
 * maior, um abaixo do outro.
 */
function DateField({ label, value, error, onChangeText }) {
  const { fontScale } = useWindowDimensions();

  return (
    <TextField
      appearance={FIELD_APPEARANCES.FRAME}
      error={error}
      iconLeft="calendar"
      keyboardType="number-pad"
      label={label}
      maxLength={10}
      onChangeText={onChangeText}
      placeholder={TEXTS.datePlaceholder}
      style={[styles.dateField, { flexBasis: DATE_FIELD_CHROME + DATE_TEXT_WIDTH * fontScale }]}
      value={value}
    />
  );
}

const styles = StyleSheet.create({
  group: { gap: 6 },
  hint: frameFieldStyles.hintText,
  radioCard: {
    paddingHorizontal: 16,
    paddingVertical: 4,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  // Linha de 47: 12 em cima e embaixo do texto.
  radioRow: {
    paddingVertical: 12,
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
  },
  radioDivider: { borderTopWidth: 1, borderTopColor: colors.palette.grey[200] },
  radioLabel: {
    ...fontVariants.inter.regular,
    flex: 1,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  radioLabelSelected: { ...fontVariants.inter.semiBold },
  radio: {
    width: 22,
    height: 22,
    alignItems: "center",
    justifyContent: "center",
    borderWidth: 2,
    borderRadius: 11,
    borderColor: colors.palette.grey[400],
  },
  radioSelected: { borderColor: colors.brand.primary },
  radioDot: { width: 10, height: 10, borderRadius: 5, backgroundColor: colors.brand.primary },
  dateRow: {
    flexDirection: "row",
    flexWrap: "wrap",
    alignItems: "flex-start",
    columnGap: 10,
    rowGap: 12,
  },
  dateField: { flexGrow: 1, flexShrink: 1 },
  pressed: { opacity: 0.7 },
});
