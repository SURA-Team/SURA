import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import SearchField from "@/components/ui/SearchField";
import { colors, fontVariants } from "@/theme";

/**
 * Busca e botão "Filtros" da lista de usuários (USR 15.01, 15.03 e 15.04).
 *
 * @param {string} filtersLabel "Filtros", ou "Filtros (2)" com filtros aplicados.
 * @param {boolean} hasFilters preenche o botão.
 */
export default function UserSearchBar({
  value,
  placeholder,
  onChangeText,
  onClear,
  filtersLabel,
  hasFilters,
  onFilterPress,
}) {
  const [isFocused, setIsFocused] = useState(false);
  const isHighlighted = isFocused || Boolean(value);
  const filterColor = hasFilters ? colors.text.onBrand : colors.palette.grey[600];

  return (
    <View style={styles.row}>
      <SearchField
        onBlur={() => setIsFocused(false)}
        onChangeText={onChangeText}
        onClear={onClear}
        onFocus={() => setIsFocused(true)}
        placeholder={placeholder}
        placeholderTextColor={colors.palette.grey[500]}
        style={[styles.search, isHighlighted && styles.searchHighlighted]}
        value={value}
        variant="frame"
      />
      <Pressable
        accessibilityHint="Abre os filtros da lista"
        accessibilityRole="button"
        hitSlop={4}
        onPress={onFilterPress}
        style={({ pressed }) => [
          styles.filter,
          hasFilters && styles.filterActive,
          pressed && styles.pressed,
        ]}
      >
        <Icon color={filterColor} name="filter" size={16} />
        <Text style={[styles.filterText, { color: filterColor }]}>{filtersLabel}</Text>
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: "row", alignItems: "center", gap: 10 },
  search: { flex: 1, borderRadius: 12 },
  // A borda cresce para dentro: o texto não se move.
  searchHighlighted: {
    paddingHorizontal: 13,
    borderWidth: 2,
    borderColor: colors.brand.primary,
  },
  filter: {
    minHeight: 42,
    paddingHorizontal: 12,
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 999,
    backgroundColor: colors.surface.default,
  },
  filterActive: { borderColor: colors.brand.primary, backgroundColor: colors.brand.primary },
  filterText: { ...fontVariants.inter.medium, fontSize: 13, lineHeight: 19 },
  pressed: { opacity: 0.72 },
});
