import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, radii, spacing, typography } from "@/theme";

function getVisiblePages(currentPage, totalPages) {
  if (totalPages <= 4)
    return Array.from({ length: totalPages }, (_, index) => index + 1);
  const start = Math.min(Math.max(currentPage - 1, 1), totalPages - 3);
  return Array.from({ length: 4 }, (_, index) => start + index);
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

export default function Pagination({
  page,
  pageSize,
  totalItems,
  totalPages,
  onPageChange,
}) {
  const firstItem = totalItems === 0 ? 0 : (page - 1) * pageSize + 1;
  const lastItem = Math.min(page * pageSize, totalItems);
  const visiblePages = getVisiblePages(page, totalPages);

  return (
    <View style={styles.container}>
      <Text style={styles.summary}>
        Mostrando {firstItem}–{lastItem} de {totalItems} propriedades
      </Text>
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
          <Icon color={colors.brand.primaryAlt} name="chevron-left" size={18} />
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
          <Icon color={colors.brand.primaryAlt} name="chevron-right" size={18} />
        </Pressable>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    paddingTop: spacing.lg,
    paddingBottom: spacing.xxl,
    alignItems: "center",
    gap: spacing.md,
  },
  summary: { ...typography.p, ...fontVariants.inter.regular, color: colors.text.muted },
  controls: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: spacing.xs,
  },
  pageButton: {
    width: 36,
    height: 36,
    borderRadius: radii.r18,
    alignItems: "center",
    justifyContent: "center",
  },
  pageButtonSelected: { backgroundColor: colors.brand.primaryAlt },
  pageText: { ...typography.p, ...fontVariants.inter.medium, color: colors.brand.primaryAlt },
  pageTextSelected: { ...fontVariants.inter.semiBold, color: colors.text.onBrand },
  arrowButton: {
    width: 34,
    height: 36,
    alignItems: "center",
    justifyContent: "center",
  },
  disabled: { opacity: 0.25 },
  pressed: { opacity: 0.65 },
});
