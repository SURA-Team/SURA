import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";
import {
  DEFAULT_DATE_FIELD,
  SORT_ORDERS,
  describeSort,
  formatSortCriterion,
  toggleSortCriterion,
  toggleSortOrder,
} from "./list-sort";

/**
 * A linha do total e da ordem, igual em todas as listas. O total ocupa o que sobra e, se
 * precisar, quebra em duas linhas. Com a letra grande do sistema, quando os dois não cabem
 * lado a lado, a ordem desce inteira para baixo do total.
 */
export const sortRowStyles = StyleSheet.create({
  row: {
    flexDirection: "row",
    flexWrap: "wrap",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
  },
  total: {
    ...fontVariants.inter.semiBold,
    flex: 1,
    // Cabe "propriedades", a palavra mais comprida, com a letra uma vez e meia maior.
    minWidth: 140,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[900],
  },
});

/**
 * Ordem da lista, ao lado do total (SET 06.01 e CARG 07.02): "Ordenar: Nome" ou
 * "Ordenar: Data" e a seta, para cima na ordem crescente e para baixo na
 * decrescente. Tocar no texto troca o critério; tocar na seta inverte a direção.
 *
 * Feito para a ponta direita de uma tela com margem de 16.
 *
 * @param {{ sortBy: string, sortOrder: "asc" | "desc" }} sort
 * @param {(sort: object) => void} onChange recebe a nova ordem.
 * @param {string} [dateField] campo de data do contrato da lista.
 */
export default function SortControl({ sort, onChange, dateField = DEFAULT_DATE_FIELD }) {
  const criterion = formatSortCriterion(sort);

  return (
    <View style={styles.control}>
      <Pressable
        accessibilityHint="Troca o critério entre nome e data"
        accessibilityLabel={`Ordenar por ${criterion.toLowerCase()}`}
        accessibilityRole="button"
        onPress={() => onChange(toggleSortCriterion(sort, dateField))}
        style={({ pressed }) => [styles.criterion, pressed && styles.pressed]}
      >
        <Text style={styles.text}>{`Ordenar: ${criterion}`}</Text>
      </Pressable>
      <Pressable
        accessibilityHint="Inverte a ordem da lista"
        accessibilityLabel={`Ordem: ${describeSort(sort)}`}
        accessibilityRole="button"
        onPress={() => onChange(toggleSortOrder(sort))}
        style={({ pressed }) => [styles.arrow, pressed && styles.pressed]}
      >
        <Icon
          color={colors.brand.primary}
          name={sort.sortOrder === SORT_ORDERS.ASC ? "arrow-up" : "arrow-down"}
          size={16}
        />
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  // As margens negativas tiram do desenho o respiro que serve só para a área de
  // toque: a linha ocupa os 19 do texto, e a seta encosta na margem da tela.
  // Só encolhe sozinho na linha, com a letra tão grande que nem assim ele cabe.
  control: { flexDirection: "row", flexShrink: 1, marginVertical: -13, marginRight: -16 },
  criterion: { flexShrink: 1, marginLeft: -8, paddingLeft: 8, paddingVertical: 13 },
  // 44 de largura: os 16 da margem da tela e 8 sobre o fim do texto, que fica a 4
  // da seta.
  arrow: { justifyContent: "center", marginLeft: -8, paddingLeft: 12, paddingRight: 16 },
  text: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 19,
    color: colors.brand.primary,
  },
  pressed: { opacity: 0.7 },
});
