import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Chips dos filtros aplicados, cada um removível pelo ✕, e o link "Limpar
 * filtros" (ARQ 01.8).
 *
 * @param {{ key: string, label: string }[]} chips
 */
export default function AppliedFilterChips({ chips, onRemove, onClearAll }) {
  if (chips.length === 0) return null;

  return (
    <View style={styles.container}>
      {chips.map((chip) => (
        <View key={chip.key} style={styles.chip}>
          <Text style={styles.chipText}>{chip.label}</Text>
          <Pressable
            accessibilityLabel={`Remover filtro ${chip.label}`}
            accessibilityRole="button"
            hitSlop={10}
            onPress={() => onRemove(chip.key)}
            style={({ pressed }) => pressed && styles.pressed}
          >
            <Icon color={colors.brand.deep} name="close" size={14} />
          </Pressable>
        </View>
      ))}
      <Pressable
        accessibilityRole="button"
        hitSlop={8}
        onPress={onClearAll}
        style={({ pressed }) => [styles.clearAll, pressed && styles.pressed]}
      >
        <Text style={styles.clearAllText}>Limpar filtros</Text>
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flexDirection: "row",
    flexWrap: "wrap",
    alignItems: "center",
    gap: 8,
  },
  chip: {
    minHeight: 30,
    paddingLeft: 12,
    paddingRight: 10,
    borderRadius: 15,
    borderWidth: 1,
    borderColor: colors.brand.deep,
    backgroundColor: colors.surface.tint,
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
  },
  chipText: { ...typography.small, ...fontVariants.inter.medium, color: colors.brand.deep },
  clearAll: { paddingVertical: 4 },
  clearAllText: {
    ...typography.small,
    ...fontVariants.inter.semiBold,
    color: colors.brand.primary,
  },
  pressed: { opacity: 0.6 },
});
