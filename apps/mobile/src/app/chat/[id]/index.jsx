import { router, useFocusEffect, useLocalSearchParams } from "expo-router";
import { useCallback, useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import { BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import SkeletonList from "@/components/ui/SkeletonList";
import { ChatLoadFailure } from "@/features/chat/components/ChatLoadStates";
import { FloatingNotice, OfflineBanner } from "@/features/chat/components/ChatParts";
import Composer from "@/features/chat/components/Composer";
import ConversationHeader, {
  ConversationHeaderPlaceholder,
} from "@/features/chat/components/ConversationHeader";
import ConversationIcon from "@/features/chat/components/ConversationIcon";
import MessageArea from "@/features/chat/components/MessageArea";
import { AuthorizeBanner, RequestFooter } from "@/features/chat/components/RequestParts";
import {
  CANNOT_WRITE_NOTICE,
  composerStateOf,
  CONVERSATION_KIND,
  conversationKindOf,
  describeConversation,
  DETAIL_SEPARATOR,
  firstNameOf,
  loadFailureOf,
  removedNoticeOf,
} from "@/features/chat/conversation-presentation";
import { CREATE_KIND, hasParticipantHistory, historyNoticesOf } from "@/features/chat/group-model";
import { SEND_REFUSAL } from "@/features/chat/message-model";
import { setOpenConversation } from "@/features/chat/open-conversation";
import {
  ACCEPTED_NOTICE,
  archiveConfirmationOf,
  authorizeContinuationOf,
  continuationAuthorizedOf,
  deleteConfirmationOf,
  INACTIVE_SENDER_LOCK,
  inactiveSenderNoticeOf,
  isRequest,
  isRestrictedCounterpart,
  requestActionsOf,
  requestIntroOf,
  RESTRICTED_SUBTITLE,
  restrictedReadOnlyOf,
} from "@/features/chat/request-model";
import useConversationMessages, { LOAD_STATUS } from "@/features/chat/useConversationMessages";
import useRealtimeStatus from "@/features/chat/useRealtimeStatus";
import useServiceContext from "@/features/users/useServiceContext";
import useBackTo from "@/hooks/useBackTo";
import useServiceLoad from "@/hooks/useServiceLoad";
import {
  acceptConversationRequest,
  archiveConversationRequest,
  authorizeConversationContinuation,
  deleteConversationRequest,
  getConversation,
  listConversationHistory,
} from "@/services/chat/chat-service";
import { markUserInteraction } from "@/services/chat/realtime/user-activity";
import { colors, fontVariants, typography } from "@/theme";

// Aviso de quem acabou de criar o grupo ou o canal (CHAT 22.10).
const CREATED_NOTICES = Object.freeze({
  [CREATE_KIND.GROUP]: "Grupo criado. Os participantes já podem conversar.",
  [CREATE_KIND.CHANNEL]: "Canal criado. Os participantes já podem ler as mensagens.",
});

// Sem conexão na conversa (cenário 3.1; CHAT 24.09). Os textos do frame sobre
// enviar quando a conexão voltar não valem: o aplicativo não reenvia sozinho
// (pesquisa, R15).
const OFFLINE_NOTICE = "Sem conexão.";
const OFFLINE_SUBTITLE = "Sem conexão";

/**
 * Conversa (SPEC-022, história 2; SPEC-024; CHAT 22.10, 22.18 a 22.20, 22.25,
 * 22.28 e 24.01 a 24.10): cabeçalho, área das mensagens e, no rodapé, o campo
 * de escrever ou o aviso com o cadeado.
 *
 * O campo de escrever aparece só com `viewer.canPublish` e sem `readOnly`; no
 * lugar dele, o aviso diz por que a pessoa só lê. As duas decisões são do
 * Serviço de Chat; a tela só as mostra (princípio VIII).
 *
 * As mensagens vêm de `useConversationMessages`: a carga ao abrir, as novas
 * pela conexão em tempo real e o envio, com "Enviando…" e "Não enviada". A
 * recusa do envio troca o campo pelo aviso: 404, a pessoa não participa mais;
 * 403 ou 409, não pode escrever, e a conversa é buscada de novo para mostrar o
 * motivo quando ele existe (T055).
 *
 * No grupo e no canal manual, o cabeçalho abre o detalhe (participantes, dono e
 * ações), e a área das mensagens mostra também os avisos do histórico da
 * conversa (`listConversationHistory`): a criação, quem foi adicionado e quem
 * saiu (cenário 3.5, CHAT 22.10 e 22.28). Uma falha no histórico não impede a
 * leitura da conversa: os avisos só não aparecem. Logo depois da criação
 * (`?created=group|channel`), o aviso flutuante confirma que deu certo.
 *
 * Enquanto a conexão em tempo real está fora, a faixa de sem conexão aparece
 * no topo e o cabeçalho diz "Sem conexão" (CHAT 24.09); quando ela volta, o
 * aviso flutuante "Conectado de novo." (CHAT 24.10).
 *
 * SPEC-023: com `viewer.requestStatus`, a conversa é uma solicitação e, no
 * lugar do campo de escrever, mostra aceitar, arquivar e excluir, com a
 * confirmação antes de arquivar e de excluir (CHAT 23.07 a 23.10); com quem
 * enviou inativado, só excluir (CHAT 23.13). Com `viewer.publishRestriction`,
 * a conversa fica só leitura pelo perfil restrito do colega (CHAT 23.16); com
 * `viewer.canAuthorizeContinuation`, a pessoa restrita vê a faixa para
 * autorizar a continuação (CHAT 23.17 e 23.18). Sem conexão, essas ações ficam
 * bloqueadas (CHAT 23.20).
 */
export default function ConversationScreen() {
  const { id, created } = useLocalSearchParams();
  const conversationId = Array.isArray(id) ? id[0] : id;
  const createdKind = Array.isArray(created) ? created[0] : created;
  const context = useServiceContext();
  const leave = useBackTo("/chat");
  const [createdNotice, setCreatedNotice] = useState(CREATED_NOTICES[createdKind] ?? null);
  const hideCreatedNotice = useCallback(() => setCreatedNotice(null), []);
  const { isOffline, reconnectedNotice, hideReconnectedNotice } = useRealtimeStatus();
  const [requestNotice, setRequestNotice] = useState(null);
  const hideRequestNotice = useCallback(() => setRequestNotice(null), []);
  const [confirming, setConfirming] = useState(null);
  const [isActing, setIsActing] = useState(false);
  // Aviso na conversa depois de autorizar a continuação (CHAT 23.18); fica só
  // nesta tela, porque o servidor não guarda a autorização no histórico.
  const [authorizedAt, setAuthorizedAt] = useState(null);

  // A cada foco: a participação e a publicação podem mudar enquanto a conversa
  // fica fechada (transferência, liberação no canal manual).
  const { data: conversation, error, isLoading, reload } = useServiceLoad(
    useCallback(() => getConversation(conversationId, context), [context, conversationId]),
    { onFocus: true },
  );
  const showsHistory = Boolean(conversation) && hasParticipantHistory(conversation);
  const { data: history } = useServiceLoad(
    useCallback(() => listConversationHistory(conversationId, {}, context), [context, conversationId]),
    { enabled: showsHistory, onFocus: true },
  );

  // Na recusa 403 ou 409, a conversa traz o motivo, quando há um. Na 404, a
  // conversa não é mais da pessoa: buscá-la de novo só trocaria a tela pela de
  // conversa não encontrada, e o aviso no rodapé já diz o que houve.
  const handleRefusal = useCallback(
    (refusal) => {
      if (refusal === SEND_REFUSAL.CANNOT_WRITE) reload();
    },
    [reload],
  );
  const messages = useConversationMessages(conversationId, context, { onRefusal: handleRefusal });

  // A conversa aberta não fica como não lida na lista, e abri-la conta como
  // interação para a conexão em tempo real (pesquisa, R9; ADR-043, item 4).
  useFocusEffect(
    useCallback(() => {
      markUserInteraction();

      return setOpenConversation(conversationId);
    }, [conversationId]),
  );

  // Uma nova busca da conversa já aberta, como a da recusa 403 ou 409, mantém
  // a conversa na tela até a resposta chegar.
  if (error || !conversation) {
    return (
      <View style={styles.screen}>
        <ConversationHeaderPlaceholder onBack={leave} />
        <ScrollView contentContainerStyle={styles.stateContent}>
          {isLoading ? (
            <SkeletonList count={3} label="Carregando conversa…" />
          ) : (
            <ChatLoadFailure
              errorTitle="Não foi possível carregar a conversa"
              failure={loadFailureOf(error)}
              onBack={leave}
              onRetry={reload}
            />
          )}
        </ScrollView>
      </View>
    );
  }

  const isDirect = conversationKindOf(conversation) === CONVERSATION_KIND.DIRECT;
  const { canWrite, lockNotice: baseLockNotice } = composerStateOf(conversation);
  const requestActions = requestActionsOf(conversation);
  const isRestricted = isDirect && !conversation.readOnly && isRestrictedCounterpart(conversation);
  // A faixa do CHAT 23.17 é da conversa que já existia: na conversa ainda sem
  // mensagens vale o convite do CHAT 24.03, e a primeira mensagem da pessoa
  // restrita já autoriza a continuação no servidor (pesquisa da SPEC-023, R8).
  const canAuthorize =
    isDirect && Boolean(conversation.viewer?.canAuthorizeContinuation) && messages.messages.length > 0;
  const restricted = isRestricted ? restrictedReadOnlyOf(conversation) : null;
  const authorize = canAuthorize ? authorizeContinuationOf(conversation) : null;
  const lockNotice = restricted?.lock ?? baseLockNotice;
  const notices = [
    ...(showsHistory ? historyNoticesOf(history?.items, conversation, new Date(), context.userId) : []),
    ...statusNoticesOf(conversation, messages.messages, { restricted, authorize, authorizedAt }),
  ];
  // O detalhe existe para grupos e canais; a conversa 1 pra 1 não tem.
  const openDetails = isDirect
    ? undefined
    : () => router.push(`/chat/${encodeURIComponent(conversationId)}/details`);

  async function runRequestAction(action, onDone) {
    setIsActing(true);
    try {
      await action(conversationId, context);
      onDone();
    } catch {
      // O frame não desenha a falha da ação: a conversa é buscada de novo, e o
      // rodapé mostra o que vale agora.
      reload();
    } finally {
      setIsActing(false);
    }
  }

  function accept() {
    runRequestAction(acceptConversationRequest, () => {
      setRequestNotice(ACCEPTED_NOTICE);
      reload();
    });
  }

  function confirmRequestAction() {
    const action = confirming === "delete" ? deleteConversationRequest : archiveConversationRequest;

    return runRequestAction(action, () => router.replace("/chat/requests"));
  }

  function authorizeContinuation() {
    runRequestAction(authorizeConversationContinuation, () => {
      const authorized = continuationAuthorizedOf(conversation);
      setAuthorizedAt(new Date().toISOString());
      setRequestNotice(authorized.toast);
      reload();
    });
  }

  let footerNotice = null;
  if (requestActions) {
    // A solicitação troca o rodapé inteiro pelas ações (CHAT 23.07 e 23.13).
  } else if (messages.refusal === SEND_REFUSAL.REMOVED) {
    footerNotice = { icon: "logout", text: removedNoticeOf(conversation) };
  } else if (messages.refusal === SEND_REFUSAL.CANNOT_WRITE) {
    // O aviso neutro só quando a conversa não diz o motivo (pendente com a UX/UI).
    footerNotice = { icon: "lock", text: lockNotice ?? CANNOT_WRITE_NOTICE };
  } else if (lockNotice) {
    footerNotice = { icon: "lock", text: lockNotice };
  }
  const showsComposer = canWrite && !messages.refusal && !requestActions;

  const floatingNotice = createdNotice ?? requestNotice ?? reconnectedNotice;
  const hideFloatingNotice = createdNotice
    ? hideCreatedNotice
    : requestNotice
      ? hideRequestNotice
      : hideReconnectedNotice;
  const confirmation =
    confirming === "delete"
      ? deleteConfirmationOf(conversation)
      : confirming === "archive"
        ? archiveConfirmationOf(conversation)
        : null;
  let subtitle = isOffline ? OFFLINE_SUBTITLE : undefined;
  if (!subtitle && isRestricted) {
    subtitle = [conversation.counterpart?.jobTitle?.name, RESTRICTED_SUBTITLE].filter(Boolean).join(DETAIL_SEPARATOR);
  }

  return (
    <View style={styles.screen}>
      <ConversationHeader
        conversation={conversation}
        onBack={leave}
        onOpenDetails={openDetails}
        subtitle={subtitle}
      />
      {isOffline ? <OfflineBanner message={OFFLINE_NOTICE} /> : null}
      <View style={styles.body}>
        {messages.status === LOAD_STATUS.ERROR ? (
          <ScrollView contentContainerStyle={styles.stateContent}>
            <ChatLoadFailure
              errorTitle="Não foi possível carregar as mensagens"
              failure={loadFailureOf(messages.error)}
              onBack={leave}
              onRetry={messages.reload}
            />
          </ScrollView>
        ) : (
          <MessageArea
            empty={
              isDirect && showsComposer && !canAuthorize ? <DirectEmpty conversation={conversation} /> : undefined
            }
            isLoading={messages.isLoading}
            messages={messages.messages}
            notices={notices}
            onRetry={messages.retry}
            pending={messages.pending}
            showAuthors={!isDirect}
            viewerId={context.userId}
          />
        )}
        <FloatingNotice message={floatingNotice} onHide={hideFloatingNotice} />
      </View>
      {footerNotice ? (
        <View accessibilityLiveRegion="polite" style={styles.lock}>
          <Icon color={colors.icon.muted} name={footerNotice.icon} size={18} />
          <Text style={styles.lockText}>{footerNotice.text}</Text>
        </View>
      ) : null}
      {requestActions ? (
        <RequestFooter
          actions={requestActions}
          disabled={isOffline || isActing}
          intro={requestIntroOf(conversation)}
          lock={conversation.readOnly ? INACTIVE_SENDER_LOCK : null}
          onAccept={accept}
          onArchive={() => setConfirming("archive")}
          onDelete={() => setConfirming("delete")}
        />
      ) : null}
      {authorize && showsComposer ? (
        <AuthorizeBanner
          actionLabel={authorize.action}
          busy={isActing}
          disabled={isOffline || isActing}
          message={authorize.banner}
          onPress={authorizeContinuation}
        />
      ) : null}
      {showsComposer ? <Composer onSend={messages.send} /> : null}
      <AppModal
        description={confirmation?.description}
        iconColor={confirming === "delete" ? colors.status.danger : colors.brand.primary}
        iconName={confirming === "delete" ? "trash" : "archive"}
        iconSize={40}
        onRequestClose={() => setConfirming(null)}
        primaryAction={{
          buttonStyle: confirming === "delete" ? BUTTON_STYLES.DANGER : BUTTON_STYLES.PRIMARY,
          label: confirming === "delete" ? "Sim, excluir" : "Arquivar",
          onPress: confirmRequestAction,
        }}
        secondaryAction={{ label: "Cancelar" }}
        title={confirmation?.title}
        visible={Boolean(confirming)}
      />
    </View>
  );
}

/**
 * Avisos de situação na conversa 1 pra 1, sem data no servidor: o colega
 * inativado, depois da última mensagem (CHAT 23.13); o perfil restrito e a
 * autorização, em "Hoje" (CHAT 23.16 a 23.18).
 */
function statusNoticesOf(conversation, messages, { restricted, authorize, authorizedAt }) {
  const notices = [];
  const now = new Date().toISOString();
  const last = messages?.[messages.length - 1]?.createdAt;

  if (isRequest(conversation) && conversation.readOnly) {
    const at = last ? new Date(Date.parse(last) + 1).toISOString() : now;
    notices.push({ id: "status-inactive", icon: "info", text: inactiveSenderNoticeOf(conversation), occurredAt: at });
  }
  if (restricted) {
    notices.push({ id: "status-restricted", icon: "shield-check", text: restricted.notice, occurredAt: now });
  }
  if (authorize || authorizedAt) {
    notices.push({
      id: "status-restricted-self",
      icon: "shield-check",
      text: authorizeContinuationOf(conversation).notice,
      occurredAt: authorizedAt ? new Date(Date.parse(authorizedAt) - 1).toISOString() : now,
    });
  }
  if (authorizedAt) {
    notices.push({
      id: "status-authorized",
      icon: "check-circle",
      text: continuationAuthorizedOf(conversation).notice,
      occurredAt: authorizedAt,
    });
  }

  return notices;
}

/** Conversa 1 pra 1 sem mensagens: o convite para começar (CHAT 24.03). */
function DirectEmpty({ conversation }) {
  const presentation = describeConversation(conversation);
  const firstName = firstNameOf(conversation.counterpart?.name ?? presentation.title);

  return (
    <View style={styles.empty}>
      <ConversationIcon presentation={presentation} size={64} />
      <Text style={styles.emptyTitle}>{`Comece a conversa com ${firstName}`}</Text>
      <Text style={styles.emptyText}>Escreva a primeira mensagem abaixo.</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  body: { flex: 1 },
  stateContent: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    padding: 16,
  },
  empty: { alignItems: "center", gap: 8, paddingHorizontal: 24 },
  emptyTitle: {
    marginTop: 8,
    fontSize: 16,
    lineHeight: 22,
    ...fontVariants.inter.bold,
    color: colors.text.heading,
    textAlign: "center",
  },
  emptyText: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
    textAlign: "center",
  },
  // Aviso no lugar do campo de escrever (CHAT 22.18).
  lock: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 12,
    paddingHorizontal: 16,
    paddingVertical: 14,
    borderTopWidth: 1,
    borderTopColor: colors.border.subtle,
    backgroundColor: colors.surface.default,
  },
  lockText: {
    ...typography.small,
    ...fontVariants.inter.regular,
    flex: 1,
    color: colors.text.secondary,
  },
});
