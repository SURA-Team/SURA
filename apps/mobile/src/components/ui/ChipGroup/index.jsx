import { Pressable, StyleSheet, Text, View } from "react-native";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Escolha única em chips, para poucas opções curtas que cabem à vista.
 *
 * @param {{ key: string, label: string }[]} options opções, na ordem.
 * @param {string} value `key` da opção escolhida.
 */
export default function ChipGroup({ label, options = [], value, onChange, style }) {
  return (
    <View style={[styles.container, style]}>
      {label ? <Text style={styles.label}>{label}</Text> : null}
      <View accessibilityLabel={label} accessibilityRole="radiogroup" style={styles.chips}>
        {options.map((option) => {
          const selected = option.key === value;

          return (
            <Pressable
              accessibilityRole="radio"
              accessibilityState={{ checked: selected }}
              key={option.key}
              onPress={() => onChange?.(option.key)}
              style={({ pressed }) => [
                styles.chip,
                selected && styles.chipSelected,
                pressed && styles.pressed,
              ]}
            >
              <Text style={[styles.chipText, selected && styles.chipTextSelected]}>
                {option.label}
              </Text>
            </Pressable>
          );
        })}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 8 },
  label: {
    ...typography.label,
    ...fontVariants.inter.semiBold,
    color: colors.text.input,
  },
  chips: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  chip: {
    minHeight: 34,
    paddingHorizontal: 14,
    justifyContent: "center",
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 17,
    backgroundColor: colors.surface.default,
  },
  chipSelected: {
    borderColor: colors.brand.primary,
    backgroundColor: colors.brand.primary,
  },
  chipText: {
    ...typography.p,
    ...fontVariants.inter.medium,
    color: colors.text.input,
  },
  chipTextSelected: { color: colors.text.onBrand },
  pressed: { opacity: 0.72 },
});
