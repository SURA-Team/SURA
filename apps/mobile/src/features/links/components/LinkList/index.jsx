import { Children } from "react";
import { StyleSheet, View } from "react-native";
import { colors } from "@/theme";

/**
 * Lista de Setores e de Cargos de Vínculos num cartão só, com um divisor entre
 * as linhas (VINC 08.23 e 08.44). Cada filho é um `LinkCard` com a variante `ROW`.
 */
export default function LinkList({ children }) {
  return (
    <View style={styles.list}>
      {Children.map(children, (child, index) => (
        <View>
          {index > 0 ? <View style={styles.divider} /> : null}
          {child}
        </View>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  list: {
    paddingVertical: 4,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  divider: { height: 1, marginHorizontal: 16, backgroundColor: colors.palette.grey[200] },
});
