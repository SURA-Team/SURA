import { StyleSheet, View } from "react-native";
import Button, {
  BUTTON_SIZES,
  BUTTON_STYLES,
} from "@/components/ui/Button";
import SearchField from "@/components/ui/SearchField";
import { colors, fontVariants, typography } from "@/theme";

export const SEARCH_FILTER_VARIANTS = Object.freeze({
  // Botão roxo com contorno, que fica cheio com o painel aberto.
  DEFAULT: "default",
  // Busca com radius 12 e "Filtros" em pílula branca com borda cinza, como nos
  // frames de Propriedades (PROP 05.49 a 05.51).
  PILL: "pill",
});

/**
 * Busca com o botão de filtros ao lado. O painel (em geral o `FilterPanel`) e
 * `filtersVisible` ficam com quem usa.
 *
 * @param {"default" | "pill"} [variant] `SEARCH_FILTER_VARIANTS`.
 */
export default function SearchFilterBar({
  value = "",
  onChangeText,
  onSubmit,
  placeholder = "Buscar",
  filterLabel = "Filtros",
  filterAccessibilityLabel = "Exibir filtros",
  filtersVisible = false,
  onFilterPress,
  variant = SEARCH_FILTER_VARIANTS.DEFAULT,
  style,
}) {
  if (variant === SEARCH_FILTER_VARIANTS.PILL) {
    return (
      <View style={[styles.container, styles.pillContainer, style]}>
        <SearchField
          onChangeText={onChangeText}
          onSubmit={onSubmit}
          placeholder={placeholder}
          style={styles.pillSearch}
          value={value}
        />

        <Button
          accessibilityLabel={filterAccessibilityLabel}
          accessibilityState={{ expanded: filtersVisible }}
          buttonStyle={BUTTON_STYLES.OUTLINE}
          iconColor={colors.palette.grey[600]}
          iconLeft="filter"
          iconSize={16}
          label={filterLabel}
          onPress={onFilterPress}
          size={BUTTON_SIZES.LARGE}
          style={styles.pillButton}
          textStyle={styles.pillButtonText}
        />
      </View>
    );
  }

  return (
    <View style={[styles.container, style]}>
      <SearchField
        onChangeText={onChangeText}
        onSubmit={onSubmit}
        placeholder={placeholder}
        value={value}
      />

      <Button
        accessibilityLabel={filterAccessibilityLabel}
        accessibilityState={{ expanded: filtersVisible }}
        buttonStyle={
          filtersVisible ? BUTTON_STYLES.PRIMARY : BUTTON_STYLES.OUTLINE
        }
        iconColor={filtersVisible ? colors.text.onBrand : colors.brand.primary}
        iconLeft="filter"
        iconSize={17}
        label={filterLabel}
        onPress={onFilterPress}
        size={BUTTON_SIZES.LARGE}
        style={styles.filterButton}
        textStyle={styles.filterButtonText}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
  },
  filterButton: {
    width: 92,
    paddingHorizontal: 10,
    borderWidth: 1.25,
    borderRadius: 8,
  },
  filterButtonText: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
  },
  pillContainer: { gap: 8 },
  pillSearch: { borderRadius: 12 },
  pillButton: {
    height: 44,
    paddingHorizontal: 12,
    gap: 6,
    borderWidth: 1,
    borderRadius: 999,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  pillButtonText: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
});
