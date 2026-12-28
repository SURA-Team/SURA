import { StyleSheet, Text, View } from "react-native";
import { colors, fontVariants } from "@/theme";

// Larguras da primeira linha de cada cartão, como no PROP 01.5: os tamanhos
// diferentes evitam que o esqueleto pareça uma tabela vazia.
const TITLE_WIDTHS = [180, 170, 160, 150, 140];

/**
 * Carregamento de uma lista: cartões em esqueleto e o texto do que está sendo
 * carregado (PROP 01.5, SET 01.5 e CARG 01.5).
 *
 * @param {string} label texto abaixo dos cartões, como "Carregando propriedades…".
 * @param {number} [lines] linhas de cada cartão: a primeira é o título, e as
 *   demais, o texto de apoio.
 */
export default function SkeletonList({ label, count = 5, lines = 2, style }) {
  return (
    <View
      accessibilityLabel={label}
      accessibilityLiveRegion="polite"
      accessibilityRole="progressbar"
      accessibilityState={{ busy: true }}
      style={[styles.container, style]}
    >
      {Array.from({ length: count }, (_, index) => (
        <View importantForAccessibility="no-hide-descendants" key={index} style={styles.card}>
          <View style={styles.icon} />
          <View style={styles.texts}>
            <View
              style={[
                styles.lineStrong,
                { width: TITLE_WIDTHS[index % TITLE_WIDTHS.length] },
              ]}
            />
            {Array.from({ length: Math.max(lines - 1, 0) }, (_, line) => (
              <View key={line} style={styles.lineSoft} />
            ))}
          </View>
        </View>
      ))}
      {label ? <Text style={styles.label}>{label}</Text> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 16 },
  card: {
    padding: 16,
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  icon: {
    width: 40,
    height: 40,
    borderRadius: 8,
    backgroundColor: colors.wireframe.skeletonStrong,
  },
  texts: { flex: 1, gap: 8, overflow: "hidden" },
  lineStrong: {
    maxWidth: "100%",
    height: 14,
    borderRadius: 4,
    backgroundColor: colors.wireframe.skeletonStrong,
  },
  lineSoft: {
    width: 120,
    height: 12,
    borderRadius: 4,
    backgroundColor: colors.wireframe.skeletonSoft,
  },
  label: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 16,
    color: colors.palette.grey[500],
    textAlign: "center",
  },
});
