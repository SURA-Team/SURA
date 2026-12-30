import { useLocalSearchParams } from "expo-router";
import { useCallback, useRef } from "react";
import { FlatList, StyleSheet, View } from "react-native";
import { ATTACH_OFFLINE_NOTICE } from "@/features/chat/attachment-model";
import { ChatAttachmentLayer, useChatAttachments } from "@/features/chat/components/ChatAttachments";
import { ChatLoadFailure } from "@/features/chat/components/ChatLoadStates";
import { OfflineBanner } from "@/features/chat/components/ChatParts";
import Composer from "@/features/chat/components/Composer";
import { ThreadHeader } from "@/features/chat/components/ConversationHeader";
import MessageBubble from "@/features/chat/components/MessageBubble";
import {
  replyCountTextOf,
  THREAD_PLACEHOLDER,
  ThreadDivider,
  ThreadEmpty,
  ThreadLoading,
} from "@/features/chat/components/ThreadScreen";
import {
  composerStateOf,
  CONVERSATION_KIND,
  conversationKindOf,
  describeConversation,
  loadFailureOf,
} from "@/features/chat/conversation-presentation";
import { isFormerParticipant } from "@/features/chat/history-access";
import { isNearListEnd, showListEnd } from "@/features/chat/list-end";
import { rememberedMessageOf } from "@/features/chat/message-info-model";
import { replyCountOf } from "@/features/chat/thread-model";
import useRealtimeStatus from "@/features/chat/useRealtimeStatus";
import useSentMessage from "@/features/chat/useSentMessage";
import useThreadMessages from "@/features/chat/useThreadMessages";
import useServiceContext from "@/features/users/useServiceContext";
import useBackTo from "@/hooks/useBackTo";
import useServiceLoad from "@/hooks/useServiceLoad";
import { usePermissionsState } from "@/hooks/useUserPermissions";
import { getConversation } from "@/services/chat/chat-service";
import { CHAT_CURSOR_LIMIT } from "@/services/chat/chat-types";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { colors } from "@/theme";

// A origem, a divisão e uma página de respostas: desenhadas de uma vez, o tópico não cresce
// sozinho depois de aberto, e só a resposta nova muda o tamanho dele.
const INITIAL_ROWS = CHAT_CURSOR_LIMIT + 2;

function firstParam(value) {
  return Array.isArray(value) ? value[0] : value;
}

/**
 * Thread de uma mensagem (SPEC-030, T054; cenário 3.4; CHAT 30.12 a 30.14):
 * o cabeçalho "Tópico", a mensagem de origem no topo, a divisão com a
 * contagem e as respostas, da mais antiga para a mais recente. Carregando,
 * "Carregando respostas…" e os blocos cinza (30.14); sem respostas, o convite
 * (30.13). O campo de escrever, com "Responder no tópico", segue a regra da
 * conversa: só para quem escreve nela (cenário 3.6). O "+" anexa e o `smile`
 * abre os emojis e as figurinhas, como na conversa (AJUSTE-010; CHAT 30.12).
 * Abre na mensagem de origem. Quem vê o fim continua vendo quando o teclado encurta a lista ou
 * chega resposta, e a resposta que a pessoa envia aparece sempre (AJUSTE-039).
 *
 * A mensagem de origem aparece desde a abertura quando veio da conversa (a
 * mesma guarda em memória das informações da mensagem); depois, a que
 * `listThreadMessages` devolve. A falha da carga usa o estado de falha das
 * mensagens da conversa: o frame não a desenha, e o pedido está com a UX/UI.
 */
export default function ThreadScreen() {
  const params = useLocalSearchParams();
  const conversationId = firstParam(params.id);
  const rootId = firstParam(params.messageId);
  const context = useServiceContext();
  const leave = useBackTo(`/chat/${encodeURIComponent(conversationId ?? "")}`);
  const { data: conversation } = useServiceLoad(
    useCallback(() => getConversation(conversationId, context), [context, conversationId]),
    { onFocus: true },
  );
  const thread = useThreadMessages(conversationId, rootId, context);
  const root = thread.root ?? rememberedMessageOf(rootId);
  const isDirect = conversation ? conversationKindOf(conversation) === CONVERSATION_KIND.DIRECT : false;
  const canWrite = Boolean(
    conversation && composerStateOf(conversation).canWrite && !isFormerParticipant(conversation) && !conversation.readOnly,
  );
  const mentionTarget =
    conversation && canWrite
      ? {
          conversationId: conversation.id,
          conversationType: conversation.type,
          canPublish: Boolean(conversation.viewer?.canPublish),
          viewerId: context?.userId,
        }
      : null;

  const { isOffline } = useRealtimeStatus();
  const { can } = usePermissionsState();
  const attach = useChatAttachments({
    enabled: canWrite && can(PERMISSIONS.FILES_CHAT_ATTACHMENTS_CREATE),
    context,
    isOffline,
    viewerId: context?.userId,
    sendAttachments: thread.sendAttachments,
  });

  const showsComposer = canWrite && thread.status === "ready";
  const rows = rowsOf(thread, root);
  const listRef = useRef(null);
  const metricsRef = useRef({ offset: 0, contentHeight: 0, viewportHeight: 0 });
  const listHeightRef = useRef(0);
  // As respostas chegaram todas, e a última medida do conteúdo já foi com elas.
  const isComplete = thread.status === "ready" && !thread.nextCursor;
  const measuredCompleteRef = useRef(false);
  // A resposta enviada leva a lista ao fim, até ela chegar lá ou a pessoa rolar.
  const goingToEndRef = useRef(false);

  useSentMessage(thread.pending, () => {
    goingToEndRef.current = true;
    showListEnd(listRef);
  });

  // O campo entra junto com as respostas e também encurta a lista: ali o tópico fica no começo, e a
  // altura só passa a valer com o campo já na tela, ou quando a pessoa rola.
  function handleLayout({ nativeEvent }) {
    const sawEnd = isNearListEnd(metricsRef.current);
    listHeightRef.current = nativeEvent.layout.height;
    metricsRef.current.viewportHeight = showsComposer ? listHeightRef.current : 0;
    if (sawEnd || goingToEndRef.current) showListEnd(listRef);
  }

  // As respostas que abrem o tópico e a página seguinte também aumentam o conteúdo, e ninguém sai do lugar.
  function handleContentSizeChange(_width, height) {
    // A altura de verdade: quem só lê não tem campo a esperar.
    const sawEnd =
      measuredCompleteRef.current && isNearListEnd({ ...metricsRef.current, viewportHeight: listHeightRef.current });
    metricsRef.current.contentHeight = height;
    measuredCompleteRef.current = isComplete;
    if (sawEnd || goingToEndRef.current) showListEnd(listRef);
  }

  function handleScroll({ nativeEvent }) {
    metricsRef.current.offset = nativeEvent.contentOffset.y;
    if (thread.status === "ready") metricsRef.current.viewportHeight = nativeEvent.layoutMeasurement.height;
    // Com a página seguinte já desenhada e ainda não medida, este fim é o de antes dela.
    if (measuredCompleteRef.current && isNearListEnd(metricsRef.current)) goingToEndRef.current = false;
  }

  function renderItem({ item }) {
    switch (item.kind) {
      case "loading":
        return <ThreadLoading />;
      case "empty":
        return <ThreadEmpty />;
      case "divider":
        return <ThreadDivider text={replyCountTextOf(item.count)} />;
      case "failure":
        return (
          <ChatLoadFailure
            errorDescription="Confira sua internet e tente novamente."
            errorTitle="Não foi possível carregar as respostas"
            failure={loadFailureOf(thread.error)}
            onBack={leave}
            onRetry={thread.reload}
          />
        );
      default:
        return (
          <MessageBubble
            canRetry={Boolean(item.pending?.canRetry)}
            context={context}
            isOffline={isOffline}
            isOwn={item.pending ? true : item.message.author?.id === context.userId}
            message={item.message}
            onOpenImage={item.pending ? undefined : attach.openImage}
            onRetry={item.pending ? () => thread.retry(item.pending.clientMessageId) : undefined}
            showAuthor={!isDirect}
            status={item.pending ? item.pending.status : undefined}
          />
        );
    }
  }

  return (
    <View style={styles.screen}>
      <ThreadHeader conversation={conversation} onBack={leave} />
      {attach.offlineAttempt ? <OfflineBanner message={ATTACH_OFFLINE_NOTICE} /> : null}
      <FlatList
        contentContainerStyle={styles.content}
        data={rows}
        initialNumToRender={INITIAL_ROWS}
        keyExtractor={(item) => item.key}
        keyboardShouldPersistTaps="handled"
        onContentSizeChange={handleContentSizeChange}
        onEndReached={thread.loadMore}
        onEndReachedThreshold={0.5}
        onLayout={handleLayout}
        onScroll={handleScroll}
        onScrollBeginDrag={() => {
          goingToEndRef.current = false;
        }}
        ref={listRef}
        renderItem={renderItem}
        scrollEventThrottle={16}
        style={styles.list}
      />
      {showsComposer ? (
        <Composer
          attachments={attach.composer}
          context={context}
          mention={mentionTarget}
          onSend={thread.send}
          onSendSticker={thread.sendSticker}
          placeholder={THREAD_PLACEHOLDER}
        />
      ) : null}
      {conversation ? (
        <ChatAttachmentLayer attach={attach} conversationTitle={describeConversation(conversation).title} />
      ) : null}
    </View>
  );
}

/** As linhas da tela: a origem, a divisão ou o estado, e as respostas. */
function rowsOf(thread, root) {
  const rows = [];
  if (root) rows.push({ key: `root:${root.id}`, kind: "message", message: root });
  if (thread.status === "error") {
    rows.push({ key: "failure", kind: "failure" });
    return rows;
  }
  if (thread.status !== "ready") {
    rows.push({ key: "loading", kind: "loading" });
    return rows;
  }
  const count = Math.max(replyCountOf(thread.root), thread.items.length);
  if (count === 0 && thread.pending.length === 0) {
    rows.push({ key: "empty", kind: "empty" });
    return rows;
  }
  rows.push({ key: "divider", kind: "divider", count: Math.max(count, 1) });
  for (const message of thread.items) rows.push({ key: `message:${message.id}`, kind: "message", message });
  for (const pending of thread.pending) {
    rows.push({ key: `pending:${pending.clientMessageId}`, kind: "message", message: pending, pending });
  }

  return rows;
}

// Valores do CHAT 30.12 ("Mensagens").
const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  list: { flex: 1 },
  content: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 12,
    paddingTop: 16,
    paddingBottom: 12,
    gap: 10,
  },
});
