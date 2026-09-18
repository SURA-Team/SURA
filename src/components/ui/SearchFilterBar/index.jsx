import { StyleSheet, View } from "react-native";
import Button, {
  BUTTON_SIZES,
  BUTTON_STYLES,
} from "@/components/ui/Button";
import SearchField from "@/components/ui/SearchField";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Busca com o botão que mostra e esconde os filtros ao lado, no topo de uma
 * listagem.
 *
 * O painel de filtros não mora aqui: quem usa decide onde renderizá-lo (em
 * geral, o `FilterPanel` logo abaixo) e controla `filtersVisible`.
 *
 * @param {string} placeholder o que é buscado, como "Buscar setor".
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
        iconColor={filtersVisible ? colors.text.onBrand : colors.brand.primaryVivid}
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
    borderRadius: 13,
  },
  filterButtonText: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
  },
});
