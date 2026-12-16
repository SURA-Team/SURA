import { router, useFocusEffect, useLocalSearchParams } from "expo-router";
import { useCallback, useMemo, useState } from "react";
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
import MessageActions from "@/features/chat/components/MessageActions";
import useMessageChangeActions, {
  CHANGE_SECTION_ID,
  offlineNoticeOfSection,
} from "@/features/chat/components/MessageActions/change-sections";
import useSavedMessageActions from "@/features/chat/components/MessageActions/saved-sections";
import MessageBubble from "@/features/chat/components/MessageBubble";
import PinnedBanner from "@/features/chat/components/PinnedBanner";
import {
  CANNOT_WRITE_NOTICE,
  composerStateOf,
  CONVERSATION_KIND,
  conversationKindOf,
  describeConversation,
  firstNameOf,
  loadFailureOf,
  removedNoticeOf,
} from "@/features/chat/conversation-presentation";
import { CREATE_KIND, hasParticipantHistory, historyNoticesOf } from "@/features/chat/group-model";
import { deletionConnectionErrorOf, deletionRefusalOf } from "@/features/chat/message-change-feedback";
import { SEND_REFUSAL } from "@/features/chat/message-model";
import { setOpenConversation } from "@/features/chat/open-conversation";
import useConversationMessages, { LOAD_STATUS } from "@/features/chat/useConversationMessages";
import useFavoriteMessage from "@/features/chat/useFavoriteMessage";
import usePinnedMessages from "@/features/chat/usePinnedMessages";
import useMessageDeletion, { DELETION_KIND } from "@/features/chat/useMessageDeletion";
import useMessageEditDraft from "@/features/chat/useMessageEditDraft";
import useRealtimeStatus from "@/features/chat/useRealtimeStatus";
import useServiceContext from "@/features/users/useServiceContext";
import useBackTo from "@/hooks/useBackTo";
import useServiceLoad from "@/hooks/useServiceLoad";
import { getConversation, listConversationHistory } from "@/services/chat/chat-service";
import { markUserInteraction } from "@/services/chat/realtime/user-activity";
import { colors, fontVariants, typography } from "@/theme";

// Aviso de quem acabou de criar o grupo ou o canal (CHAT 22.10).
const CREATED_NOTICES = Object.freeze({
  [CREATE_KIND.GROUP]: "Grupo criado. Os participantes já podem conversar.",
  [CREATE_KIND.CHANNEL]: "Canal criado. Os participantes já podem ler as mensagens.",
});

// Sem conexão na conversa (cenário 3.1; CHAT 24.09): as mensagens escritas
// esperam a internet e são enviadas sozinhas quando ela volta (DEC-111, que
// substitui a DEC-050 q1).
const OFFLINE_NOTICE = "Sem internet. As mensagens serão enviadas quando a internet voltar.";
const OFFLINE_SUBTITLE = "Aguardando conexão";

// Edição salva (SPEC-031, CHAT 31.06).
const EDITED_NOTICE = "Mensagem editada.";

// Confirmação da exclusão da própria mensagem (SPEC-031, T060; CHAT 31.08). A
// da remoção pela moderação (T071; CHAT 31.09) fica em `deletionConfirmationOf`.
const DELETE_CONFIRMATION = Object.freeze({
  iconName: "trash",
  title: "Excluir esta mensagem?",
  description: "Ela vira “Mensagem apagada” para todos. Não dá para desfazer.",
  confirmLabel: "Sim, excluir",
});

/**
 * Textos da confirmação (CHAT 31.08 e 31.09), ou `null` sem confirmação
 * aberta. Na remoção pela moderação (T071), o título diz o primeiro nome do
 * autor da mensagem.
 */
function deletionConfirmationOf(deletion, messages) {
  if (!deletion.isConfirming && !deletion.isDeleting) return null;
  if (deletion.kind === DELETION_KIND.DELETE) return DELETE_CONFIRMATION;
  if (deletion.kind !== DELETION_KIND.REMOVE) return null;

  const target = messages.find((item) => item.id === deletion.messageId);
  const firstName = firstNameOf(target?.author?.name) || "Colega";

  return {
    iconName: "shield-check",
    title: `Remover a mensagem de ${firstName}?`,
    description: "Ela vira “Removida pela moderação” para todos. A remoção fica registrada.",
    confirmLabel: "Sim, remover",
  };
}

/** Aviso do envio sozinho das mensagens que esperavam (CHAT 24.10). */
function flushedNoticeOf(count) {
  return count === 1
    ? "Internet de volta. 1 mensagem enviada."
    : `Internet de volta. ${count} mensagens enviadas.`;
}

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
 * no topo e o cabeçalho diz "Aguardando conexão" (CHAT 24.09). Quando ela
 * volta, as mensagens que esperavam são enviadas sozinhas, e o aviso flutuante
 * diz quantas foram (CHAT 24.10); sem mensagens esperando, o aviso é
 * "Conectado de novo.".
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
  const { hideFlushed } = messages;
  const hideFlushedAndReconnected = useCallback(() => {
    hideFlushed();
    hideReconnectedNotice();
  }, [hideFlushed, hideReconnectedNotice]);

  // Ações da mensagem no toque longo e modo de edição (SPEC-031, T022, T041 e
  // T042; CHAT 31.01 a 31.06 e 31.11).
  const [actionsMessage, setActionsMessage] = useState(null);
  const closeActions = useCallback(() => setActionsMessage(null), []);
  const [editedNotice, setEditedNotice] = useState(null);
  const hideEditedNotice = useCallback(() => setEditedNotice(null), []);
  const { applyUpdated } = messages;
  const handleEditSaved = useCallback(
    (message) => {
      applyUpdated(message);
      setEditedNotice(EDITED_NOTICE);
    },
    [applyUpdated],
  );
  const edit = useMessageEditDraft(conversationId, context, {
    send: messages.send,
    onSaved: handleEditSaved,
    onMessageGone: messages.refreshLatest,
    onRefusal: handleRefusal,
  });
  // Exclusão e remoção pela moderação, com a confirmação antes da chamada
  // (T060 e T071; CHAT 31.08 e 31.09). A recusa fica abaixo do balão (CHAT
  // 31.12 e 31.13), e a 403 ou 409 também busca a conversa de novo, para o
  // `viewer` atualizar as ações; a falha de rede fica na confirmação (31.14).
  const deletion = useMessageDeletion(conversationId, context, {
    onDeleted: applyUpdated,
    onMessageGone: messages.removeMessage,
    onRefusal: handleRefusal,
    onNotAllowed: reload,
  });
  const changeActions = useMessageChangeActions({
    message: actionsMessage,
    viewer: conversation?.viewer,
    viewerId: context.userId,
    onEdit: (message) => edit.start(message, conversation?.viewer),
    onDelete: (message) => deletion.request(message, conversation?.viewer),
    onRemove: (message) => deletion.request(message, conversation?.viewer),
  });
  const confirmation = deletionConfirmationOf(deletion, messages.messages);
  const confirmationError = deletionConnectionErrorOf(deletion);
  const refusal = deletionRefusalOf(deletion);
  const deletionRefusal = refusal ? { ...refusal, onDismiss: deletion.cancel } : undefined;
  // Fixadas no topo e ações desta spec no menu (SPEC-034, CHAT 34.01 a 34.05).
  const pinned = usePinnedMessages(conversationId, context, { conversation });
  const openPinnedList = useCallback(
    () => router.push(`/chat/${encodeURIComponent(conversationId)}/pinned`),
    [conversationId],
  );
  const favorite = useFavoriteMessage(conversationId, context, messages.patchMessage);
  const savedActions = useSavedMessageActions({
    conversation,
    pinned,
    favorite,
    onOpenPinnedList: openPinnedList,
    patchMessage: messages.patchMessage,
  });
  const pinnedMessageIds = useMemo(
    () => new Set(pinned.pinnedMessages.map((item) => item.message?.id)),
    [pinned.pinnedMessages],
  );
  // Um menu só (SPEC-034, T070; plano, N15): as seções desta spec e as da SPEC-031.
  const actionSections = [
    ...savedActions.sectionsFor(actionsMessage),
    ...changeActions.sectionsFor(actionsMessage),
  ];
  const changeSection = actionSections.find((section) => section.id === CHANGE_SECTION_ID);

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
  const { canWrite, lockNotice } = composerStateOf(conversation);
  const notices = showsHistory
    ? historyNoticesOf(history?.items, conversation, new Date(), context.userId)
    : [];
  // O detalhe existe para grupos e canais; a conversa 1 pra 1 não tem.
  const openDetails = isDirect
    ? undefined
    : () => router.push(`/chat/${encodeURIComponent(conversationId)}/details`);

  let footerNotice = null;
  if (messages.refusal === SEND_REFUSAL.REMOVED) {
    footerNotice = { icon: "logout", text: removedNoticeOf(conversation) };
  } else if (messages.refusal === SEND_REFUSAL.CANNOT_WRITE) {
    // O aviso neutro só quando a conversa não diz o motivo (pendente com a UX/UI).
    footerNotice = { icon: "lock", text: lockNotice ?? CANNOT_WRITE_NOTICE };
  } else if (lockNotice) {
    footerNotice = { icon: "lock", text: lockNotice };
  }
  const showsComposer = canWrite && !messages.refusal;

  // Durante o envio sozinho, o aviso de reconexão espera: no fim, vem o aviso
  // de quantas foram enviadas, que também cobre a reconexão.
  const flushedNotice = messages.flushed ? flushedNoticeOf(messages.flushed.count) : null;
  const waitsForFlush = messages.isWaiting || messages.isFlushing;
  const floatingNotice =
    createdNotice ?? editedNotice ?? flushedNotice ?? (waitsForFlush ? null : reconnectedNotice);
  let hideFloatingNotice = createdNotice ? hideCreatedNotice : hideFlushedAndReconnected;
  if (!createdNotice && editedNotice) hideFloatingNotice = hideEditedNotice;

  return (
    <View style={styles.screen}>
      <ConversationHeader
        conversation={conversation}
        onBack={leave}
        onOpenDetails={openDetails}
        subtitle={isOffline ? OFFLINE_SUBTITLE : undefined}
      />
      <PinnedBanner onPress={openPinnedList} pinnedMessages={pinned.pinnedMessages} />
      {isOffline ? (
        <OfflineBanner message={offlineNoticeOfSection(changeSection) ?? OFFLINE_NOTICE} />
      ) : null}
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
            context={context}
            empty={isDirect && showsComposer ? <DirectEmpty conversation={conversation} /> : undefined}
            isLoading={messages.isLoading}
            linkPreviewUnavailable={messages.linkPreviewUnavailable}
            messages={messages.messages}
            deletionRefusal={deletionRefusal}
            expiredEditMessageId={edit.expired?.messageId}
            notices={notices}
            onDismissExpiredEdit={edit.dismissExpired}
            onLongPressMessage={setActionsMessage}
            onRetry={messages.retry}
            onSendAsNew={edit.sendAsNew}
            pending={messages.pending}
            pinnedMessageIds={pinnedMessageIds}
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
      {showsComposer ? <Composer context={context} edit={edit} isOffline={isOffline} onSend={messages.send} /> : null}
      <MessageActions
        message={actionsMessage}
        onClose={closeActions}
        preview={
          actionsMessage ? (
            <MessageBubble
              context={context}
              isOwn={actionsMessage.author?.id === context.userId}
              isPinned={pinnedMessageIds.has(actionsMessage.id)}
              message={actionsMessage}
              showAuthor={!isDirect}
            />
          ) : null
        }
        sections={actionSections}
      />
      {savedActions.overlays}
      <AppModal
        description={confirmation?.description}
        // Círculo do "Pop-Up / Ícone do estado" (DEC-078 q7; CHAT 31.08 e 31.09).
        iconBackgroundColor={colors.palette.red[50]}
        iconColor={colors.palette.red[700]}
        iconName={confirmation?.iconName}
        iconSize={32}
        onRequestClose={deletion.cancel}
        primaryAction={{
          label: confirmation?.confirmLabel,
          buttonStyle: BUTTON_STYLES.DANGER,
          disabled: !deletion.canConfirm,
          // A confirmação fecha sozinha quando a exclusão termina; na falha de
          // rede, fica aberta para confirmar de novo.
          closeOnPress: false,
          onPress: deletion.confirm,
        }}
        secondaryAction={{ label: "Cancelar" }}
        title={confirmation?.title}
        variant="frame"
        visible={Boolean(confirmation)}
      >
        {confirmationError ? (
          <View accessibilityLiveRegion="polite" accessible style={styles.confirmationError}>
            <Icon color={colors.palette.red[700]} name="alert-circle" size={16} />
            <Text style={styles.confirmationErrorText}>{confirmationError}</Text>
          </View>
        ) : null}
      </AppModal>
    </View>
  );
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
  // Falha de rede na confirmação, acima dos botões (CHAT 31.14).
  confirmationError: { flexDirection: "row", alignItems: "flex-start", gap: 6 },
  confirmationErrorText: {
    flex: 1,
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.medium,
    color: colors.palette.red[700],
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
