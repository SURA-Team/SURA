import { StyleSheet, View } from "react-native";
import Button, {
  BUTTON_SIZES,
  BUTTON_STYLES,
} from "@/components/ui/Button";
import SearchField from "@/components/ui/SearchField";
import { colors, fontVariants, typography } from "@/theme";

// Aparência do botão "Filtros": `OUTLINE` (padrão) tem contorno roxo e fica
// preenchido com o painel aberto; `PILL` é a pílula cinza dos frames de cargo,
// preenchida de roxo só com filtro aplicado (CARG 07.01, 07.04 e 07.05).
export const SEARCH_FILTER_APPEARANCES = Object.freeze({
  OUTLINE: "outline",
  PILL: "pill",
});

/**
 * Busca com o botão de filtros ao lado. O painel (em geral o `FilterPanel`) e
 * `filtersVisible` ficam com quem usa.
 *
 * @param {boolean} [filterActive] há filtro aplicado; na aparência `PILL`, o
 *   botão fica preenchido.
 * @param {() => void} [onClear] mostra o "x" que apaga a busca (`SearchField`).
 * @param {boolean} [highlightOnFocus] moldura roxa na busca com foco.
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
  appearance = SEARCH_FILTER_APPEARANCES.OUTLINE,
  filterActive = false,
  onClear,
  highlightOnFocus = false,
  style,
}) {
  const isPill = appearance === SEARCH_FILTER_APPEARANCES.PILL;
  const isFilled = isPill ? filterActive : filtersVisible;

  return (
    <View style={[styles.container, style]}>
      <SearchField
        highlightOnFocus={highlightOnFocus}
        onChangeText={onChangeText}
        onClear={onClear}
        onSubmit={onSubmit}
        placeholder={placeholder}
        value={value}
      />

      <Button
        accessibilityLabel={filterAccessibilityLabel}
        accessibilityState={{ expanded: filtersVisible }}
        buttonStyle={isFilled ? BUTTON_STYLES.PRIMARY : BUTTON_STYLES.OUTLINE}
        iconColor={
          isFilled ? colors.text.onBrand : isPill ? colors.palette.grey[600] : colors.brand.primary
        }
        iconLeft="filter"
        iconSize={isPill ? 16 : 17}
        label={filterLabel}
        onPress={onFilterPress}
        size={BUTTON_SIZES.LARGE}
        style={
          isPill
            ? [styles.pillButton, isFilled ? styles.pillButtonFilled : styles.pillButtonIdle]
            : [styles.filterButton, fitFilterLabel && styles.filterButtonFit]
        }
        textStyle={
          isPill
            ? [styles.pillButtonText, !isFilled && styles.pillButtonTextIdle]
            : styles.filterButtonText
        }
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
  // Pílula de ~44 de altura que cresce com o texto ("Filtros (1)").
  pillButton: {
    width: "auto",
    height: 44,
    minHeight: 44,
    flexShrink: 0,
    paddingHorizontal: 14,
    gap: 6,
    borderWidth: 1,
    borderRadius: 22,
  },
  pillButtonIdle: {
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  pillButtonFilled: {
    borderColor: colors.brand.primary,
    backgroundColor: colors.brand.primary,
  },
  pillButtonText: { ...fontVariants.inter.medium, fontSize: 14, lineHeight: 20 },
  pillButtonTextIdle: { color: colors.palette.grey[700] },
});
