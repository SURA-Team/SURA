import { Fragment } from "react";
import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import FileItemRow, {
  FILE_ITEM_BADGES,
  FileItemDivider,
} from "@/features/files/components/FileItemRow";
import {
  FILE_STATUS_LABELS,
  formatFileSize,
  getContentTypeLabel,
} from "@/features/files/file-presentation";
import { describeVerification } from "@/features/files/file-upload-model";
import { fileItemMeta, NOTIFICATION_PROMISE } from "@/features/files/file-upload-texts";
import useOpenNotificationItem from "@/features/notifications/useOpenNotificationItem";
import { FILE_STATUS } from "@/services/files/files-service";
import { NOTIFICATION_MODULES } from "@/services/notifications/notification-types";
import { colors, fontVariants } from "@/theme";

const TONES = Object.freeze({
  // ARQ 01.19: o relógio é laranja, e o texto da situação continua marrom.
  warning: {
    background: colors.wireframe.warningNoticeSurface,
    color: colors.wireframe.warningNoticeText,
    iconColor: colors.wireframe.stateWarningIcon,
  },
  success: {
    background: colors.wireframe.successBadgeSurface,
    color: colors.wireframe.successBadgeText,
  },
  danger: {
    background: colors.wireframe.dangerNoticeSurface,
    color: colors.wireframe.dangerNoticeText,
  },
});

/** Situação de um item, com a consulta sem resultado contando como em verificação. */
function itemStatus(verification) {
  const status = verification?.status ?? FILE_STATUS.QUARANTINED;
  return status;
}

/**
 * Arquivo recusado aberto pelo aviso (ARQ 01.21; SPEC-040, D12): o arquivo já
 * foi removido, e a tela abre sem consultá-lo, por isso sem nome, tipo e
 * tamanho, e sem o motivo da recusa.
 */
export function RejectedFileResult({ onSendAnother, onViewFiles }) {
  const text = describeVerification(FILE_STATUS.REMOVED, "");
  const tone = TONES[text.tone];
  return (
    <View accessibilityLiveRegion="polite" style={styles.card}>
      <View style={[styles.iconCircle, { backgroundColor: tone.background }]}>
        <Icon color={tone.color} name={text.icon} size={32} />
      </View>
      <Text accessibilityRole="header" style={styles.title}>
        {text.title}
      </Text>
      <Text style={styles.description}>{text.description}</Text>
      <View style={styles.actions}>
        {[
          { label: "Enviar nova versão", onPress: onSendAnother },
          { label: "Ver arquivos", onPress: onViewFiles },
        ].map((action, index) => (
          <Button
            buttonStyle={index === 0 ? undefined : BUTTON_STYLES.OUTLINE}
            key={action.label}
            label={action.label}
            onPress={action.onPress}
            size={BUTTON_SIZES.LARGE}
            style={styles.button}
          />
        ))}
      </View>
    </View>
  );
}

/** Resultado de um arquivo só (ARQ 01.19 a 01.21). */
function SingleResult({ item, verification, onSendAnother, onViewFiles, onViewFile }) {
  const status = itemStatus(verification);
  const text = describeVerification(status, item.name.trim(), {
    isUnconfirmed: verification?.isUnconfirmed,
  });
  const tone = TONES[text.tone];
  const size = Number.isFinite(item.file.sizeBytes) ? formatFileSize(item.file.sizeBytes) : "—";
  const promisesNotification = status === FILE_STATUS.QUARANTINED && !verification?.isUnconfirmed;

  // Ações de cada frame: "Ver arquivo" no liberado (ARQ 01.20) e "Enviar nova
  // versão", um novo envio simples, no recusado (ARQ 01.21; FR-012).
  let actions;
  if (status === FILE_STATUS.RELEASED) {
    actions = [
      { label: "Ver arquivo", onPress: () => onViewFile?.(item.fileId) },
      { label: "Enviar outro arquivo", onPress: onSendAnother },
    ];
  } else if (status === FILE_STATUS.REMOVED) {
    actions = [
      { label: "Enviar nova versão", onPress: onSendAnother },
      { label: "Ver arquivos", onPress: onViewFiles },
    ];
  } else {
    actions = [
      { label: "Enviar outro arquivo", onPress: onSendAnother },
      { label: "Ver arquivos", onPress: onViewFiles },
    ];
  }

  return (
    <View accessibilityLiveRegion="polite" style={styles.card}>
      <View style={[styles.iconCircle, { backgroundColor: tone.background }]}>
        <Icon color={tone.iconColor ?? tone.color} name={text.icon} size={32} />
      </View>
      <Text accessibilityRole="header" style={styles.title}>
        {text.title}
      </Text>
      <Text style={styles.description}>{text.description}</Text>
      {promisesNotification ? <Text style={styles.description}>{NOTIFICATION_PROMISE}</Text> : null}

      <View style={styles.summary}>
        {[
          ["Nome", item.name.trim()],
          ["Tipo", getContentTypeLabel(item.file.contentType)],
          ["Tamanho", size],
        ].map(([label, value]) => (
          <View key={label} style={styles.row}>
            <Text style={styles.rowLabel}>{label}</Text>
            <Text numberOfLines={2} style={styles.rowValue}>
              {value}
            </Text>
          </View>
        ))}
        <View style={styles.row}>
          <Text style={styles.rowLabel}>Situação</Text>
          <Text style={[styles.rowValue, { color: tone.color }]}>
            {FILE_STATUS_LABELS[status === "unavailable" ? FILE_STATUS.QUARANTINED : status]}
          </Text>
        </View>
      </View>

      <View style={styles.actions}>
        {actions.map((action, index) => (
          <Button
            buttonStyle={index === 0 ? undefined : BUTTON_STYLES.OUTLINE}
            key={action.label}
            label={action.label}
            onPress={action.onPress}
            size={BUTTON_SIZES.LARGE}
            style={styles.button}
          />
        ))}
      </View>
    </View>
  );
}

/** Resultado de vários arquivos (ARQ 01.22); as ações ficam na barra fixa. */
function MultipleResult({ items, verifications, onSendAnother }) {
  return (
    <View style={styles.container}>
      <View style={styles.heading}>
        <Text accessibilityRole="header" style={styles.pageTitle}>
          Envio concluído
        </Text>
        <Text style={styles.pageSubtitle}>
          {'Acompanhe cada arquivo por aqui. Cada um aparece em "Ver arquivos" quando for liberado.'}
        </Text>
        <Text style={styles.pageSubtitle}>{NOTIFICATION_PROMISE}</Text>
      </View>

      <View accessibilityLiveRegion="polite" style={styles.list}>
        {items.map((item, index) => {
          const status = itemStatus(verifications[item.id]);
          const isRemoved = status === FILE_STATUS.REMOVED;
          return (
            <Fragment key={item.id}>
              {index > 0 ? <FileItemDivider /> : null}
              <FileItemRow
                badge={FILE_ITEM_BADGES[status] ?? FILE_ITEM_BADGES.quarantined}
                contentType={item.file.contentType}
                detail={isRemoved ? "Não passou na verificação e foi removido." : fileItemMeta(item.file)}
                link={isRemoved ? { label: "Enviar nova versão", onPress: onSendAnother } : undefined}
                name={item.name.trim()}
              />
            </Fragment>
          );
        })}
      </View>
    </View>
  );
}

/**
 * Resultado da verificação depois do envio (ARQ 01.19 a 01.22), enquanto a tela
 * está aberta (`DEC-079` q3). Em verificação não há ação de abrir nem de baixar.
 *
 * @param {object[]} items itens enviados, com `fileId`.
 * @param {Record<string, { status: string, isUnconfirmed: boolean }>} verifications
 *   situação de cada item, pelo `id` dele.
 */
export default function FileUploadResult({
  items,
  verifications,
  onSendAnother,
  onViewFiles,
  onViewFile,
}) {
  // Com o resultado aberto, os avisos destes arquivos ficam lidos e o push
  // deles não aparece (SPEC-040, cenário 4.4; D11 e D12).
  useOpenNotificationItem(
    NOTIFICATION_MODULES.FILES,
    items.map((item) => item.fileId),
  );

  if (items.length === 1) {
    return (
      <SingleResult
        item={items[0]}
        onSendAnother={onSendAnother}
        onViewFile={onViewFile}
        onViewFiles={onViewFiles}
        verification={verifications[items[0].id]}
      />
    );
  }
  return (
    <MultipleResult items={items} onSendAnother={onSendAnother} verifications={verifications} />
  );
}

const styles = StyleSheet.create({
  container: { gap: 16 },
  card: {
    padding: 24,
    gap: 12,
    alignItems: "center",
    borderRadius: 16,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  iconCircle: {
    width: 64,
    height: 64,
    borderRadius: 32,
    alignItems: "center",
    justifyContent: "center",
  },
  title: {
    ...fontVariants.inter.bold,
    fontSize: 22,
    lineHeight: 30,
    color: colors.palette.grey[900],
    textAlign: "center",
  },
  description: {
    ...fontVariants.inter.regular,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[500],
    textAlign: "center",
  },
  summary: {
    alignSelf: "stretch",
    padding: 14,
    gap: 8,
    borderRadius: 12,
    backgroundColor: colors.palette.primary[50],
  },
  row: { flexDirection: "row", justifyContent: "space-between", gap: 16 },
  rowLabel: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  rowValue: {
    ...fontVariants.inter.semiBold,
    flexShrink: 1,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[900],
    textAlign: "right",
  },
  actions: { alignSelf: "stretch", gap: 12, marginTop: 4 },
  button: { alignSelf: "stretch", borderRadius: 12 },
  heading: { gap: 4 },
  pageTitle: {
    ...fontVariants.inter.bold,
    fontSize: 22,
    lineHeight: 32,
    color: colors.palette.grey[900],
  },
  pageSubtitle: {
    ...fontVariants.inter.regular,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[500],
  },
  list: {
    paddingHorizontal: 16,
    paddingVertical: 4,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
});
