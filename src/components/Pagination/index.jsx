import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "../Icon";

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
          <Icon color="#6156D9" name="chevron-left" size={18} />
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
          <Icon color="#6156D9" name="chevron-right" size={18} />
        </Pressable>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    paddingTop: 16,
    paddingBottom: 24,
    alignItems: "center",
    gap: 12,
  },
  summary: { color: "#74778A", fontFamily: "Inter_400Regular", fontSize: 13 },
  controls: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 4,
  },
  pageButton: {
    width: 36,
    height: 36,
    borderRadius: 18,
    alignItems: "center",
    justifyContent: "center",
  },
  pageButtonSelected: { backgroundColor: "#6156D9" },
  pageText: { color: "#6156D9", fontFamily: "Inter_500Medium", fontSize: 13 },
  pageTextSelected: { color: "#FFFFFF", fontFamily: "Inter_600SemiBold" },
  arrowButton: {
    width: 34,
    height: 36,
    alignItems: "center",
    justifyContent: "center",
  },
  disabled: { opacity: 0.25 },
  pressed: { opacity: 0.65 },
});
