import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Button, {
  BUTTON_SIZES,
  BUTTON_STYLES,
} from "../Button";
import Icon from "../Icon";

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
          color="#9AA0AE"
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
    borderColor: "#DFE1E8",
    borderRadius: 17,
    backgroundColor: "#FFFFFF",
    shadowColor: "#17122E",
    shadowOffset: { width: 0, height: 3 },
    shadowOpacity: 0.05,
    shadowRadius: 8,
    elevation: 2,
  },
  title: {
    color: "#202534",
    fontFamily: "Inter_700Bold",
    fontSize: 16,
    lineHeight: 21,
  },
  fieldContainer: { gap: 7 },
  fieldLabel: {
    color: "#202534",
    fontFamily: "Inter_500Medium",
    fontSize: 12,
  },
  select: {
    minHeight: 46,
    paddingHorizontal: 12,
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    borderWidth: 1,
    borderColor: "#DFE1E8",
    borderRadius: 12,
    backgroundColor: "#FFFFFF",
  },
  selectOpen: {
    borderColor: "#6156D9",
  },
  selectText: {
    minWidth: 0,
    flex: 1,
    color: "#202534",
    fontFamily: "Inter_400Regular",
    fontSize: 15,
  },
  placeholderText: { color: "#777B8C" },
  options: {
    overflow: "hidden",
    borderWidth: 1,
    borderColor: "#DFE1E8",
    borderRadius: 12,
    backgroundColor: "#FFFFFF",
  },
  option: {
    minHeight: 40,
    paddingHorizontal: 12,
    justifyContent: "center",
  },
  optionSelected: { backgroundColor: "#F0EFFF" },
  optionText: {
    color: "#565A6C",
    fontFamily: "Inter_400Regular",
    fontSize: 14,
  },
  optionTextSelected: {
    color: "#5147D8",
    fontFamily: "Inter_600SemiBold",
  },
  actions: {
    paddingTop: 2,
    flexDirection: "row",
    justifyContent: "flex-end",
    gap: 8,
  },
  actionButton: { width: 148, maxWidth: "48%" },
  pressed: { opacity: 0.72 },
});
