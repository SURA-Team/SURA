import { router, useFocusEffect, useLocalSearchParams } from "expo-router";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import { BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import OptionSheet from "@/components/ui/OptionSheet";
import { ChatLoadFailure } from "@/features/chat/components/ChatLoadStates";
import { FloatingNotice, OfflineBanner } from "@/features/chat/components/ChatParts";
import Composer from "@/features/chat/components/Composer";
import { ChatAttachmentLayer, useChatAttachments } from "@/features/chat/components/ChatAttachments";
import { ATTACH_OFFLINE_NOTICE } from "@/features/chat/attachment-model";
import ConversationHeader, {
  ConversationHeaderPlaceholder,
} from "@/features/chat/components/ConversationHeader";
import ConversationIcon from "@/features/chat/components/ConversationIcon";
import EmojiPicker from "@/features/chat/components/EmojiPicker";
import { JoinedAfterStartNotice, ReadOnlyBar } from "@/features/chat/components/HistoryAccess";
import HistoryStart from "@/features/chat/components/HistoryStart";
import MessageArea, { LoadingBubbles } from "@/features/chat/components/MessageArea";
import MessageActions from "@/features/chat/components/MessageActions";
import useMessageChangeActions, {
  CHANGE_SECTION_ID,
  offlineNoticeOfSection,
} from "@/features/chat/components/MessageActions/change-sections";
import { copyMessageText } from "@/features/chat/components/MessageActions/copy-text";
import { messageInfoSectionOf } from "@/features/chat/components/MessageActions/info-section";
import { replySectionOf } from "@/features/chat/components/MessageActions/reply-section";
import { usePermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import ReactionRow from "@/features/chat/components/MessageActions/reaction-row";
import useSavedMessageActions from "@/features/chat/components/MessageActions/saved-sections";
import MessageBubble from "@/features/chat/components/MessageBubble";
import MuteDurationSheet from "@/features/chat/components/MuteDurationSheet";
import MutedBanner from "@/features/chat/components/MutedBanner";
import PinnedBanner from "@/features/chat/components/PinnedBanner";
import ReactionSheet from "@/features/chat/components/ReactionSheet";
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
import { CREATE_KIND } from "@/features/chat/group-model";
import { isFormerParticipant } from "@/features/chat/history-access";
import {
  conversationNoticesOf,
  departureSubtitleOf,
  historyStartOf,
  joinedAfterStartNoticeOf,
  loadsHistoryOf,
  openingOf,
  readOnlyBarOf,
  targetSeqOf,
} from "@/features/chat/history-presentation";
import { deletionConnectionErrorOf, deletionRefusalOf } from "@/features/chat/message-change-feedback";
import { awaitingAcceptanceNoticeOf, rememberMessageForInfo } from "@/features/chat/message-info-model";
import { SEND_REFUSAL, unreadDividerOf } from "@/features/chat/message-model";
import { searchRouteOf } from "@/features/chat/search-model";
import { mutedBannerTextOf, muteSubtitleOf, muteSuccessOf, UNMUTE_SUCCESS } from "@/features/chat/mute-presentation";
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
import useConversationMute from "@/features/chat/useConversationMute";
import useFavoriteMessage from "@/features/chat/useFavoriteMessage";
import usePinnedMessages from "@/features/chat/usePinnedMessages";
import useMessageDeletion, { DELETION_KIND } from "@/features/chat/useMessageDeletion";
import useMessageEditDraft from "@/features/chat/useMessageEditDraft";
import usePresence from "@/features/chat/usePresence";
import useMessageReactions from "@/features/chat/useMessageReactions";
import { myReactionOf } from "@/features/chat/reaction-model";
import { replyQuoteFromMessage } from "@/features/chat/reply-model";
import useRealtimeStatus, { RECEIPTS_OFFLINE_NOTICE } from "@/features/chat/useRealtimeStatus";
import useOpenNotificationItem from "@/features/notifications/useOpenNotificationItem";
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
import { NOTIFICATION_MODULES } from "@/services/notifications/notification-types";
import { colors, fontVariants, typography } from "@/theme";

// Aviso de quem acabou de criar o grupo ou o canal (CHAT 22.10).
const CREATED_NOTICES = Object.freeze({
  [CREATE_KIND.GROUP]: "Grupo criado. Os participantes já podem conversar.",
  [CREATE_KIND.CHANNEL]: "Canal criado. Os participantes já podem ler as mensagens.",
});

// Sem conexão na conversa (cenário 3.1; CHAT 24.09): as mensagens escritas
// esperam a internet e são enviadas sozinhas quando ela volta (DEC-111, que
// substitui a DEC-050 q1). Sem mensagens esperando, o aviso fala dos sinais de
// entrega e leitura (SPEC-025, CHAT 25.03; `RECEIPTS_OFFLINE_NOTICE`).
const OFFLINE_NOTICE = "Sem internet. As mensagens serão enviadas quando a internet voltar.";
// No cabeçalho da conversa 1 pra 1 (CHAT 24.09 e 26.12); grupo e canal
// mantêm a linha de sempre (resposta da UX/UI à SPEC-026, 026-3).
const OFFLINE_SUBTITLE = "Sem internet";
// SPEC-027 (CHAT 27.07): sem conexão, o cabeçalho diz "Sem internet" e não
// mostra a presença. O texto do aviso do 27.07 ("Quem está online volta a
// aparecer…") disputa a faixa com o do CHAT 25.03, dos sinais de entrega e
// leitura; até a resposta da UX/UI, fica o da SPEC-025.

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
    iconName: "shield",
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
 * no topo e, na conversa 1 pra 1, o cabeçalho diz "Sem internet" (CHAT 24.09
 * e 26.12). Quando ela
 * volta, as mensagens que esperavam são enviadas sozinhas, e o aviso flutuante
 * diz quantas foram (CHAT 24.10); sem mensagens esperando, o aviso é
 * "Conectado de novo.".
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
// Aviso do CHAT 30.21 nas ações da mensagem sem conexão (SPEC-030).
// CHAT 30.19: sem permissão de criar tarefa.
const TASK_FORBIDDEN = Object.freeze({
  title: "Você não pode criar tarefas aqui",
  description: "Você não tem permissão para criar tarefas nesta lista. Fale com o seu gestor.",
  confirm: "Entendi",
});
const REACTIONS_OFFLINE_NOTICE = "Sem internet. Reagir, mencionar e criar tarefa voltam quando a internet voltar.";

export default function ConversationScreen() {
  const routeParams = useLocalSearchParams();
  const { id, created } = routeParams;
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
  // SPEC-027 (T032): presença do colega na conversa 1 pra 1, com ele ativo.
  const presenceTarget =
    conversation &&
    conversationKindOf(conversation) === CONVERSATION_KIND.DIRECT &&
    conversation.counterpart?.status !== "inactive"
      ? conversation.counterpart?.id
      : null;
  const presenceIds = useMemo(() => (presenceTarget ? [presenceTarget] : []), [presenceTarget]);
  const presenceOf = usePresence(presenceIds, { enabled: Boolean(presenceTarget) });

  // SPEC-026 (T046): também no canal da propriedade, pelos avisos 26.10 e 22.19.
  const showsHistory = Boolean(conversation) && loadsHistoryOf(conversation);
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
  // SPEC-026 (T030; D4 do plano): por onde a conversa abre, decidido uma vez.
  // Da lista, vem pela rota (`hasUnread` e `viewer.lastReadSeq` do item); por
  // outro caminho, espera `getConversation`. A conversa buscada de novo a cada
  // foco não muda a abertura nem a divisão de não lidas.
  const [opening, setOpening] = useState(() => ({
    id: conversationId,
    value: openingOf(routeParams, null),
  }));
  let currentOpening = opening.id === conversationId ? opening.value : null;
  if (!currentOpening) {
    const value = openingOf(routeParams, conversation);
    if (value) {
      currentOpening = value;
      setOpening({ id: conversationId, value });
    }
  }

  // SPEC-026 (T046): quem não participa mais só lê, sem marca de leitura;
  // enquanto a conversa não chega, a marca espera.
  const messages = useConversationMessages(conversationId, context, {
    onRefusal: handleRefusal,
    readOnly: conversation ? isFormerParticipant(conversation) : null,
    aroundSeq: currentOpening?.aroundSeq,
    // SPEC-034 (T036 e T051): aberta em volta da fixada ou da favorita.
    targetSeq: currentOpening?.targetSeq,
    enabled: Boolean(currentOpening),
  });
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
  // Responder citando (SPEC-030, T054; CHAT 30.10): a citação local fica na
  // faixa do campo de escrever até o envio ou o "x"; a edição a descarta.
  const [replyTo, setReplyTo] = useState(null);
  const cancelReply = useCallback(() => setReplyTo(null), []);
  const { send: sendMessage, sendSticker } = messages;
  const sendWithReply = useCallback(
    (body, options = {}) => {
      const sent = sendMessage(body, replyTo ? { ...options, replyTo } : options);
      if (sent && replyTo) setReplyTo(null);
      return sent;
    },
    [replyTo, sendMessage],
  );
  // SPEC-030 (T063): a figurinha sai com a citação em andamento, como o texto.
  const sendStickerWithReply = useCallback(
    (stickerId) => {
      const sent = sendSticker(stickerId, replyTo ? { replyTo } : {});
      if (sent && replyTo) setReplyTo(null);
      return sent;
    },
    [replyTo, sendSticker],
  );
  const changeActions = useMessageChangeActions({
    message: actionsMessage,
    viewer: conversation?.viewer,
    viewerId: context.userId,
    onEdit: (message) => {
      setReplyTo(null);
      edit.start(message, conversation?.viewer);
    },
    onDelete: (message) => deletion.request(message, conversation?.viewer),
    onRemove: (message) => deletion.request(message, conversation?.viewer),
  });
  const confirmation = deletionConfirmationOf(deletion, messages.messages);
  const confirmationError = deletionConnectionErrorOf(deletion);
  const refusal = deletionRefusalOf(deletion);
  const deletionRefusal = refusal ? { ...refusal, onDismiss: deletion.cancel } : undefined;
  // Fixadas no topo e ações desta spec no menu (SPEC-034, CHAT 34.01 a 34.05).
  const pinned = usePinnedMessages(conversationId, context, { conversation });
  // Silêncio da conversa (SPEC-028, T021; CHAT 28.05 a 28.07): menu do "⋮",
  // folha do período, aviso de sucesso, faixa com "Ativar avisos" e o sino
  // cortado no cabeçalho.
  const mute = useConversationMute(conversationId, context, { conversation });
  const [menuOpen, setMenuOpen] = useState(false);
  const [muteSheetOpen, setMuteSheetOpen] = useState(false);
  const [muteNotice, setMuteNotice] = useState(null);
  const hideMuteNotice = useCallback(() => setMuteNotice(null), []);
  const [isUnmuting, setIsUnmuting] = useState(false);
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
  // Salto até a fixada (SPEC-034, T036; cenário 1.4): pela faixa, na hora; pela
  // lista de fixadas, que volta a esta tela com `open=message&seq`. A rota da
  // abertura já foi usada por `currentOpening`; os parâmetros saem depois, para
  // o mesmo salto pedido de novo chegar como mudança.
  const { goToMessage } = messages;
  const jumpToPinned = useCallback((item) => goToMessage(item?.message?.seq), [goToMessage]);
  const routeTargetSeq = targetSeqOf(routeParams);
  const openedTargetRef = useRef(currentOpening?.targetSeq ?? null);
  useEffect(() => {
    if (routeTargetSeq === null) return;
    if (routeTargetSeq !== openedTargetRef.current) goToMessage(routeTargetSeq);
    openedTargetRef.current = null;
    router.setParams({ open: undefined, seq: undefined });
  }, [routeTargetSeq, goToMessage]);
  // "Informações da mensagem" (SPEC-025, T047 e T053; CHAT 25.04 e 25.07):
  // seção própria depois da SPEC-031, só nas mensagens próprias em grupo.
  const openMessageInfo = useCallback(
    (message) => {
      rememberMessageForInfo(message);
      router.push(
        `/chat/${encodeURIComponent(conversationId)}/messages/${encodeURIComponent(message.id)}/info`,
      );
    },
    [conversationId],
  );
  // Responde quem tem o campo de escrever (cenário 3.6): a mesma regra de
  // `showsComposer`, que só existe depois da carga da conversa.
  const canReplyHere = Boolean(
    conversation &&
      composerStateOf(conversation).canWrite &&
      !messages.refusal &&
      !readOnlyBarOf(conversation, history?.items, context.userId) &&
      !requestActionsOf(conversation),
  );
  // Thread da mensagem (SPEC-030, T054; CHAT 30.12): rota própria, fora da
  // lista principal (N6).
  const openThread = useCallback(
    (message) => {
      // A origem aparece na thread desde a abertura (CHAT 30.14).
      rememberMessageForInfo(message);
      router.push(`/chat/${encodeURIComponent(conversationId)}/messages/${encodeURIComponent(message.id)}/thread`);
    },
    [conversationId],
  );
  // SPEC-030 (T079; CHAT 30.01 e 30.16): "Criar tarefa" leva o texto e a origem
  // para a criação; o /tarefa (T078; CHAT 30.20) leva só o texto, e a criação
  // publica o aviso nesta conversa. Sem `tasks.tasks.create`, a ação não aparece, e
  // o comando mostra o aviso do CHAT 30.19 (cenário 5.4).
  const { can } = usePermissionsState();
  const canCreateTask = can(PERMISSIONS.TASKS_CREATE);
  // SPEC-029 (T029, T038 e T046): anexar, para quem escreve aqui e tem
  // `files.chatAttachments.create` (pesquisa, R9); a citação em andamento vai junto.
  const attach = useChatAttachments({
    enabled: canReplyHere && can(PERMISSIONS.FILES_CHAT_ATTACHMENTS_CREATE),
    context,
    isOffline,
    viewerId: context.userId,
    sendAttachments: messages.sendAttachments,
    replyTo,
    onSent: cancelReply,
  });
  const [isTaskForbiddenOpen, setTaskForbiddenOpen] = useState(false);
  const createTaskFromMessage = useCallback(
    (message) => {
      router.push({
        pathname: "/tasks/new",
        params: { text: message.body ?? "", conversationId, messageId: message.id },
      });
    },
    [conversationId],
  );
  const taskCommand = useMemo(
    () => ({
      onTask: (text) => {
        if (!canCreateTask) {
          setTaskForbiddenOpen(true);
          return;
        }
        router.push({ pathname: "/tasks/new", params: { text, conversationId } });
      },
    }),
    [canCreateTask, conversationId],
  );
  const quoteMessage = useCallback((message) => {
    edit.cancel?.();
    setReplyTo(replyQuoteFromMessage(message));
  }, [edit]);
  // Um menu só (SPEC-034, T070; plano, N15): responder (SPEC-030, CHAT 30.01,
  // no alto), as seções da SPEC-034, as da SPEC-031 e a das informações da
  // SPEC-025.
  const actionSections = actionsMessage
    ? [
        replySectionOf(actionsMessage, {
          canWrite: canReplyHere,
          onQuote: quoteMessage,
          onOpenThread: openThread,
          onCreateTask: canCreateTask ? createTaskFromMessage : undefined,
          onCopy: copyMessageText,
          // Sem conexão, criar tarefa volta com a internet (CHAT 30.21).
          isOffline,
        }),
        ...savedActions.sectionsFor(actionsMessage),
        ...changeActions.sectionsFor(actionsMessage),
        messageInfoSectionOf(actionsMessage, {
          conversation,
          viewerId: context.userId,
          onOpenInfo: openMessageInfo,
        }),
      ]
    : [];
  const changeSection = actionSections.find((section) => section.id === CHANGE_SECTION_ID);
  // Reações (SPEC-030, T026; CHAT 30.01, 30.04, 30.05 e 30.21). Reage quem
  // participa hoje, inclusive quem só lê o canal geral (DEC-003 q2), fora da
  // conversa só leitura e da 1 pra 1 com a restrição de perfil (N12); sem
  // conexão, a fileira fica esmaecida e o aviso do CHAT 30.21 aparece.
  const reactions = useMessageReactions(conversationId, context, messages.patchMessage, { onRefused: reload });
  const reactsHere = Boolean(
    conversation &&
      !isFormerParticipant(conversation) &&
      !conversation.readOnly &&
      !conversation.viewer?.publishRestriction,
  );
  const [reactionList, setReactionList] = useState(null);
  const openReactions = useCallback((message, emoji) => setReactionList({ messageId: message.id, emoji }), []);
  const closeReactions = useCallback(() => setReactionList(null), []);
  const reactionListMessage = reactionList
    ? (messages.messages.find((item) => item.id === reactionList.messageId) ?? null)
    : null;
  const { toggle: toggleReaction, remove: removeReaction } = reactions;
  const chooseQuickReaction = useCallback(
    (emoji) => {
      const message = actionsMessage;
      closeActions();
      toggleReaction(message, emoji);
    },
    [actionsMessage, closeActions, toggleReaction],
  );
  // O "+" da fileira abre o seletor de emojis (T027; CHAT 30.02) para a mesma mensagem.
  const [pickerMessage, setPickerMessage] = useState(null);
  const closePicker = useCallback(() => setPickerMessage(null), []);
  const openPicker = useCallback(() => {
    const message = actionsMessage;
    closeActions();
    setPickerMessage(message);
  }, [actionsMessage, closeActions]);
  const choosePickerEmoji = useCallback((emoji) => toggleReaction(pickerMessage, emoji), [pickerMessage, toggleReaction]);

  // Avisos do Chat desta conversa: ficam lidos, e o push dela não aparece
  // (SPEC-028, cenários 2.4 e 2.9; o item do aviso é a conversa, D7).
  useOpenNotificationItem(NOTIFICATION_MODULES.CHAT, conversationId ? [conversationId] : []);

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
        <ScrollView contentContainerStyle={[styles.stateContent, isLoading && styles.stateAtEnd]}>
          {isLoading ? (
            <LoadingBubbles />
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
  const isGroup = conversationKindOf(conversation) === CONVERSATION_KIND.GROUP;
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
    ...(showsHistory
      ? conversationNoticesOf(history?.items, conversation, new Date(), context.userId)
      : []),
    ...statusNoticesOf(conversation, messages.messages, { restricted, authorize, authorizedAt }),
  ];
  // O detalhe existe para grupos e canais; a conversa 1 pra 1 não tem.
  const openDetails = isDirect
    ? undefined
    : () => router.push(`/chat/${encodeURIComponent(conversationId)}/details`);
  // SPEC-028: o "⋮" abre o menu da conversa, com o silêncio, para quem
  // participa; quem não participa mais não silencia e segue com o detalhe.
  const canMute = !isFormerParticipant(conversation);
  const menuOptions = [
    ...(openDetails ? [{ value: "details", label: "Detalhes" }] : []),
    { value: "mute", label: mute.isMuted ? "Ativar avisos" : "Silenciar conversa" },
  ];

  async function activateNotifications() {
    if (isUnmuting) return;

    setIsUnmuting(true);
    try {
      await mute.unmute();
      setMuteNotice(UNMUTE_SUCCESS);
    } catch {
      // Na falha, a faixa continua, e o toque pode repetir (UX/UI, 2026-12-19).
    } finally {
      setIsUnmuting(false);
    }
  }

  function selectMenuOption(option) {
    setMenuOpen(false);
    if (option.value === "details") openDetails?.();
    if (option.value !== "mute") return;
    if (mute.isMuted) activateNotifications();
    else setMuteSheetOpen(true);
  }

  async function confirmMute(duration) {
    const result = await mute.muteFor(duration);
    setMuteSheetOpen(false);
    setMuteNotice(muteSuccessOf(result));
  }

  // SPEC-026 (T046): faixa de quem só lê pela saída (CHAT 26.08 a 26.10) ou
  // pelo canal de propriedade inativada (CHAT 22.19).
  const readOnlyBar = readOnlyBarOf(conversation, history?.items, context.userId);
  const joinedNotice = joinedAfterStartNoticeOf(conversation);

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
  } else if (lockNotice && !isFormerParticipant(conversation)) {
    // SPEC-026 (CHAT 26.17 e 26.21): quem não participa mais não vê o cadeado
    // de quem não publica; a faixa, quando o frame a desenha, é `readOnlyBar`.
    footerNotice = { icon: "lock", text: lockNotice };
  }
  const showsComposer = canWrite && !messages.refusal && !readOnlyBar && !requestActions;
  // SPEC-030 (T039): a conversa para a lista de menções do campo de escrever.
  const mentionTarget = conversation
    ? {
        conversationId: conversation.id,
        conversationType: conversation.type,
        canPublish: Boolean(conversation.viewer?.canPublish),
        viewerId: context?.userId,
      }
    : null;

  // Durante o envio sozinho, o aviso de reconexão espera: no fim, vem o aviso
  // de quantas foram enviadas, que também cobre a reconexão.
  const flushedNotice = messages.flushed ? flushedNoticeOf(messages.flushed.count) : null;
  const waitsForFlush = messages.isWaiting || messages.isFlushing;
  const floatingNotice =
    createdNotice ??
    requestNotice ??
    editedNotice ??
    muteNotice ??
    flushedNotice ??
    (waitsForFlush ? null : reconnectedNotice);
  let hideFloatingNotice = createdNotice ? hideCreatedNotice : hideFlushedAndReconnected;
  if (!createdNotice && editedNotice) hideFloatingNotice = hideEditedNotice;
  if (!createdNotice && requestNotice) hideFloatingNotice = hideRequestNotice;
  if (!createdNotice && !requestNotice && !editedNotice && muteNotice) hideFloatingNotice = hideMuteNotice;
  const requestConfirmation =
    confirming === "delete"
      ? deleteConfirmationOf(conversation)
      : confirming === "archive"
        ? archiveConfirmationOf(conversation)
        : null;
  // "Sem internet" só na conversa 1 pra 1 (SPEC-026, 026-3); quem não
  // participa mais vê o motivo da saída (CHAT 26.08 a 26.10).
  let subtitle =
    isOffline && isDirect ? OFFLINE_SUBTITLE : (departureSubtitleOf(conversation) ?? undefined);
  if (!subtitle && isRestricted) {
    subtitle = [conversation.counterpart?.jobTitle?.name, RESTRICTED_SUBTITLE].filter(Boolean).join(DETAIL_SEPARATOR);
  }
  // SPEC-028 (CHAT 28.06 e 28.07): "Grupo · Silenciada até hoje, 18:31".
  if (!subtitle && mute.isMuted) subtitle = muteSubtitleOf(conversation, mute.mute);

  return (
    <View style={styles.screen}>
      <ConversationHeader
        conversation={conversation}
        muted={mute.isMuted}
        onBack={leave}
        onOpenDetails={openDetails}
        onOpenMenu={canMute ? () => setMenuOpen(true) : undefined}
        // A busca alcança também a conversa de que a pessoa já saiu (SPEC-033).
        onSearch={() => router.push(searchRouteOf(conversation))}
        presence={presenceTarget ? presenceOf(presenceTarget) : null}
        subtitle={subtitle}
      />
      {mute.isMuted && canMute ? (
        <MutedBanner disabled={isUnmuting} onActivate={activateNotifications} text={mutedBannerTextOf(mute.mute)} />
      ) : null}
      <PinnedBanner
        onOpenList={openPinnedList}
        onPress={jumpToPinned}
        pinnedMessages={pinned.pinnedMessages}
      />
      {isOffline ? (
        <OfflineBanner
          message={
            offlineNoticeOfSection(changeSection) ??
            // SPEC-029 (CHAT 29.14): depois de tentar anexar sem conexão.
            (attach.offlineAttempt ? ATTACH_OFFLINE_NOTICE : null) ??
            (messages.isWaiting ? OFFLINE_NOTICE : RECEIPTS_OFFLINE_NOTICE)
          }
        />
      ) : null}
      <View style={styles.body}>
        {messages.status === LOAD_STATUS.ERROR ? (
          <ScrollView contentContainerStyle={[styles.stateContent, styles.stateAtEnd]}>
            <ChatLoadFailure
              errorDescription="Confira sua internet e tente novamente."
              errorTitle="Não foi possível carregar as mensagens"
              failure={loadFailureOf(messages.error)}
              onBack={leave}
              onRetry={messages.reload}
            />
          </ScrollView>
        ) : (
          <MessageArea
            // SPEC-034 (T036 e T051): a posição na mensagem do salto.
            anchorSeq={messages.target?.seq}
            context={context}
            deletionRefusal={deletionRefusal}
            // SPEC-025 (T061; CHAT 25.09): o colega ainda não aceitou a conversa.
            endNotice={awaitingAcceptanceNoticeOf(conversation)}
            empty={
              isDirect && showsComposer && !canAuthorize ? <DirectEmpty conversation={conversation} /> : undefined
            }
            expiredEditMessageId={edit.expired?.messageId}
            hasMoreAfter={messages.hasMoreAfter}
            hasMoreBefore={messages.hasMoreBefore}
            historyStart={
              joinedNotice ? (
                <JoinedAfterStartNotice text={joinedNotice} />
              ) : (
                <HistoryStart start={historyStartOf(conversation, history?.items, context.userId)} />
              )
            }
            isLoading={messages.isLoading}
            linkPreviewUnavailable={messages.linkPreviewUnavailable}
            messages={messages.messages}
            newCount={messages.newCount}
            newerStatus={messages.newerStatus}
            notices={notices}
            olderStatus={messages.olderStatus}
            onDismissExpiredEdit={edit.dismissExpired}
            onFollowingChange={messages.setFollowing}
            onGoToEnd={messages.goToEnd}
            onLoadNewer={messages.loadAfter}
            onLoadOlder={messages.loadBefore}
            // SPEC-026: quem não participa mais só lê, sem as ações da mensagem.
            onLongPressMessage={isFormerParticipant(conversation) ? undefined : setActionsMessage}
            // SPEC-026: quem não participa mais também não abre as informações.
            onOpenMessageInfo={isGroup && !isFormerParticipant(conversation) ? openMessageInfo : undefined}
            onOpenReactions={isFormerParticipant(conversation) ? undefined : openReactions}
            onToggleReaction={reactsHere && !isOffline ? toggleReaction : undefined}
            // SPEC-030 (T054; cenário 3.2 e CHAT 30.15): o trecho citado leva à
            // original, e o selo da contagem abre a thread.
            onJumpToReply={goToMessage}
            onOpenThread={isFormerParticipant(conversation) ? undefined : openThread}
            // SPEC-029 (CHAT 29.08 e 29.14): a imagem em tela cheia; sem conexão, nada é pedido.
            onOpenImage={attach.openImage}
            isOffline={isOffline}
            onRetry={messages.retry}
            onRetryOlder={messages.loadBefore}
            onSendAsNew={edit.sendAsNew}
            pending={messages.pending}
            pinnedMessageIds={pinnedMessageIds}
            showAuthors={!isDirect}
            // CHAT 25.08: o canal não tem indicador de entrega e leitura.
            showDeliveryStatus={isDirect || isGroup}
            unreadDivider={unreadDividerOf(messages.messages, currentOpening?.unread ?? {})}
            viewerId={context.userId}
          />
        )}
        <FloatingNotice
          isProminent={Boolean(muteNotice) && floatingNotice === muteNotice}
          message={floatingNotice}
          onHide={hideFloatingNotice}
        />
      </View>
      <ReadOnlyBar bar={readOnlyBar} />
      {footerNotice && !readOnlyBar ? (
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
      {showsComposer ? (
        <Composer
          command={taskCommand}
          context={context}
          edit={edit}
          isOffline={isOffline}
          mention={mentionTarget}
          onSend={sendWithReply}
          onSendSticker={sendStickerWithReply}
          reply={replyTo ? { replyTo, onCancel: cancelReply } : undefined}
          attachments={attach.composer}
        />
      ) : null}
      {conversation ? (
        <ChatAttachmentLayer attach={attach} conversationTitle={describeConversation(conversation).title} />
      ) : null}
      <MessageActions
        header={
          actionsMessage && reactsHere ? (
            <ReactionRow
              disabled={isOffline}
              mine={myReactionOf(actionsMessage)}
              onChoose={chooseQuickReaction}
              onMore={openPicker}
            />
          ) : null
        }
        message={actionsMessage}
        onClose={closeActions}
        topNotice={actionsMessage && isOffline ? REACTIONS_OFFLINE_NOTICE : undefined}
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
      <EmojiPicker
        message={pickerMessage}
        mine={myReactionOf(pickerMessage)}
        onChoose={choosePickerEmoji}
        onClose={closePicker}
      />
      <ReactionSheet
        context={context}
        conversationId={conversationId}
        initialEmoji={reactionList?.emoji ?? null}
        key={reactionList ? `${reactionList.messageId}:${reactionList.emoji}` : "fechada"}
        message={reactionListMessage}
        onClose={closeReactions}
        onRemoveMine={
          reactsHere && !isOffline && reactionListMessage
            ? () => {
                closeReactions();
                removeReaction(reactionListMessage);
              }
            : undefined
        }
      />
      {savedActions.overlays}
      {/* SPEC-030 (T079): sem permissão de criar tarefa (CHAT 30.19). */}
      <AppModal
        description={TASK_FORBIDDEN.description}
        iconBackgroundColor={colors.palette.grey[100]}
        iconColor={colors.palette.grey[900]}
        iconName="lock"
        iconSize={32}
        onRequestClose={() => setTaskForbiddenOpen(false)}
        primaryAction={{ label: TASK_FORBIDDEN.confirm }}
        title={TASK_FORBIDDEN.title}
        variant="frame"
        visible={isTaskForbiddenOpen}
      />
      {/* SPEC-028 (T021): menu do "⋮" e folha do período (CHAT 28.05). */}
      {menuOpen ? (
        <OptionSheet
          onClose={() => setMenuOpen(false)}
          onSelect={selectMenuOption}
          options={menuOptions}
          title="Opções da conversa"
          visible
        />
      ) : null}
      <MuteDurationSheet
        onClose={() => setMuteSheetOpen(false)}
        onConfirm={confirmMute}
        visible={muteSheetOpen}
      />
      {/* Na solicitação, a confirmação é a de arquivar ou excluir; quem a recebe ainda não
          tem mensagem própria para apagar. */}
      {requestActions ? (
        <AppModal
          description={requestConfirmation?.description}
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
          title={requestConfirmation?.title}
          visible={Boolean(confirming)}
        />
      ) : (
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
      )}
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
    notices.push({ id: "status-restricted", icon: "shield", text: restricted.notice, occurredAt: now });
  }
  if (authorize || authorizedAt) {
    notices.push({
      id: "status-restricted-self",
      icon: "shield",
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
  // Falha das mensagens no fim da área, acima do campo de escrever (CHAT 26.11).
  stateAtEnd: { flexGrow: 1, justifyContent: "flex-end" },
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
