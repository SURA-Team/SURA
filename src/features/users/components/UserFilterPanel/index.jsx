import { useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import ChipGroup from "@/components/ui/ChipGroup";
import InlineSelect from "@/components/ui/InlineSelect";
import TextField from "@/components/ui/TextField";
import { STATUS_FILTER_OPTIONS } from "@/features/users/user-presentation";
import { maskDate } from "@/features/users/invitation-form-model";
import { colors, fontVariants, shadows, typography } from "@/theme";

const withAll = (label, items = []) => [
  { label, value: "" },
  ...items.map((item) => ({ label: item.name, value: item.id })),
];

/**
 * "Filtrar usuários" (USR 01.1 e USR 01.7). `values` é o rascunho; a lista só
 * muda em `onApply`. As datas ficam como digitadas (`dd/mm/aaaa`).
 *
 * @param {{ properties, sectors, jobTitles }} options opções ativas.
 * @param {string} [dateError] erro do período, abaixo dos campos de data.
 */
export default function UserFilterPanel({
  values,
  options,
  dateError,
  onChange,
  onClear,
  onApply,
}) {
  const [openField, setOpenField] = useState(null);

  const selects = [
    { key: "sectorId", label: "Setor", items: withAll("Todos os setores", options?.sectors) },
    { key: "jobTitleId", label: "Cargo", items: withAll("Todos os cargos", options?.jobTitles) },
    {
      key: "propertyId",
      label: "Propriedade",
      items: withAll("Todas as propriedades", options?.properties),
    },
  ];

  return (
    <View style={styles.container}>
      <Text style={styles.title}>Filtrar usuários</Text>

      <ChipGroup
        label="Status"
        onChange={(key) => onChange("statusKey", key)}
        options={STATUS_FILTER_OPTIONS}
        value={values.statusKey}
      />

      {selects.map((select) => (
        <InlineSelect
          isOpen={openField === select.key}
          key={select.key}
          label={select.label}
          onChange={(value) => onChange(select.key, value)}
          onOpenChange={(isOpen) => setOpenField(isOpen ? select.key : null)}
          options={select.items}
          placeholder={select.items[0].label}
          value={values[select.key]}
        />
      ))}

      <View style={styles.dates}>
        <Text style={styles.label}>Data de cadastro</Text>
        <View style={styles.dateRow}>
          <TextField
            keyboardType="number-pad"
            label="De"
            maxLength={10}
            onChangeText={(text) => onChange("createdFrom", maskDate(text))}
            placeholder="dd/mm/aaaa"
            style={styles.dateField}
            value={values.createdFrom}
          />
          <TextField
            keyboardType="number-pad"
            label="Até"
            maxLength={10}
            onChangeText={(text) => onChange("createdTo", maskDate(text))}
            placeholder="dd/mm/aaaa"
            style={styles.dateField}
            value={values.createdTo}
          />
        </View>
        {dateError ? (
          <Text accessibilityLiveRegion="polite" style={styles.errorText}>
            {dateError}
          </Text>
        ) : null}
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
  title: {
    ...typography.h6,
    ...fontVariants.inter.bold,
    color: colors.text.primary,
  },
  label: {
    ...typography.label,
    ...fontVariants.inter.semiBold,
    color: colors.text.input,
  },
  dates: { gap: 8 },
  dateRow: { flexDirection: "row", gap: 12 },
  dateField: { flex: 1 },
  errorText: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.status.dangerText,
  },
  actions: {
    paddingTop: 2,
    flexDirection: "row",
    justifyContent: "flex-end",
    gap: 8,
  },
  actionButton: { width: 148, maxWidth: "48%" },
});
