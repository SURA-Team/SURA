import { StyleSheet, Text, View } from "react-native";
import { colors, fontVariants } from "@/theme";

/**
 * Caixa lilás com o nome do dado de um lado e o valor do outro, na revisão e na
 * conclusão do cadastro de setor (SET 06.24 e 06.25).
 *
 * @param {[string, string][]} rows linhas, como as de `describeSectorReview`.
 */
export default function SectorSummary({ rows }) {
  return (
    <View style={styles.box}>
      {rows.map(([label, value]) => (
        <View accessibilityLabel={`${label}: ${value}`} accessible key={label} style={styles.row}>
          <Text style={styles.label}>{label}</Text>
          <Text style={styles.value}>{value}</Text>
        </View>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  box: {
    alignSelf: "stretch",
    gap: 8,
    paddingHorizontal: 14,
    paddingVertical: 12,
    borderRadius: 12,
    backgroundColor: colors.palette.primary[50],
  },
  row: { flexDirection: "row", alignItems: "flex-start", gap: 12 },
  label: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  value: {
    ...fontVariants.inter.semiBold,
    flex: 1,
    fontSize: 13,
    lineHeight: 19,
    textAlign: "right",
    color: colors.palette.grey[900],
  },
});
