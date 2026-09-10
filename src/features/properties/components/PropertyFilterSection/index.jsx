import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Button, {
  BUTTON_SIZES,
  BUTTON_STYLES,
} from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, radii, shadows, spacing, typography } from "@/theme";

function FilterSelect({ field, value, onChange, isOpen, onToggle }) {
  const options = field.options ?? [];
  const selectedOption = options.find((option) => option.value === value);
  const hasValue = value !== undefined && value !== null && value !== "";

  return (
    <View style={styles.fieldContainer}>
      <Text style={styles.fieldLabel}>{field.label}</Text>
      <Pressable
        accessibilityLabel={field.label}
        accessibilityRole="button"
        accessibilityState={{ expanded: isOpen }}
        onPress={onToggle}
        style={({ pressed }) => [
          styles.select,
          isOpen && styles.selectOpen,
          pressed && styles.pressed,
        ]}
      >
        <Text
          numberOfLines={1}
          style={[styles.selectText, !hasValue && styles.placeholderText]}
        >
          {hasValue ? selectedOption?.label : field.placeholder}
        </Text>
        <Icon
          color={colors.icon.faint}
          name={isOpen ? "arrow-up" : "arrow-down"}
          size={20}
        />
      </Pressable>

      {isOpen && (
        <View style={styles.options}>
          {options.map((option) => {
            const selected = option.value === value;
            return (
              <Pressable
                accessibilityRole="button"
                accessibilityState={{ selected }}
                key={String(option.value)}
                onPress={() => {
                  onChange(option.value);
                  onToggle();
                }}
                style={({ pressed }) => [
                  styles.option,
                  selected && styles.optionSelected,
                  pressed && styles.pressed,
                ]}
              >
                <Text style={[styles.optionText, selected && styles.optionTextSelected]}>
                  {option.label}
                </Text>
              </Pressable>
            );
          })}
        </View>
      )}
    </View>
  );
}

export default function PropertyFilterSection({
  title = "Filtrar propriedades",
  fields = [],
  values = {},
  onChange,
  onClear,
  onApply,
  clearLabel = "Limpar",
  applyLabel = "Aplicar filtros",
  style,
}) {
  const [openField, setOpenField] = useState(null);

  return (
    <View style={[styles.container, style]}>
      <Text style={styles.title}>{title}</Text>

      {fields.map((field) => (
        <FilterSelect
          field={field}
          isOpen={openField === field.key}
          key={field.key}
          onChange={(value) => onChange?.(field.key, value)}
          onToggle={() =>
            setOpenField((current) => (current === field.key ? null : field.key))
          }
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
    borderRadius: radii.r17,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  title: {
    ...typography.h6,
    ...fontVariants.inter.bold,
    color: colors.text.primary,
  },
  fieldContainer: { gap: 7 },
  fieldLabel: {
    ...typography.small,
    ...fontVariants.inter.medium,
    color: colors.text.primary,
  },
  select: {
    minHeight: 46,
    paddingHorizontal: spacing.md,
    flexDirection: "row",
    alignItems: "center",
    gap: spacing.sm,
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: radii.r12,
    backgroundColor: colors.surface.default,
  },
  selectOpen: {
    borderColor: colors.brand.primaryAlt,
  },
  selectText: {
    ...typography.h6,
    ...fontVariants.inter.regular,
    minWidth: 0,
    flex: 1,
    color: colors.text.primary,
  },
  placeholderText: { color: colors.text.placeholder },
  options: {
    overflow: "hidden",
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: radii.r12,
    backgroundColor: colors.surface.default,
  },
  option: {
    minHeight: 40,
    paddingHorizontal: spacing.md,
    justifyContent: "center",
  },
  optionSelected: { backgroundColor: colors.surface.tintAlt },
  optionText: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.faint,
  },
  optionTextSelected: {
    ...fontVariants.inter.semiBold,
    color: colors.brand.primaryVivid,
  },
  actions: {
    paddingTop: 2,
    flexDirection: "row",
    justifyContent: "flex-end",
    gap: spacing.sm,
  },
  actionButton: { width: 148, maxWidth: "48%" },
  pressed: { opacity: 0.72 },
});
