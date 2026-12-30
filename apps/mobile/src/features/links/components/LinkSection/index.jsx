import { StyleSheet, Text, View } from "react-native";
import { colors, fontVariants } from "@/theme";

/**
 * Bloco das telas de seleção de Vínculos (VINC 08.06, 08.29 e 08.50): fundo
 * branco, borda cinza, raio 16 e 16 de respiro; título de 16 px em negrito e
 * descrição de 13 px.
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
    gap: 12,
    padding: 16,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  header: { flexDirection: "row", alignItems: "flex-start", justifyContent: "space-between", gap: 12 },
  headerTexts: { flex: 1, gap: 4 },
  title: {
    fontSize: 16,
    lineHeight: 23,
    ...fontVariants.inter.bold,
    color: colors.palette.grey[900],
  },
  description: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
});
