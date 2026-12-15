import { StyleSheet, Text, View } from "react-native";
import { colors, fontVariants } from "@/theme";

/**
 * Cartão de linhas "rótulo — valor", como "Informações" da pré-visualização
 * (ARQ 01.23 a 01.25 e 01.27).
 *
 * @param {{ label: string, value: string }[]} rows
 */
export default function FileInfoCard({ title, rows }) {
  return (
    <View style={styles.card}>
      <Text accessibilityRole="header" style={styles.title}>{title}</Text>
      <View style={styles.rows}>
        {rows.map((row) => (
          <View key={row.label} style={styles.row}>
            <Text style={styles.label}>{row.label}</Text>
            <Text style={styles.value}>{row.value}</Text>
          </View>
        ))}
      </View>
    </View>
  );
}

const text = { fontSize: 13, lineHeight: 19 };

const styles = StyleSheet.create({
  card: {
    padding: 16,
    gap: 12,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  title: {
    ...fontVariants.inter.bold,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  rows: { gap: 8 },
  row: {
    flexDirection: "row",
    alignItems: "flex-start",
    justifyContent: "space-between",
    gap: 16,
  },
  label: { ...fontVariants.inter.regular, ...text, color: colors.palette.grey[500] },
  value: {
    ...fontVariants.inter.semiBold,
    ...text,
    flex: 1,
    textAlign: "right",
    color: colors.palette.grey[900],
  },
});
