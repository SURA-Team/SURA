import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import FileInfoCard from "@/features/files/components/FileInfoCard";
import {
  FILE_STATUS_LABELS,
  formatFileSize,
  getContentTypeLabel,
} from "@/features/files/file-presentation";
import { describeVerification } from "@/features/files/file-upload-model";
import { colors, fontVariants, shadows, typography } from "@/theme";

const TONE_COLORS = Object.freeze({
  warning: { background: colors.status.warningBackground, color: colors.status.warningText },
  success: { background: colors.status.successBackground, color: colors.status.successText },
  danger: { background: colors.status.neutralBackground, color: colors.status.danger },
});

/**
 * Resultado da verificação depois do envio (ARQ 02.9 a 02.11). Em verificação
 * não há ação de abrir nem de baixar o arquivo.
 *
 * @param {{ name: string, contentType: string, sizeBytes: number | null }} file
 * @param {string} status situação atual, informada pelo servidor.
 * @param {boolean} [isUnconfirmed] a consulta terminou sem o servidor
 *   confirmar a liberação nem a recusa.
 */
export default function FileUploadResult({
  file,
  status,
  isUnconfirmed = false,
  onSendAnother,
  onViewFiles,
}) {
  const verification = describeVerification(status, file.name, { isUnconfirmed });
  const tone = TONE_COLORS[verification.tone];

  return (
    <View accessibilityLiveRegion="polite" style={styles.card}>
      <View style={[styles.iconCircle, { backgroundColor: tone.background }]}>
        <Icon color={tone.color} name={verification.icon} size={26} />
      </View>
      <Text accessibilityRole="header" style={styles.title}>{verification.title}</Text>
      <Text style={styles.description}>{verification.description}</Text>

      <FileInfoCard
        rows={[
          { label: "Nome", value: file.name },
          { label: "Tipo", value: getContentTypeLabel(file.contentType) },
          {
            label: "Tamanho",
            value: Number.isFinite(file.sizeBytes) ? formatFileSize(file.sizeBytes) : "—",
          },
          { label: "Situação", value: FILE_STATUS_LABELS[status] },
        ]}
        style={styles.summary}
        tinted
      />

      <View style={styles.actions}>
        <Button
          label="Enviar outro arquivo"
          onPress={onSendAnother}
          size={BUTTON_SIZES.LARGE}
          style={styles.button}
        />
        {onViewFiles ? (
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            label="Ver arquivos"
            onPress={onViewFiles}
            size={BUTTON_SIZES.LARGE}
            style={styles.button}
          />
        ) : null}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    padding: 24,
    gap: 12,
    alignItems: "center",
    borderRadius: 17,
    borderWidth: 1,
    borderColor: colors.border.default,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  iconCircle: {
    width: 64,
    height: 64,
    borderRadius: 32,
    alignItems: "center",
    justifyContent: "center",
  },
  title: { ...typography.h4, ...fontVariants.inter.bold, color: colors.text.primary },
  description: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.secondary,
    textAlign: "center",
  },
  summary: { alignSelf: "stretch", marginTop: 4 },
  actions: { alignSelf: "stretch", gap: 12, marginTop: 4 },
  button: { borderRadius: 10 },
});
