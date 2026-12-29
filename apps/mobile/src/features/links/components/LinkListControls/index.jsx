import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import SortControl from "@/components/ui/SortControl";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import { colors, fontVariants } from "@/theme";

// Cabeçalho e rodapé das listas de Setores e de Cargos de Vínculos (VINC 08.23
// e 08.44): o total com o controle "Ordenar" e o "Mostrando X de Y" com
// "Mostrar mais N".

/** Plural simples dos rótulos da lista: "1 setor", "24 setores". */
function countText(count, [singular, plural]) {
  return `${count} ${count === 1 ? singular : plural}`;
}

/**
 * "24 setores" e o controle "Ordenar".
 *
 * @param {[string, string]} itemLabels singular e plural, como ["setor", "setores"].
 */
export function LinkListHeader({ total, itemLabels, sort, onSortChange }) {
  return (
    <View style={styles.header}>
      <Text style={styles.total}>{countText(total, itemLabels)}</Text>
      <SortControl onChange={onSortChange} sort={sort} />
    </View>
  );
}

/**
 * "Mostrando 6 de 24 setores" e "Mostrar mais 6". Se a carga seguinte falha,
 * as já carregadas ficam, com o erro de carregamento e "Tentar novamente".
 */
export function LinkLoadMore({
  loaded,
  total,
  itemLabels,
  entity,
  hasMore,
  nextCount,
  loadingMore,
  failed,
  onLoadMore,
}) {
  return (
    <View style={styles.footer}>
      <Text style={styles.summary}>{`Mostrando ${loaded} de ${countText(total, itemLabels)}`}</Text>
      {failed ? (
        <StateCard
          action={{ label: "Tentar novamente", onPress: onLoadMore }}
          description="Confira sua internet e tente novamente."
          icon="alert-circle"
          title={`Não foi possível carregar ${entity}`}
          tone={STATE_CARD_TONES.WARNING}
        />
      ) : hasMore ? (
        <Button
          buttonStyle={BUTTON_STYLES.OUTLINE}
          label={`Mostrar mais ${nextCount}`}
          loading={loadingMore}
          onPress={onLoadMore}
          size={BUTTON_SIZES.LARGE}
        />
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  header: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 12 },
  total: {
    ...fontVariants.inter.semiBold,
    flexShrink: 1,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[900],
  },
  footer: { gap: 10 },
  summary: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    textAlign: "center",
    color: colors.palette.grey[500],
  },
});
