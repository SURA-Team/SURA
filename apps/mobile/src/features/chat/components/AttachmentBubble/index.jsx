import { Image } from "expo-image";
import { Linking, Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import {
  VERIFYING_DESCRIPTION,
  VERIFYING_TITLE,
  attachmentsOf,
  documentMetaOf,
  formatDuration,
  isRejected,
  isVerifying,
  sendingProgressText,
  uploadFractionOf,
} from "@/features/chat/attachment-model";
import useAttachmentUrl, { loadAttachmentUrl } from "@/features/chat/useAttachmentUrl";
import { MESSAGE_STATUS } from "@/features/chat/message-model";
import { MESSAGE_KIND } from "@/services/chat/message-change-types";
import { colors, fontVariants } from "@/theme";
import AudioPlayback, { Waveform } from "./AudioPlayback";

// Blocos de anexo dentro do balão (SPEC-029, T029, T038 e T046; CHAT 29.04 a
// 29.07): imagem, documento e áudio, com o andamento do envio, "Em
// verificação" e o anexo reprovado (só para o autor). O frame desenha o
// enviado com o fundo roxo; o recebido em verificação e o documento recebido
// não têm frame e seguem as cores do balão recebido (pedido à UX/UI).

const OWN_BLOCK = colors.palette.primary[700];

function ProgressRow({ fraction, isOwn }) {
  const percent = Math.round(Math.min(1, Math.max(0, fraction)) * 100);

  return (
    <View accessibilityLiveRegion="polite" style={styles.progress} testID="attachment-progress">
      <Text style={[styles.progressText, !isOwn && styles.progressTextReceived]}>{sendingProgressText(fraction)}</Text>
      <View style={[styles.progressTrack, !isOwn && styles.progressTrackReceived]}>
        <View style={[styles.progressFill, !isOwn && styles.progressFillReceived, { width: `${percent}%` }]} />
      </View>
    </View>
  );
}

/** "Em verificação · Fica disponível em instantes" (CHAT 29.05). */
function VerifyingBlock({ isOwn, compact = false }) {
  return (
    <View
      accessibilityLabel={`${VERIFYING_TITLE}. ${VERIFYING_DESCRIPTION}`}
      accessible
      style={[styles.verifying, compact && styles.verifyingCompact, !isOwn && styles.blockReceived]}
      testID="attachment-verifying"
    >
      <Icon color={isOwn ? colors.text.onBrand : colors.palette.primary[600]} name="shield-verifying" size={32} />
      <Text style={[styles.verifyingTitle, !isOwn && styles.textReceived]}>{VERIFYING_TITLE}</Text>
      <Text style={[styles.verifyingText, !isOwn && styles.subtleReceived]}>{VERIFYING_DESCRIPTION}</Text>
    </View>
  );
}

function ImageBlock({ attachment, message, isOwn, context, isOffline, onOpen }) {
  const pendingUri = attachment.localUri ?? null;
  const { url } = useAttachmentUrl({
    conversationId: message.conversationId,
    messageId: message.id,
    attachment,
    context,
    enabled: !isOffline,
  });
  const uri = pendingUri ?? url;

  if (!pendingUri && isVerifying(attachment)) return <VerifyingBlock isOwn={isOwn} />;
  if (!pendingUri && isRejected(attachment)) {
    return (
      <View style={[styles.image, isOwn ? styles.imageOwn : styles.imageReceived, styles.rejected]}>
        <Icon color={colors.text.onBrand} name="alert-circle" size={24} />
      </View>
    );
  }

  const content = (
    <View style={[styles.image, isOwn ? styles.imageOwn : styles.imageReceived]}>
      {uri ? <Image contentFit="cover" source={{ uri }} style={StyleSheet.absoluteFill} /> : null}
    </View>
  );
  if (!uri || pendingUri || !onOpen) return content;

  return (
    <Pressable
      accessibilityHint="Abre a imagem em tela cheia"
      accessibilityLabel="Imagem"
      accessibilityRole="imagebutton"
      onPress={() => onOpen({ attachment, url: uri })}
      testID="attachment-image"
    >
      {content}
    </Pressable>
  );
}

/**
 * Abre o documento pela URL de 15 minutos, no aplicativo do aparelho, de onde
 * ele pode ser baixado (plano, pendência 1 da PO, com a recomendação de abrir
 * e baixar). Nada fica guardado pelo Chat (DEC-017 q4).
 */
async function openDocument(message, attachment, context) {
  const url = await loadAttachmentUrl(message.conversationId, message.id, attachment.id, context);
  await Linking.openURL(url);
}

function DocumentBlock({ attachment, message, isOwn, context, isOffline }) {
  const canOpen = Boolean(message.id) && !isVerifying(attachment) && !isRejected(attachment) && !isOffline;
  const content = (
    <View style={[styles.document, !isOwn && styles.blockReceived]}>
      <View style={styles.documentIcon}>
        <Icon color={colors.text.onBrand} name="file-text" size={20} />
      </View>
      <View style={styles.documentTexts}>
        <Text numberOfLines={1} style={[styles.documentName, !isOwn && styles.textReceived]}>
          {attachment.name}
        </Text>
        <Text style={[styles.documentMeta, !isOwn && styles.subtleReceived]}>{documentMetaOf(attachment)}</Text>
      </View>
      {canOpen ? (
        <Icon color={isOwn ? colors.text.onBrand : colors.palette.primary[600]} name="download-phosphor" size={20} />
      ) : null}
    </View>
  );

  if (!canOpen) return content;

  return (
    <Pressable
      accessibilityHint="Abre o documento para ver ou baixar"
      accessibilityLabel={`${attachment.name}, ${documentMetaOf(attachment)}`}
      accessibilityRole="button"
      onPress={() => openDocument(message, attachment, context).catch(() => {})}
      testID="attachment-document"
    >
      {content}
    </Pressable>
  );
}

function AudioBlock({ attachment, message, isOwn, context, isOffline }) {
  const pending = Boolean(attachment.localUri);
  const { url } = useAttachmentUrl({
    conversationId: message.conversationId,
    messageId: message.id,
    attachment,
    context,
    enabled: !isOffline && !pending,
  });

  if (!pending && isVerifying(attachment)) return <VerifyingBlock compact isOwn={isOwn} />;
  if (url && !pending) {
    return <AudioPlayback durationSeconds={attachment.durationSeconds} isOwn={isOwn} url={url} />;
  }

  return (
    <View style={styles.audio} testID="attachment-audio-idle">
      <View style={[styles.play, isOwn && styles.playOwn]}>
        <Icon color={isOwn ? colors.palette.primary[600] : colors.text.onBrand} name="play" size={16} />
      </View>
      <Waveform isOwn={isOwn} progress={0} />
      <Text style={[styles.duration, isOwn && styles.durationOwn]}>{formatDuration(attachment.durationSeconds)}</Text>
    </View>
  );
}

/**
 * O conteúdo de anexo do balão: os blocos da mensagem e, no envio, o
 * andamento (CHAT 29.04). `message` pode ser a pendente (`localUri` em cada
 * anexo) ou a confirmada.
 *
 * @param {{ message: object, isOwn: boolean, status?: string, context?: object,
 *   isOffline?: boolean, onOpenImage?: (args: { attachment: object, url: string }) => void }} props
 */
export default function AttachmentBubble({ message, isOwn, status, context, isOffline = false, onOpenImage }) {
  const items = attachmentsOf(message);
  const isSending = status === MESSAGE_STATUS.SENDING;
  const blockProps = { message, isOwn, context, isOffline };

  return (
    <View style={styles.container}>
      {items.map((attachment, index) => {
        const key = attachment.id ?? `${attachment.localUri}-${index}`;
        if (message.kind === MESSAGE_KIND.DOCUMENT) return <DocumentBlock attachment={attachment} key={key} {...blockProps} />;
        if (message.kind === MESSAGE_KIND.AUDIO) return <AudioBlock attachment={attachment} key={key} {...blockProps} />;
        return <ImageBlock attachment={attachment} key={key} onOpen={onOpenImage} {...blockProps} />;
      })}
      {isSending ? <ProgressRow fraction={uploadFractionOf(items)} isOwn={isOwn} /> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 4 },
  image: { borderRadius: 12, overflow: "hidden" },
  imageOwn: { width: 248, height: 180, backgroundColor: colors.palette.primary[400] },
  imageReceived: { width: 240, height: 170, backgroundColor: colors.palette.primary[100] },
  rejected: { alignItems: "center", justifyContent: "center" },
  progress: { gap: 6, paddingTop: 4, paddingHorizontal: 8 },
  progressText: {
    fontSize: 13,
    lineHeight: 18,
    ...fontVariants.inter.medium,
    color: colors.text.onBrand,
  },
  progressTextReceived: { color: colors.palette.grey[600] },
  progressTrack: { width: 228, height: 6, borderRadius: 3, backgroundColor: OWN_BLOCK, overflow: "hidden" },
  progressTrackReceived: { backgroundColor: colors.palette.primary[100] },
  progressFill: { height: 6, borderRadius: 3, backgroundColor: colors.text.onBrand },
  progressFillReceived: { backgroundColor: colors.palette.primary[600] },
  verifying: {
    width: 240,
    height: 180,
    borderRadius: 12,
    alignItems: "center",
    justifyContent: "center",
    gap: 4,
    backgroundColor: OWN_BLOCK,
  },
  verifyingCompact: { height: 96 },
  blockReceived: { backgroundColor: colors.palette.primary[50] },
  verifyingTitle: {
    marginTop: 4,
    fontSize: 13,
    lineHeight: 18,
    ...fontVariants.inter.semiBold,
    color: colors.text.onBrand,
  },
  verifyingText: {
    fontSize: 11,
    lineHeight: 16,
    ...fontVariants.inter.regular,
    color: colors.palette.primary[100],
  },
  textReceived: { color: colors.palette.grey[900] },
  subtleReceived: { color: colors.palette.grey[500] },
  document: {
    width: 240,
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    padding: 10,
    borderRadius: 12,
    backgroundColor: OWN_BLOCK,
  },
  documentIcon: {
    width: 40,
    height: 40,
    borderRadius: 8,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.palette.primary[600],
  },
  documentTexts: { flex: 1, gap: 2 },
  documentName: {
    fontSize: 14,
    lineHeight: 20,
    ...fontVariants.inter.semiBold,
    color: colors.text.onBrand,
  },
  documentMeta: {
    fontSize: 13,
    lineHeight: 18,
    ...fontVariants.inter.regular,
    color: colors.palette.primary[100],
  },
  audio: { flexDirection: "row", alignItems: "center", gap: 10, minWidth: 220 },
  play: {
    width: 36,
    height: 36,
    borderRadius: 18,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.palette.primary[600],
  },
  playOwn: { backgroundColor: colors.text.onBrand },
  duration: {
    fontSize: 13,
    lineHeight: 18,
    ...fontVariants.inter.medium,
    color: colors.palette.grey[500],
  },
  durationOwn: { color: colors.palette.primary[100] },
});
