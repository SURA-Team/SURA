import { Pressable, StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import { formatFileSize } from "@/features/files/file-presentation";
import { colors, fontVariants, shadows, typography } from "@/theme";

const ACCEPTED_HINTS = [
  "JPEG, PNG, WebP e HEIC",
  "Tamanho máximo de 10 MB por arquivo",
  "Use nomes claros para facilitar a busca",
];

/**
 * Etapa "Arquivo" do envio (ARQ 02.1, 02.5 e 02.6). A recusa por tipo ou
 * tamanho aparece na área de seleção, e o colaborador escolhe outro arquivo.
 *
 * @param {{ title: string, description: string, detail: string }} [rejection]
 * @param {string} [error] mensagem sem arquivo escolhido, ou de permissão.
 */
export default function FileSelectStep({ file, rejection, error, onPick }) {
  const hasFile = Boolean(file) && !rejection;

  return (
    <View style={styles.card}>
      <View style={styles.heading}>
        <Text style={styles.title}>Selecione o arquivo</Text>
        <Text style={styles.subtitle}>
          Envie imagens JPEG, PNG, WebP ou HEIC de até 10 MB.
        </Text>
      </View>

      <Pressable
        accessibilityHint="Abre a galeria para escolher o arquivo"
        accessibilityLabel={hasFile ? `Arquivo escolhido: ${file.fileName}` : "Adicione um arquivo"}
        accessibilityRole="button"
        onPress={onPick}
        style={({ pressed }) => [
          styles.dropzone,
          rejection && styles.dropzoneRejected,
          pressed && styles.pressed,
        ]}
      >
        <Icon
          color={rejection ? colors.status.danger : colors.brand.primary}
          name={hasFile ? "file" : "upload"}
          size={24}
        />
        {rejection ? (
          <>
            <Text style={[styles.dropzoneTitle, styles.dangerText]}>{rejection.title}</Text>
            <Text style={[styles.dropzoneHint, styles.dangerText]}>{rejection.description}</Text>
          </>
        ) : hasFile ? (
          <>
            <Text numberOfLines={2} style={styles.dropzoneTitle}>{file.fileName}</Text>
            {Number.isFinite(file.sizeBytes) ? (
              <Text style={styles.dropzoneHint}>{formatFileSize(file.sizeBytes)}</Text>
            ) : null}
          </>
        ) : (
          <>
            <Text style={styles.dropzoneTitle}>Adicione um arquivo</Text>
            <Text style={styles.dropzoneHint}>Toque para selecionar um arquivo</Text>
          </>
        )}
      </Pressable>

      {rejection?.detail || error ? (
        <View accessibilityLiveRegion="polite" style={styles.errorRow}>
          <Icon color={colors.status.dangerText} name="alert-circle" size={14} />
          <Text style={styles.errorText}>{rejection?.detail ?? error}</Text>
        </View>
      ) : null}

      <Button
        buttonStyle={BUTTON_STYLES.OUTLINE}
        label={hasFile ? "Trocar arquivo" : "Selecionar arquivo"}
        onPress={onPick}
        size={BUTTON_SIZES.MEDIUM}
        style={styles.selectButton}
      />

      <View style={styles.hints}>
        <Text style={styles.hintsTitle}>Formatos aceitos</Text>
        {ACCEPTED_HINTS.map((hint) => (
          <View key={hint} style={styles.hintRow}>
            <Icon color={colors.brand.primary} name="check" size={14} />
            <Text style={styles.hintText}>{hint}</Text>
          </View>
        ))}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    padding: 16,
    gap: 16,
    borderRadius: 17,
    borderWidth: 1,
    borderColor: colors.border.default,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  heading: { gap: 4 },
  title: { ...typography.h6, ...fontVariants.inter.bold, color: colors.text.primary },
  subtitle: { ...typography.p, ...fontVariants.inter.regular, color: colors.text.secondary },
  dropzone: {
    minHeight: 108,
    padding: 16,
    borderRadius: 12,
    borderWidth: 1,
    borderStyle: "dashed",
    borderColor: colors.border.violet,
    backgroundColor: colors.surface.tintSoft,
    alignItems: "center",
    justifyContent: "center",
    gap: 6,
  },
  dropzoneRejected: { borderColor: colors.status.dangerBorder },
  pressed: { opacity: 0.8 },
  dropzoneTitle: {
    ...typography.p,
    ...fontVariants.inter.bold,
    color: colors.brand.deep,
    textAlign: "center",
  },
  dropzoneHint: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.secondary,
    textAlign: "center",
  },
  dangerText: { color: colors.status.dangerText },
  errorRow: { flexDirection: "row", alignItems: "flex-start", gap: 6 },
  errorText: {
    ...typography.small,
    ...fontVariants.inter.regular,
    flex: 1,
    color: colors.status.dangerText,
  },
  selectButton: { borderRadius: 10 },
  hints: { gap: 8 },
  hintsTitle: { ...typography.p, ...fontVariants.inter.bold, color: colors.text.primary },
  hintRow: { flexDirection: "row", alignItems: "center", gap: 8 },
  hintText: { ...typography.p, ...fontVariants.inter.regular, color: colors.text.secondary },
});
