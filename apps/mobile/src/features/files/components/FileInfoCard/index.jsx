import { StyleSheet, Text, View } from "react-native";
import { colors, fontVariants, shadows, typography } from "@/theme";

/**
 * Bloco de linhas "rótulo — valor", como "Informações" da pré-visualização e
 * o resumo do resultado do envio.
 *
 * @param {{ label: string, value: string }[]} rows
 * @param {boolean} [tinted] fundo lilás, como no resumo do resultado.
 */
export default function FileInfoCard({ title, rows, tinted = false, style }) {
  return (
    <View style={[styles.card, tinted && styles.tinted, style]}>
      {title ? <Text style={styles.title}>{title}</Text> : null}
      {rows.map((row) => (
        <View key={row.label} style={styles.row}>
          <Text style={styles.label}>{row.label}</Text>
          <Text style={styles.value}>{row.value}</Text>
        </View>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    padding: 16,
    gap: 10,
    borderRadius: 17,
    borderWidth: 1,
    borderColor: colors.border.default,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  tinted: {
    borderColor: colors.border.lavenderStrong,
    backgroundColor: colors.surface.tintSoft,
    shadowOpacity: 0,
    elevation: 0,
  },
  title: { ...typography.h6, ...fontVariants.inter.bold, color: colors.text.primary },
  row: {
    flexDirection: "row",
    alignItems: "flex-start",
    justifyContent: "space-between",
    gap: 16,
  },
  label: { ...typography.p, ...fontVariants.inter.regular, color: colors.text.subtle },
  value: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    flexShrink: 1,
    color: colors.text.primary,
    textAlign: "right",
  },
});
