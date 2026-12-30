import { StyleSheet, View } from "react-native";
import Button, {
  BUTTON_SIZES,
  BUTTON_STYLES,
} from "@/components/ui/Button";
import SearchField, { SEARCH_FIELD_APPEARANCES } from "@/components/ui/SearchField";
import { colors, fontVariants, typography } from "@/theme";

// Aparência do botão "Filtros": `OUTLINE` (padrão) tem contorno roxo e fica
// preenchido com o painel aberto; `PILL` é a pílula cinza dos frames de cargo,
// preenchida de roxo só com filtro aplicado (CARG 07.01, 07.04 e 07.05). Na
// `PILL`, a busca também segue o frame: raio 12 e texto de exemplo cinza.
export const SEARCH_FILTER_APPEARANCES = Object.freeze({
  OUTLINE: "outline",
  PILL: "pill",
});

// Variante das telas de Propriedades (PROP 05.49 a 05.51), que convive com a
// aparência dos frames de cargo acima.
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
 * @param {boolean} [filterActive] há filtro aplicado; na aparência `PILL`, o
 *   botão fica preenchido.
 * @param {() => void} [onClear] mostra o "x" que apaga a busca (`SearchField`).
 * @param {boolean} [highlightOnFocus] moldura roxa na busca com foco.
 * @param {"default" | "pill"} [variant] `SEARCH_FILTER_VARIANTS`. Com a `PILL` das
 *   duas, só o texto da busca e a lupa seguem a aparência: ficam cinza (PROP 11.01).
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
  variant = SEARCH_FILTER_VARIANTS.DEFAULT,
  style,
}) {
  const isPill = appearance === SEARCH_FILTER_APPEARANCES.PILL;
  const isFilled = isPill ? filterActive : filtersVisible;
  if (variant === SEARCH_FILTER_VARIANTS.PILL) {
    return (
      <View style={[styles.container, styles.variantPillContainer, style]}>
        <SearchField
          appearance={isPill ? SEARCH_FIELD_APPEARANCES.FRAME : SEARCH_FIELD_APPEARANCES.DEFAULT}
          onChangeText={onChangeText}
          onSubmit={onSubmit}
          placeholder={placeholder}
          style={styles.variantPillSearch}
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
          style={styles.variantPillButton}
          textStyle={styles.variantPillButtonText}
        />
      </View>
    );
  }

  return (
    <View style={[styles.container, isPill && styles.containerPill, style]}>
      <SearchField
        highlightOnFocus={highlightOnFocus}
        onChangeText={onChangeText}
        onClear={onClear}
        onSubmit={onSubmit}
        appearance={isPill ? SEARCH_FIELD_APPEARANCES.FRAME : SEARCH_FIELD_APPEARANCES.DEFAULT}
        placeholder={placeholder}
        style={styles.search}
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
        // A pílula do frame tem 43 (41 cheia); a área de toque passa de 44.
        hitSlop={isPill ? 2 : undefined}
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
  // A busca ocupa o que sobra ao lado do botão.
  search: { flex: 1 },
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
  // CARG 07.01: 8 entre a busca e a pílula.
  containerPill: { gap: 8 },
  // Pílula que cresce com o texto ("Filtros (1)"): 11 em cima e embaixo, 12
  // nas laterais; 43 com a borda cinza e 41 cheia, sem borda (CARG 07.01 e
  // 07.05).
  pillButton: {
    // Sem o `center`, o `stretch` do `Button` a esticava até os 48 do campo; sem o
    // "auto", o navegador mantinha os 48 do botão grande.
    alignSelf: "center",
    width: "auto",
    height: "auto",
    minHeight: 0,
    flexShrink: 0,
    paddingHorizontal: 12,
    paddingVertical: 11,
    gap: 6,
    borderWidth: 1,
    borderRadius: 999,
  },
  pillButtonIdle: {
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  pillButtonFilled: {
    borderWidth: 0,
    backgroundColor: colors.brand.primary,
  },
  pillButtonText: { ...fontVariants.inter.medium, fontSize: 13, lineHeight: 19 },
  pillButtonTextIdle: { color: colors.palette.grey[600] },
  // Variante PILL das Propriedades (PROP 05.49 a 05.51).
  variantPillContainer: { gap: 8 },
  variantPillSearch: { flex: 1, borderRadius: 12 },
  variantPillButton: {
    // Mais baixo que o campo: sem isto, o `stretch` do `Button` o prende em cima.
    alignSelf: "center",
    height: 44,
    paddingHorizontal: 12,
    gap: 6,
    borderWidth: 1,
    borderRadius: 999,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  variantPillButtonText: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
});
