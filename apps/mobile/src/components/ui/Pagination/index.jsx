import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

export function getVisiblePages(currentPage, totalPages) {
  if (totalPages <= 4)
    return Array.from({ length: totalPages }, (_, index) => index + 1);
  const start = Math.min(Math.max(currentPage - 1, 1), totalPages - 3);
  return Array.from({ length: 4 }, (_, index) => start + index);
}

/**
 * Intervalo exibido na página atual, como `[primeiro, último]`.
 *
 * Sem itens, o primeiro é zero: não existe "item 1 de 0".
 */
export function getVisibleRange({ page, pageSize, totalItems }) {
  return [
    totalItems === 0 ? 0 : (page - 1) * pageSize + 1,
    Math.min(page * pageSize, totalItems),
  ];
}

function PageButton({ page, selected, onPress }) {
  return (
    <Pressable
      accessibilityLabel={`Página ${page}`}
      accessibilityRole="button"
      accessibilityState={{ selected }}
      onPress={onPress}
      style={({ pressed }) => [
        styles.pageButton,
        selected && styles.pageButtonSelected,
        pressed && styles.pressed,
      ]}
    >
      <Text style={[styles.pageText, selected && styles.pageTextSelected]}>
        {page}
      </Text>
    </Pressable>
  );
}

/**
 * Navegação entre páginas, com o resumo do intervalo exibido.
 *
 * O resumo precisa nomear o que está sendo paginado, e só quem usa sabe disso:
 * `itemLabel` dá esse nome, e `renderSummary` substitui a frase inteira quando
 * ela precisa de outra forma.
 *
 * @param {string} [itemLabel] plural do que é listado, como "propriedades".
 * @param {(range: { firstItem: number, lastItem: number, totalItems: number })
 *   => string} [renderSummary] monta a frase do resumo por conta própria.
 */
export default function Pagination({
  page,
  pageSize,
  totalItems,
  totalPages,
  onPageChange,
  itemLabel = "itens",
  renderSummary,
}) {
  const [firstItem, lastItem] = getVisibleRange({ page, pageSize, totalItems });
  const visiblePages = getVisiblePages(page, totalPages);
  const summary = renderSummary
    ? renderSummary({ firstItem, lastItem, totalItems })
    : `Mostrando ${firstItem}–${lastItem} de ${totalItems} ${itemLabel}`;

  return (
    <View style={styles.container}>
      <Text style={styles.summary}>{summary}</Text>
      {/* Com uma página só, fica o resumo, sem os controles (PROP 01.8). */}
      {totalPages > 1 ? (
      <View style={styles.controls}>
        <Pressable
          accessibilityLabel="Página anterior"
          accessibilityRole="button"
          accessibilityState={{ disabled: page === 1 }}
          disabled={page === 1}
          hitSlop={8}
          onPress={() => onPageChange(page - 1)}
          style={({ pressed }) => [
            styles.arrowButton,
            page === 1 && styles.disabled,
            pressed && styles.pressed,
          ]}
        >
          <Icon color={colors.palette.grey[900]} name="chevron-left" size={24} />
        </Pressable>
        {visiblePages.map((pageNumber) => (
          <PageButton
            key={pageNumber}
            onPress={() => onPageChange(pageNumber)}
            page={pageNumber}
            selected={pageNumber === page}
          />
        ))}
        <Pressable
          accessibilityLabel="Próxima página"
          accessibilityRole="button"
          accessibilityState={{ disabled: page === totalPages }}
          disabled={page === totalPages}
          hitSlop={8}
          onPress={() => onPageChange(page + 1)}
          style={({ pressed }) => [
            styles.arrowButton,
            page === totalPages && styles.disabled,
            pressed && styles.pressed,
          ]}
        >
          <Icon color={colors.brand.primary} name="chevron-right" size={24} />
        </Pressable>
      </View>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  // Valores do PROP 01: itens circulares de 48, página atual em primary/900.
  container: {
    paddingBottom: 24,
    alignItems: "center",
    gap: 16,
  },
  summary: { ...typography.p, ...fontVariants.inter.regular, color: colors.palette.grey[800] },
  controls: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 8,
  },
  pageButton: {
    width: 48,
    height: 48,
    borderRadius: 24,
    alignItems: "center",
    justifyContent: "center",
  },
  pageButtonSelected: { backgroundColor: colors.brand.deep },
  pageText: { ...typography.h6, ...fontVariants.inter.regular, color: colors.palette.grey[900] },
  pageTextSelected: { color: colors.text.onBrand },
  arrowButton: {
    width: 48,
    height: 48,
    alignItems: "center",
    justifyContent: "center",
  },
  disabled: { opacity: 0.25 },
  pressed: { opacity: 0.65 },
});
