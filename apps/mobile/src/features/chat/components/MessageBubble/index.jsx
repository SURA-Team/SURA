import { Pressable, StyleSheet, Text, View } from "react-native";
import Avatar from "@/components/ui/Avatar";
import Icon from "@/components/ui/Icon";
import FormattedText, { FORMATTED_TEXT_TONES, openLink } from "@/features/chat/components/FormattedText";
import LinkPreviewCard, {
  LINK_PREVIEW_CARD_TONES,
  LINK_PREVIEW_CARD_VARIANTS,
  linkPreviewLabel,
} from "@/features/chat/components/LinkPreviewCard";
import { counterpartNameOf, formatMessageTime } from "@/features/chat/conversation-presentation";
import { authorColorOf } from "@/features/chat/author-color";
import { firstLink, plainText } from "@/features/chat/markdown";
import { EDIT_EXPIRED_TEXT } from "@/features/chat/message-change-feedback";
import { isEditedMessage, messageNoticeOf } from "@/features/chat/message-change-model";
import { readSummaryOf } from "@/features/chat/message-info-model";
import { MESSAGE_STATUS } from "@/features/chat/message-model";
import { arrivedByRealtime } from "@/features/chat/realtime-arrivals";
import { viewerMarksOf } from "@/features/chat/saved-messages-model";
import { MESSAGE_DELIVERY_STATUS } from "@/services/chat/chat-types";
import { colors, fontVariants } from "@/theme";
import ChangeRefusal from "./ChangeRefusal";
import MessageNotice from "./MessageNotice";
import ReactionBar from "@/features/chat/components/ReactionBar";
import { markMentions, mentionsViewer } from "@/features/chat/mention-model";
import ReplyQuote, { replyQuoteLabelOf } from "@/features/chat/components/ReplyQuote";
import { replyJumpSeqOf } from "@/features/chat/reply-model";
import { ThreadBadge } from "@/features/chat/components/ThreadScreen";
import { StickerImage } from "@/features/chat/components/StickerPicker";
import { isStickerMessage, stickerOf, STICKER_PREVIEW_TEXT } from "@/features/chat/sticker-model";
import AttachmentBubble from "@/features/chat/components/AttachmentBubble";
import {
  ATTACHMENT_ERROR_TEXT,
  attachmentsOf,
  isAttachmentMessage,
  isRejected,
  spokenAttachmentOf,
} from "@/features/chat/attachment-model";
import { MESSAGE_KIND } from "@/services/chat/message-change-types";

// A figurinha enviada: 120 pontos, sem balão (CHAT 30.22).
const STICKER_SIZE = 120;

// Largura máxima do balão no frame de 390 pontos (CHAT 24.01).
const BUBBLE_MAX_WIDTH = 274;
const AVATAR_SIZE = 32;

// Nota da mensagem enviada com a prévia do link indisponível (CHAT 32.08; N5 e
// cenário 2.2): sem o motivo.
export const LINK_PREVIEW_UNAVAILABLE_NOTE = "Sem prévia. A mensagem foi enviada normalmente.";

// Indicador de enviada, entregue e lida ao lado da hora (SPEC-025; CHAT 25.01 e
// 25.03): `ic/check` na enviada, `ic/check-check` na entregue e, verde, na
// lida. O verde do frame ainda não está nas escalas do tema.
const READ_ICON_COLOR = "#81CF92";
export const DELIVERY_INDICATORS = Object.freeze({
  [MESSAGE_DELIVERY_STATUS.SENT]: { icon: "check-thin", label: "enviada", color: colors.palette.primary[100] },
  [MESSAGE_DELIVERY_STATUS.DELIVERED]: { icon: "check-check", label: "entregue", color: colors.palette.primary[100] },
  [MESSAGE_DELIVERY_STATUS.READ]: { icon: "check-check", label: "lida", color: READ_ICON_COLOR },
});

/** Ação do leitor de tela no balão que tem link (resposta da UX/UI de 2026-12-15, item 032-6). */
export const OPEN_LINK_ACTION = Object.freeze({ name: "openLink", label: "Abrir link" });

/** Ação do leitor de tela no balão com citação (SPEC-030, cenário 3.2). */
export const OPEN_REPLY_ACTION = Object.freeze({ name: "openReply", label: "Ir para a mensagem citada" });

/**
 * `Chat / Balão de mensagem` (SPEC-024; CHAT 24.01, 24.04, 24.06, 24.07 e 24.09): o
 * texto como foi escrito, com quebras de linha e emoji, e a hora. A marcação
 * do MVP aparece formatada, e o leitor de tela lê o texto sem os símbolos
 * (SPEC-032, CHAT 32.01). A enviada
 * pelo colaborador fica à direita; a recebida, à esquerda, e, no grupo e no
 * canal (`showAuthor`), com a foto e o nome do autor.
 *
 * - `sending`: "Enviando…" no lugar da hora, até a resposta do servidor.
 * - `waiting`: "Esperando a internet" no lugar da hora, até a conexão voltar e
 *   a mensagem ser enviada sozinha (DEC-111).
 * - `failed`: "Não enviada" abaixo do balão e, quando der para tentar de novo
 *   (`canRetry`), "Tentar novamente", que chama `onRetry` (CHAT 24.07).
 *
 * O autor inativado aparece como "Paulo Mendes (inativo)", com a foto a 50%
 * (SPEC-026, CHAT 26.17 e 26.21; DEC-007 q2).
 *
 * Com `message.linkPreview` (SPEC-032, CHAT 32.07), a prévia do link aparece
 * no alto do balão, antes do texto. A imagem da mensagem que chegou pelo tempo
 * real só é pedida com interação recente do colaborador (N10; ADR-043, item 4).
 * Tocar no cartão abre o link, como tocar no link do texto. O balão enviado
 * tem o cartão a 4 pontos da borda (CHAT 32.07 e 32.10); o recebido mantém o
 * espaço de 12 do balão (CHAT 32.10).
 *
 * Com link no texto, o leitor de tela ganha a ação "Abrir link", que abre o
 * primeiro link pelo mesmo caminho do toque (`openLink`). Com
 * `linkPreviewUnavailable`, a nota "Sem prévia" aparece abaixo do balão
 * (CHAT 32.08). Respostas da UX/UI de 2026-12-15 (tarefa do Suricato
 * 7d5927e6, itens 032-6, 032-7 e 032-8).
 *
 * O leitor de tela sempre diz o autor, também na conversa 1 pra 1, e a data e
 * a hora (FR-002).
 *
 * @param {object} props
 * @param {{ body: string, createdAt: string, author?: { name: string, photoUrl?: string } }} props.message
 * @param {boolean} props.isOwn
 * @param {boolean} [props.showAuthor]
 * @param {"sent" | "sending" | "waiting" | "failed"} [props.status]
 * @param {boolean} [props.canRetry]
 * @param {() => void} [props.onRetry]
 * @param {string} [props.day] divisão de data, só para o leitor de tela.
 * @param {object} [props.context] quem pergunta, só para o mock (imagem da prévia).
 * @param {boolean} [props.linkPreviewUnavailable] a prévia do link não veio no envio.
 * @param {() => void} [props.onLongPress] abre as ações da mensagem (SPEC-031, T022; o mesmo da SPEC-034, CHAT 34.01).
 * @param {boolean} [props.isPinned] fixada: o alfinete antes da hora (SPEC-034, CHAT 34.05).
 *
 * Favorita e categorizada (`viewerMarks`, só de quem vê) seguem o alfinete: a
 * estrela cheia e o marcador antes da hora; as três marcas preenchidas, com 14
 * pontos (CHAT 34.23).
 *
 * SPEC-031 (T043; CHAT 31.06): a mensagem com `editedAt` mostra "editada" ao
 * lado da hora, como o frame desenha (DEC-004 q3). Com `editExpired`, a
 * edição foi recusada pelo prazo: abaixo do balão, o aviso e "Enviar como nova
 * mensagem", que chama `onSendAsNew` (T042 e T046; CHAT 31.07); o "x" do aviso
 * chama `onDismissEditExpired`, que descarta o texto da edição recusada.
 * `deletionRefusal` é a recusa da exclusão ou da remoção abaixo do balão, com
 * o "x" (CHAT 31.12 e 31.13).
 *
 * No grupo e no canal, o nome do autor tem a cor fixa da pessoa
 * (`authorColorOf`), em todos os balões (CHAT 31.10 e 31.16).
 *
 * @param {boolean} [props.editExpired]
 * @param {() => void} [props.onSendAsNew]
 * @param {() => void} [props.onDismissEditExpired]
 * @param {{ text: string, onDismiss?: () => void }} [props.deletionRefusal]
 *
 * SPEC-031 (T061 e T075; CHAT 31.10): a mensagem excluída e a de `kind`
 * desconhecido trocam o conteúdo pelo aviso (`MessageNotice`), sem ações.
 *
 * SPEC-025 (T033; CHAT 25.01 a 25.03): a mensagem própria já confirmada mostra,
 * depois da hora, o indicador do `message.deliveryStatus` que o servidor
 * devolve (enviada, entregue ou lida), e o leitor de tela diz o status. Sem o
 * campo (canal, mensagem de outra pessoa ou excluída) não há indicador; em
 * envio, esperando a internet e não enviada continuam os estados da SPEC-024.
 *
 * SPEC-025 (T053, DEC-085 q1; CHAT 25.04): no grupo, com `readCount` e
 * `recipientsCount` do servidor e `onOpenInfo`, a mensagem própria mostra
 * abaixo do balão "Lida por X de Y · toque para ver", e o toque abre
 * "Informações da mensagem". Sem as contagens (conversa 1 pra 1, canal), sem
 * `onOpenInfo` (a prévia da folha de ações e a própria tela de informações) ou
 * fora do estado enviado, o resumo não aparece.
 *
 * @param {() => void} [props.onOpenInfo] abre "Informações da mensagem".
 *
 * SPEC-025 (T061; CHAT 25.08): com `showDelivery` falso (canal), nem o
 * indicador nem o resumo de leitura aparecem, mesmo que a mensagem traga o
 * status.
 *
 * @param {boolean} [props.showDelivery]
 *
 * SPEC-030 (T026; CHAT 30.05): as reações abaixo do balão (`ReactionBar`).
 * `onToggleReaction(emoji)` reage ou retira; `onOpenReactions(emoji)` abre quem
 * reagiu. O aviso de mensagem excluída não mostra reações.
 *
 * @param {(emoji: string) => void} [props.onToggleReaction]
 * @param {(emoji: string) => void} [props.onOpenReactions]
 *
 * SPEC-030 (T039; CHAT 30.08): as menções de `message.mentions` saem em
 * destaque no texto, e a menção a quem lê aparece como "@Você". A mensagem
 * recebida que menciona quem lê, por nome ou por `@todos`, tem o balão em
 * destaque.
 *
 * SPEC-030 (T054; CHAT 30.11 e 30.15): com `message.replyTo`, a citação entra
 * no balão, depois do nome do autor, e tocar nela chama `onJumpToReply(seq)`.
 * Com `message.thread`, o selo "{n} respostas · última às HH:MM" fica abaixo
 * do balão, na coluna da mensagem, e tocar nele chama `onOpenThread`; sem
 * `onOpenThread` (a própria thread, a prévia das ações), o selo não aparece.
 *
 * @param {(seq: number) => void} [props.onJumpToReply]
 * @param {() => void} [props.onOpenThread]
 *
 * SPEC-029 (T029, T038 e T046; CHAT 29.04 a 29.07): a mensagem de imagem,
 * documento ou áudio mostra os anexos (`AttachmentBubble`) e, na imagem, a
 * legenda abaixo. No envio, o andamento e a hora com o relógio (CHAT 29.04). A
 * recusa local por tipo ou tamanho (`rejection`) e o anexo reprovado na
 * verificação aparecem abaixo do balão, no lugar de "Não enviada" (CHAT 29.07).
 * `onOpenImage` abre a imagem em tela cheia (CHAT 29.08); com `isOffline`, a
 * URL não é pedida, e o anexo já carregado continua (CHAT 29.14).
 *
 * @param {(args: { message: object, attachment: object, url: string }) => void} [props.onOpenImage]
 * @param {boolean} [props.isOffline]
 */
export default function MessageBubble({
  message,
  isOwn,
  showAuthor = false,
  status = MESSAGE_STATUS.SENT,
  canRetry = false,
  onRetry,
  day,
  context,
  linkPreviewUnavailable = false,
  onLongPress,
  isPinned = false,
  editExpired = false,
  onSendAsNew,
  onDismissEditExpired,
  deletionRefusal,
  onOpenInfo,
  showDelivery = true,
  onToggleReaction,
  onOpenReactions,
  onJumpToReply,
  onOpenThread,
  onOpenImage,
  isOffline = false,
}) {
  const authorName = isOwn ? "Você" : counterpartNameOf(message.author);
  const inactiveAuthor = message.author?.status === "inactive";
  const time = formatMessageTime(message.createdAt);
  const isSending = status === MESSAGE_STATUS.SENDING;
  const isWaiting = status === MESSAGE_STATUS.WAITING;
  const isFailed = status === MESSAGE_STATUS.FAILED;
  const withAvatar = showAuthor && !isOwn;
  const authorColor = withAvatar ? { color: authorColorOf(message.author?.id) } : null;
  const notice = messageNoticeOf(message);
  const Bubble = onLongPress && !notice ? Pressable : View;
  const isEdited = isEditedMessage(message);
  const marks = viewerMarksOf(message);
  const onBubble = isOwn && !isStickerMessage(message);
  const markColor = onBubble ? colors.palette.primary[100] : colors.palette.grey[500];
  // SPEC-029: o anexo em envio mostra o andamento no balão e a hora com o relógio (CHAT 29.04).
  const isAttachment = isAttachmentMessage(message);
  const sendingLabel = isAttachment ? time : "Enviando…";
  const pendingLabel = isSending ? sendingLabel : isWaiting ? "Esperando a internet" : null;
  const rejectionText =
    message.rejection?.text ??
    (isOwn && attachmentsOf(message).some(isRejected) ? ATTACHMENT_ERROR_TEXT.REJECTED : null);
  const delivery =
    showDelivery && isOwn && status === MESSAGE_STATUS.SENT ? DELIVERY_INDICATORS[message.deliveryStatus] ?? null : null;
  let situation = [day, time].filter(Boolean).join(", ");
  if (isSending) situation = "enviando";
  else if (isWaiting) situation = "esperando a internet";
  else if (isFailed) situation = "não enviada";
  else if (isEdited) situation = `editada, ${situation}`;
  if (delivery) situation = `${situation}, ${delivery.label}`;
  const readSummary = delivery && onOpenInfo && !notice ? readSummaryOf(message) : null;
  const linkPreview = message.linkPreview ?? null;
  const previewLabel = linkPreview ? ` ${linkPreviewLabel(linkPreview)}.` : "";
  const link = firstLink(message.body ?? "") ?? linkPreview?.url ?? null;
  const previewWrap = linkPreview ? (isOwn ? styles.bubbleWithPreviewOwn : styles.bubbleWithPreviewReceived) : null;
  const inset = linkPreview && isOwn ? styles.insetWithPreview : null;
  const viewerId = context?.userId;
  const mentionsMe = !isOwn && mentionsViewer(message, viewerId);
  // SPEC-030 (T061): a figurinha fica sem balão, com a hora embaixo.
  const isSticker = isStickerMessage(message);
  const sticker = isSticker ? stickerOf(message.sticker?.id) : null;
  let spokenBody = isSticker ? `${STICKER_PREVIEW_TEXT} ${sticker?.name ?? ""}`.trim() : plainText(message.body);
  if (isAttachment) spokenBody = [spokenAttachmentOf(message), plainText(message.body ?? "")].filter(Boolean).join(". ");

  const replySeq = onJumpToReply ? replyJumpSeqOf(message.replyTo) : null;
  const replyLabel = replyQuoteLabelOf(message.replyTo);
  const bubbleActions = [
    ...(link ? [OPEN_LINK_ACTION] : []),
    ...(replySeq !== null ? [OPEN_REPLY_ACTION] : []),
  ];

  function handleAccessibilityAction(event) {
    const name = event?.nativeEvent?.actionName;
    if (name === OPEN_LINK_ACTION.name) openLink(link);
    if (name === OPEN_REPLY_ACTION.name && replySeq !== null) onJumpToReply(replySeq);
  }

  const row = (
    <View style={[styles.row, isOwn ? styles.rowOwn : styles.rowReceived]}>
      {withAvatar ? (
        <View
          style={inactiveAuthor && styles.inactiveAvatar}
          testID={inactiveAuthor ? "inactive-author-avatar" : undefined}
        >
          <Avatar colored name={message.author?.name} size={AVATAR_SIZE} uri={message.author?.photoUrl} />
        </View>
      ) : null}
      <View style={[styles.column, isOwn ? styles.columnOwn : styles.columnReceived]}>
        {notice ? (
          <MessageNotice
            authorColor={authorColor?.color}
            authorName={withAvatar ? authorName : undefined}
            isOwn={isOwn}
            notice={notice}
            situation={[day, time].filter(Boolean).join(", ")}
            spokenAuthor={authorName}
            time={time}
          />
        ) : (
          <Bubble
            accessibilityActions={bubbleActions.length > 0 ? bubbleActions : undefined}
            accessibilityHint={onLongPress ? "Toque longo abre as ações da mensagem" : undefined}
            accessibilityLabel={`${authorName}: ${replyLabel ? `${replyLabel}. ` : ""}${spokenBody}.${previewLabel} ${situation}`}
            accessible
            onAccessibilityAction={bubbleActions.length > 0 ? handleAccessibilityAction : undefined}
            onLongPress={onLongPress}
            style={[
              styles.bubble,
              isOwn ? styles.bubbleOwn : styles.bubbleReceived,
              mentionsMe && styles.bubbleMentioned,
              previewWrap,
              isSticker && styles.stickerBubble,
              isAttachment && message.kind !== MESSAGE_KIND.AUDIO && styles.attachmentBubble,
            ]}
            testID={isSticker ? "sticker-message" : undefined}
          >
            {withAvatar ? (
              <Text numberOfLines={1} style={[styles.author, authorColor, inset]}>
                {authorName}
              </Text>
            ) : null}
            {message.replyTo ? (
              <ReplyQuote isOwn={isOwn} onJump={onJumpToReply} replyTo={message.replyTo} />
            ) : null}
            {linkPreview ? (
              <LinkPreviewCard
                context={context}
                deferImageUntilInteraction={arrivedByRealtime(message)}
                onPress={link ? () => openLink(link) : undefined}
                preview={linkPreview}
                tone={isOwn ? LINK_PREVIEW_CARD_TONES.OWN : LINK_PREVIEW_CARD_TONES.RECEIVED}
                variant={LINK_PREVIEW_CARD_VARIANTS.BUBBLE}
              />
            ) : null}
            {isAttachment ? (
              <>
                <AttachmentBubble
                  context={context}
                  isOffline={isOffline}
                  isOwn={isOwn}
                  message={message}
                  onOpenImage={onOpenImage ? (args) => onOpenImage({ message, ...args }) : undefined}
                  status={status}
                />
                {message.body ? (
                  <FormattedText
                    style={[styles.body, isOwn ? styles.bodyOwn : styles.bodyReceived, styles.caption]}
                    text={message.body}
                    tone={isOwn ? FORMATTED_TEXT_TONES.OWN : FORMATTED_TEXT_TONES.RECEIVED}
                  />
                ) : null}
              </>
            ) : isSticker ? (
              sticker ? (
                <StickerImage size={STICKER_SIZE} source={sticker.source} />
              ) : (
                <Text style={[styles.body, styles.bodyReceived]}>{STICKER_PREVIEW_TEXT}</Text>
              )
            ) : (
              <FormattedText
                style={[styles.body, isOwn ? styles.bodyOwn : styles.bodyReceived, inset]}
                text={markMentions(message.body, message.mentions, viewerId)}
                tone={isOwn ? FORMATTED_TEXT_TONES.OWN : FORMATTED_TEXT_TONES.RECEIVED}
              />
            )}
            <View style={[styles.meta, inset, isAttachment && styles.attachmentMeta]}>
              {pendingLabel ? (
                <>
                  <Text style={[styles.time, isSticker ? styles.timeReceived : styles.timeOwn]}>{pendingLabel}</Text>
                  <Icon
                    color={isSticker ? colors.palette.grey[500] : colors.palette.primary[100]}
                    name="clock-outline"
                    size={12}
                  />
                </>
              ) : (
                <>
                  {isPinned ? <Icon accessibilityLabel="Fixada" color={markColor} name="pin-fill" size={14} /> : null}
                  {marks.favorite ? (
                    <Icon accessibilityLabel="Favorita" color={markColor} name="star-fill" size={14} />
                  ) : null}
                  {marks.categories.length > 0 ? (
                    <Icon accessibilityLabel="Categorizada" color={markColor} name="bookmark-fill" size={14} />
                  ) : null}
                  {isEdited ? (
                    <Text style={[styles.time, onBubble ? styles.timeOwn : styles.timeReceived]}>editada</Text>
                  ) : null}
                  <Text style={[styles.time, onBubble ? styles.timeOwn : styles.timeReceived]}>{time}</Text>
                  {delivery ? (
                    <Icon
                      color={onBubble || delivery.color === READ_ICON_COLOR ? delivery.color : colors.palette.grey[500]}
                      name={delivery.icon}
                      size={16}
                      testID="delivery-indicator"
                    />
                  ) : null}
                </>
              )}
            </View>
          </Bubble>
        )}
        {!notice ? (
          <ReactionBar
            isOwn={isOwn}
            onOpenList={onOpenReactions}
            onToggle={onToggleReaction}
            reactions={message.reactions}
          />
        ) : null}
        {!notice && onOpenThread ? <ThreadBadge message={message} onPress={onOpenThread} /> : null}
        {rejectionText && (isFailed || !message.rejection) ? (
          <View accessibilityLiveRegion="polite" style={styles.failure} testID="attachment-rejection">
            <Icon color={colors.palette.red[700]} name="alert-circle" size={16} />
            <Text style={styles.failureText}>{rejectionText}</Text>
          </View>
        ) : null}
        {isFailed && !message.rejection ? (
          <View accessibilityLiveRegion="polite" style={styles.failure}>
            <Icon color={colors.palette.red[700]} name="alert-circle" size={14} />
            <Text style={styles.failureText}>Não enviada</Text>
            {canRetry ? (
              <>
                <Text style={styles.failureText}>·</Text>
                <Pressable
                  accessibilityHint="Envia a mensagem de novo"
                  accessibilityLabel="Tentar novamente"
                  accessibilityRole="button"
                  hitSlop={8}
                  onPress={onRetry}
                >
                  <Text style={styles.retry}>Tentar novamente</Text>
                </Pressable>
              </>
            ) : null}
          </View>
        ) : null}
        {editExpired && !notice ? (
          <>
            <ChangeRefusal onDismiss={onDismissEditExpired} text={EDIT_EXPIRED_TEXT} />
            {onSendAsNew ? (
              <Pressable
                accessibilityHint="Envia o texto editado como uma mensagem nova; a original fica como estava"
                accessibilityLabel="Enviar como nova mensagem"
                accessibilityRole="button"
                hitSlop={14}
                onPress={onSendAsNew}
              >
                <Text style={styles.sendAsNew}>Enviar como nova mensagem</Text>
              </Pressable>
            ) : null}
          </>
        ) : null}
        {readSummary ? (
          <Pressable
            accessibilityHint="Abre as informações da mensagem"
            accessibilityLabel={readSummary}
            accessibilityRole="button"
            hitSlop={{ top: 12, bottom: 12, left: 8, right: 8 }}
            onPress={onOpenInfo}
            style={({ pressed }) => [styles.readSummary, pressed && styles.readSummaryPressed]}
          >
            <Icon color={colors.palette.grey[500]} name="eye" size={16} />
            <Text style={styles.readSummaryText}>{readSummary}</Text>
          </Pressable>
        ) : null}
        {deletionRefusal && !notice ? (
          <ChangeRefusal onDismiss={deletionRefusal.onDismiss} text={deletionRefusal.text} />
        ) : null}
      </View>
    </View>
  );

  if (!linkPreviewUnavailable) return row;

  return (
    <View style={styles.withNote}>
      {row}
      <Text style={styles.note}>{LINK_PREVIEW_UNAVAILABLE_NOTE}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  // Foto do autor inativado (CHAT 26.17 e 26.21).
  inactiveAvatar: { opacity: 0.5 },
  row: { flexDirection: "row", alignItems: "flex-end", gap: 8 },
  rowOwn: { justifyContent: "flex-end" },
  rowReceived: { justifyContent: "flex-start" },
  column: { maxWidth: BUBBLE_MAX_WIDTH, flexShrink: 1, gap: 4 },
  columnOwn: { alignItems: "flex-end" },
  columnReceived: { alignItems: "flex-start" },
  bubble: {
    paddingHorizontal: 12,
    paddingTop: 8,
    paddingBottom: 6,
    borderRadius: 16,
    gap: 2,
  },
  bubbleOwn: {
    borderBottomRightRadius: 4,
    backgroundColor: colors.palette.primary[600],
  },
  // Com prévia de link no balão enviado (CHAT 32.07 e 32.10): o cartão ocupa
  // o balão, a 4 pontos da borda, e o texto e a hora ficam a 12, como no
  // balão sem prévia.
  bubbleWithPreviewOwn: {
    width: BUBBLE_MAX_WIDTH,
    paddingHorizontal: 4,
    paddingTop: 4,
    gap: 6,
  },
  // No balão recebido (CHAT 32.10), o cartão fica dentro do espaço de 12.
  bubbleWithPreviewReceived: { width: BUBBLE_MAX_WIDTH, gap: 6 },
  insetWithPreview: { marginHorizontal: 8 },
  bubbleReceived: {
    borderBottomLeftRadius: 4,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  // Mensagem que menciona quem lê (CHAT 30.08).
  bubbleMentioned: {
    borderColor: colors.palette.yellow[600],
    backgroundColor: colors.palette.yellow[50],
  },
  author: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.semiBold,
    color: colors.palette.primary[600],
  },
  body: {
    fontSize: 16,
    lineHeight: 23,
    ...fontVariants.inter.regular,
  },
  bodyOwn: { color: colors.text.onBrand },
  bodyReceived: { color: colors.palette.grey[900] },
  meta: {
    flexDirection: "row",
    alignItems: "center",
    alignSelf: "flex-end",
    gap: 4,
  },
  time: {
    fontSize: 11,
    lineHeight: 16,
    ...fontVariants.inter.regular,
  },
  timeOwn: { color: colors.palette.primary[100] },
  timeReceived: { color: colors.palette.grey[500] },
  // SPEC-029: imagem e documento a 4 pontos da borda do balão (CHAT 29.04 a 29.07).
  attachmentBubble: { paddingHorizontal: 4, paddingTop: 4, paddingBottom: 6, gap: 4 },
  caption: { paddingHorizontal: 8 },
  attachmentMeta: { paddingHorizontal: 8 },
  // A figurinha sem fundo nem cantos de balão (CHAT 30.22).
  stickerBubble: { paddingHorizontal: 0, paddingTop: 0, paddingBottom: 0, gap: 4, backgroundColor: "transparent" },
  failure: { flexDirection: "row", alignItems: "center", gap: 4 },
  // Nota "Sem prévia" (CHAT 32.08): linha própria abaixo do balão, à esquerda.
  withNote: { gap: 8 },
  note: {
    fontSize: 11,
    lineHeight: 16,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  failureText: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.medium,
    color: colors.palette.red[700],
  },
  // "Enviar como nova mensagem" (CHAT 31.07).
  sendAsNew: {
    fontSize: 13,
    ...fontVariants.inter.semiBold,
    color: colors.palette.primary[600],
    textAlign: "right",
  },
  // Resumo de leitura no grupo (CHAT 25.04), com a área de toque de 44.
  readSummary: { flexDirection: "row", alignItems: "center", gap: 4 },
  readSummaryPressed: { opacity: 0.72 },
  readSummaryText: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.medium,
    color: colors.palette.grey[500],
  },
  retry: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.bold,
    color: colors.palette.primary[600],
  },
});
