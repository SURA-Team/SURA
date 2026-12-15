import { router, useFocusEffect, useLocalSearchParams } from "expo-router";
import { useCallback, useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { ChatLoadFailure } from "@/features/chat/components/ChatLoadStates";
import { FloatingNotice, OfflineBanner } from "@/features/chat/components/ChatParts";
import Composer from "@/features/chat/components/Composer";
import ConversationHeader, {
  ConversationHeaderPlaceholder,
} from "@/features/chat/components/ConversationHeader";
import ConversationIcon from "@/features/chat/components/ConversationIcon";
import { JoinedAfterStartNotice, ReadOnlyBar } from "@/features/chat/components/HistoryAccess";
import HistoryStart from "@/features/chat/components/HistoryStart";
import MessageArea, { LoadingBubbles } from "@/features/chat/components/MessageArea";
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
} from "@/features/chat/history-presentation";
import { SEND_REFUSAL, unreadDividerOf } from "@/features/chat/message-model";
import { setOpenConversation } from "@/features/chat/open-conversation";
import useConversationMessages, { LOAD_STATUS } from "@/features/chat/useConversationMessages";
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
// No cabeçalho da conversa 1 pra 1 (CHAT 24.09 e 26.12); grupo e canal
// mantêm a linha de sempre (resposta da UX/UI à SPEC-026, 026-3).
const OFFLINE_SUBTITLE = "Sem internet";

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
 */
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

  // A cada foco: a participação e a publicação podem mudar enquanto a conversa
  // fica fechada (transferência, liberação no canal manual).
  const { data: conversation, error, isLoading, reload } = useServiceLoad(
    useCallback(() => getConversation(conversationId, context), [context, conversationId]),
    { onFocus: true },
  );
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
    enabled: Boolean(currentOpening),
  });
  const { hideFlushed } = messages;
  const hideFlushedAndReconnected = useCallback(() => {
    hideFlushed();
    hideReconnectedNotice();
  }, [hideFlushed, hideReconnectedNotice]);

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
  const { canWrite, lockNotice } = composerStateOf(conversation);
  const notices = showsHistory
    ? conversationNoticesOf(history?.items, conversation, new Date(), context.userId)
    : [];
  // O detalhe existe para grupos e canais; a conversa 1 pra 1 não tem.
  const openDetails = isDirect
    ? undefined
    : () => router.push(`/chat/${encodeURIComponent(conversationId)}/details`);

  // SPEC-026 (T046): faixa de quem só lê pela saída (CHAT 26.08 a 26.10) ou
  // pelo canal de propriedade inativada (CHAT 22.19).
  const readOnlyBar = readOnlyBarOf(conversation, history?.items, context.userId);
  const joinedNotice = joinedAfterStartNoticeOf(conversation);

  let footerNotice = null;
  if (messages.refusal === SEND_REFUSAL.REMOVED) {
    footerNotice = { icon: "logout", text: removedNoticeOf(conversation) };
  } else if (messages.refusal === SEND_REFUSAL.CANNOT_WRITE) {
    // O aviso neutro só quando a conversa não diz o motivo (pendente com a UX/UI).
    footerNotice = { icon: "lock", text: lockNotice ?? CANNOT_WRITE_NOTICE };
  } else if (lockNotice && !isFormerParticipant(conversation)) {
    // SPEC-026 (CHAT 26.17 e 26.21): quem não participa mais não vê o cadeado
    // de quem não publica; a faixa, quando o frame a desenha, é `readOnlyBar`.
    footerNotice = { icon: "lock", text: lockNotice };
  }
  const showsComposer = canWrite && !messages.refusal && !readOnlyBar;

  // Durante o envio sozinho, o aviso de reconexão espera: no fim, vem o aviso
  // de quantas foram enviadas, que também cobre a reconexão.
  const flushedNotice = messages.flushed ? flushedNoticeOf(messages.flushed.count) : null;
  const waitsForFlush = messages.isWaiting || messages.isFlushing;
  const floatingNotice =
    createdNotice ?? flushedNotice ?? (waitsForFlush ? null : reconnectedNotice);
  const hideFloatingNotice = createdNotice ? hideCreatedNotice : hideFlushedAndReconnected;

  return (
    <View style={styles.screen}>
      <ConversationHeader
        conversation={conversation}
        onBack={leave}
        onOpenDetails={openDetails}
        subtitle={
          isOffline && isDirect ? OFFLINE_SUBTITLE : (departureSubtitleOf(conversation) ?? undefined)
        }
      />
      {isOffline ? <OfflineBanner message={OFFLINE_NOTICE} /> : null}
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
            empty={isDirect && showsComposer ? <DirectEmpty conversation={conversation} /> : undefined}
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
            messages={messages.messages}
            newCount={messages.newCount}
            newerStatus={messages.newerStatus}
            notices={notices}
            olderStatus={messages.olderStatus}
            onFollowingChange={messages.setFollowing}
            onGoToEnd={messages.goToEnd}
            onLoadNewer={messages.loadAfter}
            onLoadOlder={messages.loadBefore}
            onRetry={messages.retry}
            onRetryOlder={messages.loadBefore}
            pending={messages.pending}
            showAuthors={!isDirect}
            unreadDivider={unreadDividerOf(messages.messages, currentOpening?.unread ?? {})}
            viewerId={context.userId}
          />
        )}
        <FloatingNotice message={floatingNotice} onHide={hideFloatingNotice} />
      </View>
      <ReadOnlyBar bar={readOnlyBar} />
      {footerNotice && !readOnlyBar ? (
        <View accessibilityLiveRegion="polite" style={styles.lock}>
          <Icon color={colors.icon.muted} name={footerNotice.icon} size={18} />
          <Text style={styles.lockText}>{footerNotice.text}</Text>
        </View>
      ) : null}
      {showsComposer ? <Composer onSend={messages.send} /> : null}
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
