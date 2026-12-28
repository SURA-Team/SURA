import {
  KeyboardAvoidingView,
  Modal,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import CalendarField, { CALENDAR_SIDES } from "@/components/ui/DateField";
import Icon from "@/components/ui/Icon";
import SelectField from "@/components/ui/SelectField";
import { FieldLabel, fieldStyles } from "@/components/ui/TextField";
import {
  CONTENT_TYPE_CHIP_OPTIONS,
  contentTypeFromChipKey,
  formatClearFiltersLabel,
  formatPreviewLabel,
  maskDate,
} from "@/features/files/file-list-model";
import { colors, fontVariants, typography } from "@/theme";

const TEXTS = Object.freeze({
  title: "Filtrar arquivos",
  close: "Fechar filtros",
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
  const insets = useSafeAreaInsets();

  return (
    <Modal
      animationType="fade"
      onRequestClose={onClose}
      statusBarTranslucent
      transparent
      visible={visible}
    >
      <KeyboardAvoidingView
        behavior={Platform.OS === "ios" ? "padding" : undefined}
        style={styles.overlay}
      >
        <Pressable accessibilityLabel={TEXTS.close} onPress={onClose} style={StyleSheet.absoluteFill} />
        <View style={[styles.sheet, { paddingBottom: Math.max(insets.bottom, 16) }]}>
          <View style={styles.handle} />
          <View style={styles.header}>
            <Text accessibilityRole="header" style={styles.title}>
              {TEXTS.title}
            </Text>
            <Pressable
              accessibilityLabel={TEXTS.close}
              accessibilityRole="button"
              hitSlop={8}
              onPress={onClose}
              style={({ pressed }) => pressed && styles.pressed}
            >
              <Icon color={colors.palette.grey[900]} name="x" size={20} />
            </Pressable>
          </View>

          <ScrollView
            contentContainerStyle={styles.content}
            keyboardShouldPersistTaps="handled"
            showsVerticalScrollIndicator={false}
          >
            <SelectField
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

            <Button
              disabled={applyDisabled}
              label={formatPreviewLabel(previewTotal)}
              onPress={onApply}
              size={BUTTON_SIZES.LARGE}
              style={styles.applyButton}
            />
            <Button
              buttonStyle={BUTTON_STYLES.CLEAR}
              label={formatClearFiltersLabel(values)}
              onPress={onClear}
              size={BUTTON_SIZES.LARGE}
            />
          </ScrollView>
        </View>
      </KeyboardAvoidingView>
    </Modal>
  );
}

/** "Responsável pelo envio" como lista de escolha única (ARQ 01.33). */
function UploaderRadioList({ label, options, value, onChange }) {
  return (
    <View accessibilityLabel={label} accessibilityRole="radiogroup" style={styles.group}>
      <FieldLabel label={label} />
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

/** Campo de data com o calendário à esquerda (ARQ 01.33). */
function DateField({ label, value, error, onChangeText }) {
  return (
    <CalendarField
      calendarSide={CALENDAR_SIDES.LEFT}
      error={error}
      label={label}
      onChangeText={onChangeText}
      placeholder={TEXTS.datePlaceholder}
      style={styles.dateField}
      value={value}
    />
  );
}

const styles = StyleSheet.create({
  overlay: {
    flex: 1,
    justifyContent: "flex-end",
    backgroundColor: colors.overlay.modal,
  },
  sheet: {
    maxHeight: "92%",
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
  header: {
    paddingHorizontal: 16,
    paddingBottom: 12,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
  },
  title: {
    ...typography.h6,
    ...fontVariants.inter.bold,
    flex: 1,
    color: colors.text.input,
  },
  content: { paddingHorizontal: 16, gap: 16 },
  group: { gap: 8 },
  hint: { ...fieldStyles.hintText },
  radioCard: {
    paddingHorizontal: 16,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 12,
    backgroundColor: colors.surface.default,
  },
  radioRow: {
    minHeight: 48,
    paddingVertical: 12,
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
  },
  radioDivider: { borderTopWidth: 1, borderTopColor: colors.palette.grey[200] },
  radioLabel: {
    ...typography.p,
    ...fontVariants.inter.regular,
    flex: 1,
    color: colors.palette.grey[900],
  },
  radioLabelSelected: { ...fontVariants.inter.semiBold },
  radio: {
    width: 22,
    height: 22,
    alignItems: "center",
    justifyContent: "center",
    borderWidth: 1.5,
    borderRadius: 11,
    borderColor: colors.palette.grey[400],
  },
  radioSelected: { borderColor: colors.brand.primary },
  radioDot: { width: 12, height: 12, borderRadius: 6, backgroundColor: colors.brand.primary },
  dateRow: { flexDirection: "row", alignItems: "flex-start", gap: 12 },
  dateField: { flex: 1 },
  applyButton: { borderRadius: 12 },
  pressed: { opacity: 0.7 },
});
