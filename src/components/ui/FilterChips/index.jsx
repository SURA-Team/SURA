import { Pressable, StyleSheet, Text, View } from "react-native";
import Chip from "@/components/ui/Chip";
import { colors, fontVariants } from "@/theme";

/**
 * Filtros aplicados a uma lista, cada um com o "x" para retirá-lo, e o link
 * "Limpar filtros" (PROP 01.8, SET 01.8 e CARG 01.8).
 *
 * @param {{ key: string, label: string }[]} chips filtros aplicados.
 * @param {(key: string) => void} onRemove retira um filtro.
 * @param {() => void} onClear retira todos.
 */
export default function FilterChips({
  chips = [],
  onRemove,
  onClear,
  clearLabel = "Limpar filtros",
  style,
}) {
  if (chips.length === 0) return null;

  return (
    <View style={[styles.container, style]}>
      {chips.map((chip) => (
        <Chip
          key={chip.key}
          label={chip.label}
          onRemove={() => onRemove(chip.key)}
          removeLabel={`Remover o filtro ${chip.label}`}
        />
      ))}
      <Pressable accessibilityRole="button" hitSlop={8} onPress={onClear}>
        <Text style={styles.clear}>{clearLabel}</Text>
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
  clear: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 16,
    color: colors.brand.primary,
  },
});
