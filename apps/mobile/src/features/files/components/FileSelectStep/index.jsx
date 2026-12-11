import { Fragment } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import FieldError from "@/components/ui/FieldError";
import Icon from "@/components/ui/Icon";
import FileItemRow, { FileItemDivider } from "@/features/files/components/FileItemRow";
import FileUploadAlert, { UPLOAD_ALERT_TONES } from "@/features/files/components/FileUploadAlert";
import {
  LIMIT_WARNING,
  MISSING_FILE_ERROR,
  acceptedFormatLines,
  fileItemMeta,
  filesCount,
  partialRejectionWarning,
  rejectedItemDetail,
} from "@/features/files/file-upload-texts";
import { colors, fontVariants } from "@/theme";

/**
 * Etapa "Arquivo" do envio (ARQ 01.01, 01.02, 01.07 a 01.09, 01.12 e 01.34).
 *
 * @param {object[]} items arquivos escolhidos; o recusado pela política traz
 *   `rejection` e fica na lista, marcado, até seguir para os Detalhes.
 * @param {{ title: string, description: string }[]} alerts recusas de uma
 *   escolha sem nenhum arquivo aceito (ARQ 01.08 e 01.09).
 * @param {boolean} limitExceeded mostra o aviso do limite de 10 (ARQ 01.34).
 * @param {boolean} missingFile mostra o erro "Selecione um arquivo." (ARQ 01.07).
 */
export default function FileSelectStep({
  items,
  formatGroups,
  alerts = [],
  limitExceeded = false,
  missingFile = false,
  pickerError,
  onPick,
  onRemove,
}) {
  const rejected = items.filter((item) => item.rejection);
  const acceptedCount = items.length - rejected.length;

  return (
    <View style={styles.card}>
      <Text style={styles.title}>Selecione os arquivos</Text>
      <Text style={styles.subtitle}>Envie imagens ou documentos para a biblioteca da rede.</Text>

      {alerts.map((alert) => (
        <FileUploadAlert
          description={alert.description}
          key={alert.title}
          title={alert.title}
          tone={UPLOAD_ALERT_TONES.DANGER}
        />
      ))}
      {limitExceeded ? (
        <FileUploadAlert description={LIMIT_WARNING} tone={UPLOAD_ALERT_TONES.WARNING} />
      ) : null}
      {rejected.length > 0 && acceptedCount > 0 ? (
        <FileUploadAlert
          description={partialRejectionWarning(
            rejected.map((item) => ({ name: item.file.fileName, kind: item.rejection.kind })),
            acceptedCount,
          )}
          tone={UPLOAD_ALERT_TONES.WARNING}
        />
      ) : null}

      {items.length > 0 ? (
        <View>
          <Text style={styles.count}>
            {`${filesCount(items.length)} ${items.length === 1 ? "escolhido" : "escolhidos"}`}
          </Text>
          <View>
            {items.map((item, index) => (
              <Fragment key={item.id}>
                {index > 0 ? <FileItemDivider /> : null}
                <FileItemRow
                  contentType={item.file.contentType}
                  detail={
                    item.rejection
                      ? rejectedItemDetail(item.rejection.kind)
                      : fileItemMeta(item.file)
                  }
                  detailTone={item.rejection ? "danger" : "default"}
                  name={item.file.fileName}
                  onRemove={() => onRemove(item.id)}
                />
              </Fragment>
            ))}
          </View>
        </View>
      ) : (
        <>
          <Pressable
            accessibilityHint="Abre a escolha de arquivos"
            accessibilityLabel="Adicione arquivos"
            accessibilityRole="button"
            onPress={onPick}
            style={({ pressed }) => [
              styles.dropzone,
              missingFile && styles.dropzoneError,
              pressed && styles.pressed,
            ]}
          >
            <Icon color={colors.brand.primary} name="paperclip" size={32} />
            <Text style={styles.dropzoneTitle}>Adicione arquivos</Text>
            <Text style={styles.dropzoneHint}>Toque para selecionar um ou mais arquivos</Text>
          </Pressable>
          {missingFile ? <FieldError message={MISSING_FILE_ERROR} /> : null}
        </>
      )}

      {pickerError ? <FieldError message={pickerError} /> : null}

      <Button
        buttonStyle={BUTTON_STYLES.OUTLINE}
        label={items.length > 0 ? "Adicionar mais arquivos" : "Selecionar arquivos"}
        onPress={onPick}
        size={BUTTON_SIZES.LARGE}
        style={styles.selectButton}
      />

      <Text style={styles.formatsTitle}>Formatos aceitos</Text>
      <View style={styles.formats}>
        {acceptedFormatLines(formatGroups).map((line) => (
          <View key={line} style={styles.formatRow}>
            <Icon color={colors.wireframe.acceptedCheck} name="check-thin" size={16} />
            <Text style={styles.formatText}>{line}</Text>
          </View>
        ))}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    padding: 16,
    gap: 12,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  title: {
    ...fontVariants.inter.bold,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  subtitle: {
    ...fontVariants.inter.regular,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[500],
  },
  count: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  dropzone: {
    paddingHorizontal: 16,
    paddingVertical: 24,
    gap: 6,
    alignItems: "center",
    borderRadius: 12,
    borderWidth: 1,
    borderStyle: "dashed",
    borderColor: colors.brand.primary,
    backgroundColor: colors.palette.primary[50],
  },
  dropzoneError: {
    borderStyle: "solid",
    borderWidth: 1.5,
    borderColor: colors.wireframe.dangerNoticeText,
  },
  pressed: { opacity: 0.8 },
  dropzoneTitle: {
    ...fontVariants.inter.semiBold,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[900],
  },
  dropzoneHint: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
    textAlign: "center",
  },
  selectButton: { alignSelf: "stretch", borderRadius: 12 },
  formatsTitle: {
    ...fontVariants.inter.semiBold,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[900],
  },
  formats: { gap: 8 },
  formatRow: { flexDirection: "row", alignItems: "flex-start", gap: 8 },
  formatText: {
    ...fontVariants.inter.regular,
    flex: 1,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[900],
  },
});
