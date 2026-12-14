import { router, useFocusEffect, useLocalSearchParams } from "expo-router";
import { useCallback, useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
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
import useMessageChangeActions from "@/features/chat/components/MessageActions/change-sections";
import MessageBubble from "@/features/chat/components/MessageBubble";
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
import { SEND_REFUSAL } from "@/features/chat/message-model";
import { setOpenConversation } from "@/features/chat/open-conversation";
import useConversationMessages, { LOAD_STATUS } from "@/features/chat/useConversationMessages";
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
  const changeActions = useMessageChangeActions({
    message: actionsMessage,
    viewer: conversation?.viewer,
    viewerId: context.userId,
    onEdit: (message) => edit.start(message, conversation?.viewer),
  });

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
            empty={isDirect && showsComposer ? <DirectEmpty conversation={conversation} /> : undefined}
            isLoading={messages.isLoading}
            messages={messages.messages}
            expiredEditMessageId={edit.expired?.messageId}
            notices={notices}
            onLongPressMessage={setActionsMessage}
            onRetry={messages.retry}
            onSendAsNew={edit.sendAsNew}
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
      {showsComposer ? <Composer edit={edit} onSend={messages.send} /> : null}
      <MessageActions
        message={actionsMessage}
        onClose={closeActions}
        preview={
          actionsMessage ? (
            <MessageBubble
              isOwn={actionsMessage.author?.id === context.userId}
              message={actionsMessage}
              showAuthor={!isDirect}
            />
          ) : null
        }
        sections={changeActions.sectionsFor(actionsMessage)}
      />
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
