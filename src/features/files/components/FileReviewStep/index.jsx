import { StyleSheet, Text, View } from "react-native";
import FileUploadAlert from "@/features/files/components/FileUploadAlert";
import {
  formatFileSize,
  getContentTypeLabel,
} from "@/features/files/file-presentation";
import { colors, fontVariants, shadows, typography } from "@/theme";

function DetailRow({ initials, label, value }) {
  return (
    <View style={styles.detailRow}>
      <View accessibilityElementsHidden style={styles.initials}>
        <Text style={styles.initialsText}>{initials}</Text>
      </View>
      <View>
        <Text style={styles.detailLabel}>{label}</Text>
        <Text style={styles.detailValue}>{value}</Text>
      </View>
    </View>
  );
}

/**
 * Etapa "Revisão" do envio (ARQ 02.3 e 02.12). Tipo e tamanho vêm do arquivo
 * escolhido e não são editados.
 *
 * @param {boolean} [sendFailed] mostra o alerta de falha, com os dados mantidos.
 */
export default function FileReviewStep({ file, name, sendFailed }) {
  const typeLabel = getContentTypeLabel(file.contentType);
  const size = Number.isFinite(file.sizeBytes) ? formatFileSize(file.sizeBytes) : "—";

  return (
    <View style={styles.container}>
      {sendFailed ? (
        <FileUploadAlert
          description="Verifique sua conexão e tente novamente. Os dados foram mantidos."
          title="Não foi possível enviar o arquivo"
        />
      ) : null}

      <View style={styles.card}>
        <Text style={styles.fileName}>{name}</Text>
        <Text style={styles.type}>Tipo: {typeLabel}</Text>
        <View style={styles.sizeBox}>
          <Text style={styles.sizeValue}>{size}</Text>
          <Text style={styles.sizeLabel}>tamanho do arquivo</Text>
        </View>
      </View>

      <View style={styles.card}>
        <Text style={styles.title}>Detalhes do envio</Text>
        <Text style={styles.subtitle}>
          Confira as informações antes de enviar para a biblioteca da rede.
        </Text>
        <DetailRow initials="TI" label="Tipo" value={typeLabel} />
        <DetailRow initials="TA" label="Tamanho" value={size} />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 16 },
  card: {
    padding: 16,
    gap: 12,
    borderRadius: 17,
    borderWidth: 1,
    borderColor: colors.border.default,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  fileName: { ...typography.h4, ...fontVariants.inter.semiBold, color: colors.text.primary },
  type: { ...typography.p, ...fontVariants.inter.regular, color: colors.text.secondary },
  sizeBox: {
    padding: 10,
    borderRadius: 8,
    borderWidth: 1,
    borderColor: colors.border.lavenderStrong,
    backgroundColor: colors.surface.tintSoft,
  },
  sizeValue: { ...typography.h6, ...fontVariants.inter.bold, color: colors.brand.deep },
  sizeLabel: { ...typography.small, ...fontVariants.inter.regular, color: colors.text.secondary },
  title: { ...typography.h6, ...fontVariants.inter.bold, color: colors.text.primary },
  subtitle: { ...typography.small, ...fontVariants.inter.regular, color: colors.text.secondary },
  detailRow: { flexDirection: "row", alignItems: "center", gap: 12 },
  initials: {
    width: 36,
    height: 36,
    borderRadius: 18,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.surface.tint,
  },
  initialsText: { ...typography.small, ...fontVariants.inter.bold, color: colors.brand.deep },
  detailLabel: { ...typography.p, ...fontVariants.inter.bold, color: colors.text.primary },
  detailValue: { ...typography.small, ...fontVariants.inter.regular, color: colors.text.secondary },
});
