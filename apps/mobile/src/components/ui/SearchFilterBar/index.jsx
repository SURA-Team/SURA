import { StyleSheet, View } from "react-native";
import Button, {
  BUTTON_SIZES,
  BUTTON_STYLES,
} from "@/components/ui/Button";
import SearchField from "@/components/ui/SearchField";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Busca com o botão de filtros ao lado. O painel (em geral o `FilterPanel`) e
 * `filtersVisible` ficam com quem usa.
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
  // Quem mostra "Filtros (N)" deixa o botão crescer com o texto (CARG 07.05).
  fitFilterLabel = false,
  style,
}) {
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
        style={[styles.filterButton, fitFilterLabel && styles.filterButtonFit]}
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
  // `width: undefined` não desfaz a largura fixa na web (o navegador mantinha
  // 92 px e cortava "Filtros (1)"); "auto" vale no celular e na web.
  filterButtonFit: { width: "auto", minWidth: 92, flexShrink: 0 },
  filterButtonText: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
  },
});
