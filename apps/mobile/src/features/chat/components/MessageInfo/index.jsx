import { Fragment } from "react";
import { StyleSheet, Text, View } from "react-native";
import Avatar from "@/components/ui/Avatar";
import Icon from "@/components/ui/Icon";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import { Caption, ListCard, OfflineBanner, SectionLabel } from "@/features/chat/components/ChatParts";
import MessageBubble from "@/features/chat/components/MessageBubble";
import {
  formatReceiptTime,
  MESSAGE_INFO_FOOTER,
  MESSAGE_INFO_OFFLINE_NOTICE,
  messageInfoSectionsOf,
} from "@/features/chat/message-info-model";
import { MESSAGE_INFO_STATUS } from "@/features/chat/useMessageInfo";
import { colors, fontVariants } from "@/theme";

// Textos dos frames CHAT 25.10 e 25.12.
export const MESSAGE_INFO_ERROR_TITLE = "Não foi possível carregar as informações";
export const MESSAGE_INFO_ERROR_DESCRIPTION = "Confira sua internet e tente novamente.";
export const MESSAGE_INFO_OFFLINE_TITLE = "Sem conexão";
export const MESSAGE_INFO_OFFLINE_DESCRIPTION =
  "Não foi possível carregar as informações. Verifique sua internet e tente de novo.";
export const MESSAGE_INFO_RETRY_LABEL = "Tentar de novo";

/**
 * Conteúdo de "Informações da mensagem" (SPEC-025, T048 e T049), abaixo do
 * cabeçalho da página:
 *
 * - `loading` (CHAT 25.06): "LIDA POR" e "ENTREGUE A" com linhas em esqueleto;
 * - `ready` (CHAT 25.05): "LIDA POR · N" e "ENTREGUE A · N", com o ícone e a
 *   hora de cada pessoa, e, abaixo, "AINDA NÃO RECEBEU · N", só com a foto e o
 *   nome (DEC-085 q2). Seção sem pessoas não aparece. No fim, o rodapé;
 * - `error` (CHAT 25.10) e `offline` (CHAT 25.12): o cartão com "Tentar de
 *   novo", que chama `onRetry`;
 * - `showsOfflineNotice` (CHAT 25.11): o aviso de sem conexão acima da
 *   mensagem, com a lista que já estava na tela.
 *
 * A mensagem (`message`) aparece no topo quando a tela a tem.
 *
 * @param {object} props
 * @param {"loading" | "ready" | "error" | "offline"} props.status
 * @param {object | null} [props.info] `MessageInfo` de `getMessageInfo`.
 * @param {object | null} [props.message] a mensagem, para o balão.
 * @param {boolean} [props.showsOfflineNotice]
 * @param {() => void} [props.onRetry]
 * @param {Date} [props.now] só para os testes.
 */
export default function MessageInfo({ status, info, message, showsOfflineNotice = false, onRetry, now }) {
  return (
    <View style={styles.content}>
      {showsOfflineNotice ? <OfflineBanner message={MESSAGE_INFO_OFFLINE_NOTICE} /> : null}
      {message ? <MessageBubble isOwn message={message} /> : null}
      <Body info={info} now={now} onRetry={onRetry} status={status} />
    </View>
  );
}

function Body({ status, info, onRetry, now }) {
  if (status === MESSAGE_INFO_STATUS.LOADING) {
    return (
      <View accessibilityLabel="Carregando informações da mensagem" accessibilityState={{ busy: true }} style={styles.content}>
        <SectionLabel>LIDA POR</SectionLabel>
        <ListCard style={styles.list}>
          <LoadingRows count={2} />
        </ListCard>
        <SectionLabel>ENTREGUE A</SectionLabel>
        <ListCard style={styles.list}>
          <LoadingRows count={1} />
        </ListCard>
      </View>
    );
  }
  if (status === MESSAGE_INFO_STATUS.ERROR || status === MESSAGE_INFO_STATUS.OFFLINE) {
    const isOffline = status === MESSAGE_INFO_STATUS.OFFLINE;

    return (
      <StateCard
        action={{ label: MESSAGE_INFO_RETRY_LABEL, onPress: onRetry }}
        description={isOffline ? MESSAGE_INFO_OFFLINE_DESCRIPTION : MESSAGE_INFO_ERROR_DESCRIPTION}
        icon={isOffline ? "wifi-off" : "alert-circle"}
        title={isOffline ? MESSAGE_INFO_OFFLINE_TITLE : MESSAGE_INFO_ERROR_TITLE}
        tone={STATE_CARD_TONES.WARNING}
        variant="frame"
      />
    );
  }

  const sections = messageInfoSectionsOf(info);

  return (
    <View style={styles.content}>
      <RecipientSection label="LIDA POR" now={now} recipients={sections.read} withTime="read" />
      <RecipientSection label="ENTREGUE A" now={now} recipients={sections.delivered} withTime="delivered" />
      <RecipientSection label="AINDA NÃO RECEBEU" now={now} recipients={sections.notReceived} />
      <Caption>{MESSAGE_INFO_FOOTER}</Caption>
    </View>
  );
}

/** Uma seção do CHAT 25.05: o rótulo com a contagem e o cartão com as pessoas. */
function RecipientSection({ label, recipients, withTime, now }) {
  if (recipients.length === 0) return null;

  return (
    <>
      <SectionLabel>{`${label} · ${recipients.length}`}</SectionLabel>
      <ListCard style={styles.list}>
        {recipients.map((recipient, index) => (
          <Fragment key={recipient.profile?.id ?? index}>
            {index > 0 ? <View style={styles.divider} /> : null}
            <RecipientRow now={now} recipient={recipient} withTime={withTime} />
          </Fragment>
        ))}
      </ListCard>
    </>
  );
}

/**
 * Pessoa da lista (CHAT 25.05): foto, nome e, em "Lida por" e "Entregue a", o
 * ícone e a hora. Em "Ainda não recebeu", sem ícone nem hora (DEC-085 q2).
 */
function RecipientRow({ recipient, withTime, now }) {
  const name = recipient.profile?.name?.trim() || "Colega";
  const at = withTime === "read" ? recipient.readAt : withTime === "delivered" ? recipient.deliveredAt : null;
  const time = at ? formatReceiptTime(at, now) : "";
  const spoken = withTime === "read" ? `lida ${time}` : withTime === "delivered" ? `entregue ${time}` : "ainda não recebeu";

  return (
    <View accessibilityLabel={`${name}, ${spoken}`} accessible style={styles.row}>
      <Avatar colored name={name} size={40} uri={recipient.profile?.photoUrl} />
      <Text numberOfLines={1} style={styles.name}>
        {name}
      </Text>
      {time ? (
        <View style={styles.time}>
          <Icon
            color={withTime === "read" ? colors.palette.green[600] : colors.palette.grey[500]}
            name="check-check"
            size={16}
          />
          <Text style={styles.timeText}>{time}</Text>
        </View>
      ) : null}
    </View>
  );
}

/** Linhas em esqueleto do CHAT 25.06. */
function LoadingRows({ count }) {
  return Array.from({ length: count }, (_, index) => (
    <Fragment key={`loading-${index}`}>
      {index > 0 ? <View style={styles.divider} /> : null}
      <View importantForAccessibility="no-hide-descendants" style={styles.row} testID="message-info-loading-row">
        <View style={styles.loadingAvatar} />
        <View style={styles.loadingTexts}>
          <View style={styles.loadingLineStrong} />
          <View style={styles.loadingLineSoft} />
        </View>
      </View>
    </Fragment>
  ));
}

// Valores do CHAT 25.05 e 25.06.
const styles = StyleSheet.create({
  content: { gap: 16 },
  list: { paddingVertical: 4 },
  divider: { height: 1, backgroundColor: colors.palette.grey[200] },
  row: { flexDirection: "row", alignItems: "center", gap: 12, paddingVertical: 12 },
  name: {
    flex: 1,
    fontSize: 16,
    lineHeight: 23,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[900],
  },
  time: { flexDirection: "row", alignItems: "center", gap: 6 },
  timeText: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.medium,
    color: colors.palette.grey[600],
  },
  loadingAvatar: { width: 40, height: 40, borderRadius: 20, backgroundColor: colors.palette.grey[200] },
  loadingTexts: { gap: 6 },
  loadingLineStrong: { width: 140, height: 12, borderRadius: 6, backgroundColor: colors.palette.grey[200] },
  loadingLineSoft: { width: 90, height: 10, borderRadius: 6, backgroundColor: colors.palette.grey[200] },
});
