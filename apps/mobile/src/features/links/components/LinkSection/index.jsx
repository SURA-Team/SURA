import { StyleSheet, Text, View } from "react-native";
import { colors, fontVariants } from "@/theme";

/**
 * Bloco das telas de seleção de Vínculos (VINC 03.2, 04.2 e 05.2 da página
 * REVIEW TELAS): fundo branco, borda #E0DED6, raio 16, 16 de respiro e 10
 * entre os elementos; título de 18 px e descrição de 12 px.
 *
 * @param {React.ReactNode} [headerRight] ação à direita do título.
 */
export default function LinkSection({ title, description, headerRight, children, style }) {
  return (
    <View style={[styles.section, style]}>
      {title || headerRight ? (
        <View style={styles.header}>
          <View style={styles.headerTexts}>
            {title ? (
              <Text accessibilityRole="header" style={styles.title}>
                {title}
              </Text>
            ) : null}
            {description ? <Text style={styles.description}>{description}</Text> : null}
          </View>
          {headerRight}
        </View>
      ) : null}
      {children}
    </View>
  );
}

const styles = StyleSheet.create({
  section: {
    gap: 10,
    padding: 16,
    borderWidth: 1,
    borderColor: colors.wireframe.cardBorderWarm,
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  header: { flexDirection: "row", alignItems: "flex-start", justifyContent: "space-between", gap: 12 },
  headerTexts: { flex: 1, gap: 10 },
  title: {
    fontSize: 18,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[800],
  },
  description: {
    fontSize: 12,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
});
