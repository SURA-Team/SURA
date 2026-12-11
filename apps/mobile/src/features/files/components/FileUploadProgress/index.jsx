import { StyleSheet, Text, View } from "react-native";
import ProgressBar from "@/components/ui/ProgressBar";
import { formatFileSize } from "@/features/files/file-presentation";
import { uploadTotals } from "@/features/files/file-upload-model";
import { colors, fontVariants } from "@/theme";

/**
 * Andamento do envio (ARQ 01.13 e 01.14): porcentagem inteira e bytes, sem
 * tempo restante (FR-008). Com vários arquivos, também quantos já foram.
 */
export default function FileUploadProgress({ items, style }) {
  const totals = uploadTotals(items);
  const isMultiple = items.length > 1;
  const sizes = `${formatFileSize(totals.sentBytes) || "0 bytes"} de ${formatFileSize(totals.totalBytes)}`;

  return (
    <View accessibilityLiveRegion="polite" style={[styles.card, style]}>
      <View style={styles.header}>
        <Text style={styles.title}>
          {isMultiple ? `Enviando ${items.length} arquivos…` : "Enviando arquivo…"}
        </Text>
        <Text style={styles.percent}>{`${totals.percent}%`}</Text>
      </View>
      <ProgressBar
        color={colors.brand.primary}
        max={totals.totalBytes}
        style={styles.bar}
        value={totals.sentBytes}
      />
      <Text style={styles.detail}>
        {isMultiple
          ? `${totals.sentCount} de ${items.length} enviados · ${sizes}`
          : sizes}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    padding: 16,
    gap: 8,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  header: { flexDirection: "row", justifyContent: "space-between", gap: 8 },
  title: {
    ...fontVariants.inter.semiBold,
    flex: 1,
    fontSize: 15,
    lineHeight: 22,
    color: colors.palette.grey[900],
  },
  percent: {
    ...fontVariants.inter.semiBold,
    fontSize: 15,
    lineHeight: 22,
    color: colors.brand.primary,
  },
  bar: { height: 8, borderRadius: 4, backgroundColor: colors.palette.grey[200] },
  detail: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
});
