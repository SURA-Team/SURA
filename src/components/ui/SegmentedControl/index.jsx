import { Pressable, StyleSheet, Text, View } from "react-native";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Alternância entre poucas visões do mesmo conteúdo — "Propriedades" e
 * "Colaboradores" de um gráfico, por exemplo.
 *
 * Serve a duas ou três opções curtas que cabem numa linha. Para mais que isso,
 * ou para rótulos longos, use `SelectField`.
 *
 * @param {{ label: string, value: unknown }[]} options opções, na ordem.
 * @param {unknown} value opção selecionada.
 * @param {(value: unknown) => void} onChange chamado com a opção tocada.
 * @param {string} [accessibilityLabel] nome do grupo para leitores de tela.
 */
export default function SegmentedControl({
  options = [],
  value,
  onChange,
  accessibilityLabel,
  style,
}) {
  return (
    <View
      accessibilityLabel={accessibilityLabel}
      accessibilityRole="tablist"
      style={[styles.container, style]}
    >
      {options.map((option) => {
        const isSelected = option.value === value;

        return (
          <Pressable
            accessibilityRole="tab"
            accessibilityState={{ selected: isSelected }}
            key={String(option.value)}
            onPress={() => {
              if (!isSelected) onChange?.(option.value);
            }}
            style={({ pressed }) => [
              styles.segment,
              isSelected && styles.segmentSelected,
              pressed && !isSelected && styles.pressed,
            ]}
          >
            <Text
              numberOfLines={1}
              style={[styles.label, isSelected && styles.labelSelected]}
            >
              {option.label}
            </Text>
          </Pressable>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    padding: 4,
    flexDirection: "row",
    gap: 4,
    borderRadius: 24,
    backgroundColor: colors.brand.deep,
  },
  segment: {
    flex: 1,
    minHeight: 38,
    paddingHorizontal: 12,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 20,
  },
  segmentSelected: { backgroundColor: colors.surface.default },
  label: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.text.onBrand,
  },
  labelSelected: { color: colors.brand.primary },
  pressed: { opacity: 0.72 },
});
