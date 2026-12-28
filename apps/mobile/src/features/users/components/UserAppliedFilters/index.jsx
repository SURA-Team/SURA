import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

/**
 * Filtros aplicados à lista de usuários, cada um com o "x", e "Limpar filtros"
 * (USR 15.03 e 15.09).
 *
 * @param {{ key: string, label: string }[]} chips de `buildUserFilterChips`.
 */
export default function UserAppliedFilters({ chips, onRemove, onClear }) {
  if (chips.length === 0) return null;

  return (
    <View style={styles.row}>
      {chips.map((chip) => (
        <View key={chip.key} style={styles.chip}>
          <Text numberOfLines={1} style={styles.label}>
            {chip.label}
          </Text>
          <Pressable
            accessibilityLabel={`Retirar ${chip.label}`}
            accessibilityRole="button"
            hitSlop={{ top: 6, bottom: 6, right: 6 }}
            onPress={() => onRemove(chip.key)}
            style={({ pressed }) => [styles.remove, pressed && styles.pressed]}
          >
            <Icon color={colors.text.onBrand} name="x" size={20} />
          </Pressable>
        </View>
      ))}
      <Pressable
        accessibilityRole="button"
        hitSlop={12}
        onPress={onClear}
        style={({ pressed }) => [styles.clear, pressed && styles.pressed]}
      >
        <Text style={styles.clearText}>Limpar filtros</Text>
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: 8 },
  chip: {
    maxWidth: "100%",
    paddingLeft: 12,
    paddingRight: 6,
    paddingVertical: 5,
    flexDirection: "row",
    alignItems: "center",
    borderRadius: 999,
    backgroundColor: colors.brand.primary,
  },
  label: {
    ...fontVariants.inter.medium,
    flexShrink: 1,
    fontSize: 13,
    lineHeight: 19,
    color: colors.text.onBrand,
  },
  remove: { width: 32, height: 32, alignItems: "center", justifyContent: "center" },
  clear: { marginLeft: "auto" },
  clearText: {
    ...fontVariants.inter.semiBold,
    fontSize: 14,
    lineHeight: 20,
    color: colors.brand.primary,
  },
  pressed: { opacity: 0.72 },
});
