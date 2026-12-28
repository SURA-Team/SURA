import { Fragment } from "react";
import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import FileItemRow, {
  FILE_ITEM_BADGES,
  FileItemDivider,
} from "@/features/files/components/FileItemRow";
import FileUploadAlert, { UPLOAD_ALERT_TONES } from "@/features/files/components/FileUploadAlert";
import FileUploadProgress from "@/features/files/components/FileUploadProgress";
import { formatFileSize, getContentTypeLabel } from "@/features/files/file-presentation";
import {
  UPLOAD_ITEM_STATUS,
  isImageContentType,
  uploadItemProgress,
  uploadTotals,
} from "@/features/files/file-upload-model";
import {
  FAILED_ITEM_DETAIL,
  SINGLE_FAILURE_ALERT,
  fileItemMeta,
  filesCount,
  partialFailureAlert,
} from "@/features/files/file-upload-texts";
import { colors, fontVariants } from "@/theme";

export const REVIEW_PHASES = Object.freeze({
  REVIEW: "review",
  SENDING: "sending",
  FAILED: "failed",
});

/** Linha do item durante e depois do envio de vários arquivos (ARQ 01.14 e 01.16). */
function sendingRowProps(item) {
  if (item.fileId) return { badge: FILE_ITEM_BADGES.sent, detail: "Enviado · em verificação" };
  if (item.status === UPLOAD_ITEM_STATUS.FAILED) {
    return { badge: FILE_ITEM_BADGES.failed, detail: FAILED_ITEM_DETAIL, detailTone: "danger" };
  }
  if (item.status === UPLOAD_ITEM_STATUS.UPLOADING) {
    const progress = uploadItemProgress(item);
    const sizes = progress.totalBytes
      ? ` · ${formatFileSize(progress.sentBytes) || "0 bytes"} de ${formatFileSize(progress.totalBytes)}`
      : "";
    return { detail: `${progress.percent}%${sizes}`, progress };
  }
  return { detail: "Aguardando", progress: { sentBytes: 0, totalBytes: item.totalBytes ?? 1 } };
}

function SingleReview({ item }) {
  const type = getContentTypeLabel(item.file.contentType);
  const size = Number.isFinite(item.file.sizeBytes) ? formatFileSize(item.file.sizeBytes) : "—";

  return (
    <>
      <View style={[styles.card, styles.fileCard]}>
        <View style={styles.bigThumb}>
          <Icon
            color={colors.brand.primary}
            name={isImageContentType(item.file.contentType) ? "image" : "file-text"}
            size={24}
          />
        </View>
        <View style={styles.fileTexts}>
          <Text numberOfLines={2} style={styles.fileName}>
            {item.name.trim()}
          </Text>
          <View style={styles.fileMeta}>
            <View style={styles.chip}>
              <Text style={styles.chipText}>{type}</Text>
            </View>
            <Text style={styles.metaText}>{size}</Text>
          </View>
        </View>
      </View>

      <View style={styles.card}>
        <Text style={styles.cardTitle}>Detalhes do envio</Text>
        <Text style={styles.cardSubtitle}>Confira tudo antes de enviar.</Text>
        <View style={styles.rows}>
          {[
            ["Nome", item.name.trim()],
            ["Tipo", type],
            ["Tamanho", size],
          ].map(([label, value]) => (
            <View key={label} style={styles.row}>
              <Text style={styles.rowLabel}>{label}</Text>
              <Text numberOfLines={2} style={styles.rowValue}>
                {value}
              </Text>
            </View>
          ))}
        </View>
      </View>
    </>
  );
}

/**
 * Etapa "Revisão" do envio (ARQ 01.05 e 01.06), com o andamento (ARQ 01.13 e
 * 01.14) e a falha (ARQ 01.15 e 01.16). Nome, tipo e tamanho vêm de cada
 * arquivo escolhido e não são editados aqui.
 *
 * @param {"review" | "sending" | "failed"} phase `REVIEW_PHASES`.
 */
export default function FileReviewStep({ items, phase = REVIEW_PHASES.REVIEW }) {
  const isMultiple = items.length > 1;
  const failedCount = items.filter((item) => item.status === UPLOAD_ITEM_STATUS.FAILED).length;

  if (!isMultiple) {
    return (
      <View style={styles.container}>
        {phase === REVIEW_PHASES.FAILED ? (
          <FileUploadAlert
            description={SINGLE_FAILURE_ALERT.description}
            title={SINGLE_FAILURE_ALERT.title}
          />
        ) : null}
        {phase === REVIEW_PHASES.SENDING ? <FileUploadProgress items={items} /> : null}
        <SingleReview item={items[0]} />
      </View>
    );
  }

  const showStates = phase !== REVIEW_PHASES.REVIEW;
  const failure = partialFailureAlert(failedCount, items.length);

  return (
    <View style={styles.container}>
      {phase === REVIEW_PHASES.REVIEW ? (
        <View style={styles.summary}>
          <Text style={styles.summaryCount}>{filesCount(items.length)}</Text>
          <Text style={styles.summaryTotal}>
            {`${formatFileSize(uploadTotals(items).totalBytes)} no total`}
          </Text>
        </View>
      ) : null}
      {phase === REVIEW_PHASES.SENDING ? <FileUploadProgress items={items} /> : null}
      {phase === REVIEW_PHASES.FAILED ? (
        <FileUploadAlert
          description={failure.description}
          title={failure.title}
          tone={UPLOAD_ALERT_TONES.WARNING}
        />
      ) : null}

      <View style={[styles.card, styles.list]}>
        {items.map((item, index) => (
          <Fragment key={item.id}>
            {index > 0 ? <FileItemDivider /> : null}
            <FileItemRow
              contentType={item.file.contentType}
              name={item.name.trim()}
              {...(showStates ? sendingRowProps(item) : { detail: fileItemMeta(item.file) })}
            />
          </Fragment>
        ))}
      </View>

      {phase === REVIEW_PHASES.REVIEW ? (
        <FileUploadAlert
          description="Cada arquivo é enviado e verificado sozinho. Se um falhar, os outros continuam."
          tone={UPLOAD_ALERT_TONES.INFO}
        />
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 16 },
  card: {
    padding: 16,
    gap: 8,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  list: { paddingVertical: 4, gap: 0 },
  fileCard: { flexDirection: "row", alignItems: "center", gap: 16 },
  bigThumb: {
    width: 48,
    height: 48,
    borderRadius: 12,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.palette.primary[50],
  },
  fileTexts: { flex: 1, gap: 6 },
  fileName: {
    ...fontVariants.inter.bold,
    fontSize: 18,
    lineHeight: 25,
    color: colors.palette.grey[900],
  },
  fileMeta: { flexDirection: "row", alignItems: "center", gap: 8 },
  chip: {
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: 999,
    backgroundColor: colors.palette.primary[50],
  },
  chipText: {
    ...fontVariants.inter.semiBold,
    fontSize: 11,
    lineHeight: 16,
    color: colors.brand.primary,
  },
  metaText: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  cardTitle: {
    ...fontVariants.inter.bold,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  cardSubtitle: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  rows: { gap: 8, marginTop: 4 },
  row: { flexDirection: "row", justifyContent: "space-between", gap: 16 },
  rowLabel: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  rowValue: {
    ...fontVariants.inter.semiBold,
    flexShrink: 1,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[900],
    textAlign: "right",
  },
  summary: { flexDirection: "row", justifyContent: "space-between", gap: 8 },
  summaryCount: {
    ...fontVariants.inter.semiBold,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[900],
  },
  summaryTotal: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 20,
    color: colors.palette.grey[500],
  },
});
