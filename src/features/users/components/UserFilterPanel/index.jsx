import { StyleSheet, Text, View } from "react-native";
import ChipGroup from "@/components/ui/ChipGroup";
import FilterPanel from "@/components/ui/FilterPanel";
import TextField from "@/components/ui/TextField";
import { STATUS_FILTER_OPTIONS } from "@/features/users/user-presentation";
import { maskDate } from "@/features/users/invitation-form-model";
import { colors, fontVariants, typography } from "@/theme";

const withAll = (label, items = []) => [
  { label, value: "" },
  ...items.map((item) => ({ label: item.name, value: item.id })),
];

/**
 * "Filtrar usuários" (USR 01.1 e USR 01.7) sobre o `FilterPanel`, com a
 * situação em chips antes dos seletores e o período de cadastro depois deles.
 * `values` é o rascunho; a lista só muda em `onApply`. As datas ficam como
 * digitadas (`dd/mm/aaaa`).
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
  const fields = [
    ["sectorId", "Setor", withAll("Todos os setores", options?.sectors)],
    ["jobTitleId", "Cargo", withAll("Todos os cargos", options?.jobTitles)],
    ["propertyId", "Propriedade", withAll("Todas as propriedades", options?.properties)],
  ].map(([key, label, items]) => ({ key, label, options: items, placeholder: items[0].label }));

  return (
    <FilterPanel
      fields={fields}
      leading={
        <ChipGroup
          label="Status"
          onChange={(key) => onChange("statusKey", key)}
          options={STATUS_FILTER_OPTIONS}
          value={values.statusKey}
        />
      }
      onApply={onApply}
      onChange={onChange}
      onClear={onClear}
      title="Filtrar usuários"
      values={values}
    >
      <View style={styles.dates}>
        <Text style={styles.label}>Data de cadastro</Text>
        <View style={styles.dateRow}>
          {[
            ["createdFrom", "De"],
            ["createdTo", "Até"],
          ].map(([key, label]) => (
            <TextField
              key={key}
              keyboardType="number-pad"
              label={label}
              maxLength={10}
              onChangeText={(text) => onChange(key, maskDate(text))}
              placeholder="dd/mm/aaaa"
              style={styles.dateField}
              value={values[key]}
            />
          ))}
        </View>
        {dateError ? (
          <Text accessibilityLiveRegion="polite" style={styles.errorText}>
            {dateError}
          </Text>
        ) : null}
      </View>
    </FilterPanel>
  );
}

const styles = StyleSheet.create({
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
});
