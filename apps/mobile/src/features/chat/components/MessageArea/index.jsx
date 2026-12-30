import { useEffect, useMemo, useRef } from "react";
import { FlatList, Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import MessageBubble from "@/features/chat/components/MessageBubble";
import { newMessagesLabelOf, unreadLabelOf } from "@/features/chat/history-presentation";
import { isNearListEnd, showListEnd } from "@/features/chat/list-end";
import { buildTimeline, withUnreadDivider } from "@/features/chat/message-model";
import useSentMessage from "@/features/chat/useSentMessage";
import { colors, fontVariants, typography } from "@/theme";

// Esqueleto dos balões enquanto as mensagens carregam (CHAT 24.02): larguras
// do frame, alternando os lados.
const SKELETON_WIDTHS = Object.freeze([220, 180, 250, 140, 200]);

// Distância do topo (e do fim) em que o próximo trecho já é pedido (SPEC-026).
const EDGE_DISTANCE = 200;

// Um trecho tem até 50 mensagens (D8 do plano), mais as divisões: a abertura
// desenha a janela inteira, para posicionar na primeira não lida.
const INITIAL_ROWS = 100;

// O teclado encurta a lista mais do que isto. A faixa das mensagens fixadas, que também chega depois
// da abertura, encurta menos.
const KEYBOARD_MIN_HEIGHT = 100;

/**
 * Área das mensagens da conversa. Aparece para todo participante, publique ele
 * ou não (cenário 2.6 da SPEC-022): ler é sempre possível.
 *
 * Mostra, sob a divisão de data, as mensagens no `Chat / Balão de mensagem`
 * (SPEC-024; CHAT 24.01 e 24.04), pela ordem do `seq`, e as ainda não
 * confirmadas no fim ("Enviando…", "Esperando a internet" e "Não enviada",
 * CHAT 24.06, 24.09 e 24.07). Os avisos do histórico (`{ id, icon, text,
 * occurredAt }`, CHAT 22.10 e 22.28) entram pela data e hora entre as
 * mensagens. Abre no fim e acompanha a mensagem nova enquanto o colaborador
 * estiver perto do fim. A que ele mesmo envia aparece sempre (AJUSTE-039).
 *
 * Carregando, os balões em esqueleto com "Carregando mensagens…" (CHAT
 * 24.02). Sem mensagens nem avisos, o estado vazio: `empty`, quando a tela
 * tem um próprio (CHAT 24.03), ou o da SPEC-022.
 *
 * A mensagem enviada daqui com a prévia do link indisponível
 * (`linkPreviewUnavailable`, os `clientMessageId` de `useConversationMessages`)
 * ganha, depois de confirmada, a nota "Sem prévia" abaixo do balão (SPEC-032,
 * CHAT 32.08).
 * O toque longo na mensagem já confirmada chama `onLongPressMessage`, que abre
 * as ações dela (SPEC-031, T022; o mesmo da SPEC-034); a pendente não tem ações.
 * `pinnedMessageIds` (`Set`) marca as fixadas da conversa no balão (SPEC-034).
 * A mensagem de `expiredEditMessageId` mostra abaixo do balão a recusa da
 * edição pelo prazo e "Enviar como nova mensagem" (`onSendAsNew`; CHAT 31.07),
 * com o "x" que chama `onDismissExpiredEdit`. `deletionRefusal` (`{ messageId,
 * text, onDismiss }`) põe a recusa da exclusão ou da remoção abaixo do balão
 * da mensagem (CHAT 31.12 e 31.13).
 * Com `onOpenMessageInfo` (SPEC-025, T053; CHAT 25.04), o resumo de leitura
 * abaixo da mensagem própria no grupo abre "Informações da mensagem".
 * `endNotice` (`{ icon, text }`) é o aviso do sistema depois da última
 * mensagem: na conversa 1 pra 1 que o colega ainda não aceitou, "A leitura
 * aparece depois que <nome> aceitar a conversa" (SPEC-025, T061; CHAT 25.09).
 * Com `showDeliveryStatus` falso (canal, CHAT 25.08), os balões ficam sem o
 * indicador de entrega e leitura, mesmo que a mensagem traga o status.
 * SPEC-030 (T026; CHAT 30.05): `onToggleReaction(message, emoji)` e
 * `onOpenReactions(message, emoji)` ligam as reações abaixo da mensagem
 * confirmada; a pendente não tem reações.
 * SPEC-030 (T054; CHAT 30.11 e 30.15): `onJumpToReply(seq)` leva até a
 * mensagem citada, e `onOpenThread(message)` abre a thread pelo selo da
 * contagem de respostas.
 *
 * SPEC-026 (T029; pesquisa, R6): a lista é uma `FlatList` com
 * `maintainVisibleContentPosition`, para o trecho antigo entrar acima sem mover
 * a leitura (FR-007). As propriedades da janela são opcionais; sem elas, a área
 * se comporta como na SPEC-024.
 * - `unreadDivider` (`unreadDividerOf`): a divisão "N mensagens não lidas" e,
 *   na primeira abertura, a posição nela (CHAT 26.01).
 * - `hasMoreBefore`, `olderStatus` e `onLoadOlder`: perto do topo, pede o
 *   trecho anterior; enquanto carrega, "Carregando mensagens anteriores…"
 *   (CHAT 26.03); na falha, o aviso com "Tentar novamente" (`onRetryOlder`,
 *   CHAT 26.13); sem mais nada antes, `historyStart` (CHAT 26.04).
 * - `hasMoreAfter`, `newerStatus` e `onLoadNewer`: perto do fim de uma janela
 *   longe do fim, pede o trecho seguinte.
 * - `newCount` e `onGoToEnd`: o botão "N mensagens novas" (CHAT 26.05).
 * - `onFollowingChange(isAtEnd)`: se a pessoa está vendo o fim.
 * - `anchorSeq` (SPEC-034, T036 e T051): depois de cada carga, a posição na
 *   mensagem desse `seq`, quando ela veio; senão, a posição de sempre.
 *
 * SPEC-029 (T029): `onOpenImage({ message, attachment, url })` abre a imagem
 * em tela cheia (CHAT 29.08); `isOffline` deixa de pedir as URLs dos anexos.
 */
export default function MessageArea({
  notices = [],
  messages = [],
  pending = [],
  viewerId,
  showAuthors = false,
  isLoading = false,
  linkPreviewUnavailable = [],
  onRetry,
  empty,
  unreadDivider = null,
  hasMoreBefore,
  olderStatus = "idle",
  onLoadOlder,
  onRetryOlder,
  historyStart = null,
  hasMoreAfter = false,
  newerStatus = "idle",
  onLoadNewer,
  newCount = 0,
  onGoToEnd,
  onFollowingChange,
  anchorSeq,
  context,
  onLongPressMessage,
  pinnedMessageIds,
  expiredEditMessageId,
  onSendAsNew,
  onDismissExpiredEdit,
  deletionRefusal,
  onOpenMessageInfo,
  endNotice = null,
  showDeliveryStatus = true,
  onToggleReaction,
  onOpenReactions,
  onJumpToReply,
  onOpenThread,
  onOpenImage,
  isOffline = false,
}) {
  const listRef = useRef(null);
  const nearEndRef = useRef(true);
  // O botão das mensagens novas desliza até o fim: no caminho, as antigas passam pela tela sem que a
  // pessoa tenha voltado a elas.
  const goingToEndRef = useRef(false);
  // A abertura já foi posicionada (no fim ou na primeira não lida).
  const positionedRef = useRef(false);
  // A divisão de não lidas posiciona só a primeira abertura; depois de uma
  // nova carga (ida ao fim), a área abre no fim.
  const openedRef = useRef(false);
  // A linha em que a conversa abriu, até o conteúdo mudar ou a pessoa sair do fim.
  const openingRef = useRef(null);
  const rowTimerRef = useRef(null);
  const metricsRef = useRef({ offset: 0, contentHeight: 0, viewportHeight: 0 });
  const rows = useMemo(
    () =>
      isLoading
        ? []
        : rowsOf(withUnreadDivider(buildTimeline({ notices, messages, pending }), unreadDivider)),
    [isLoading, notices, messages, pending, unreadDivider],
  );
  const hasContent = rows.length > 0;
  const rowExtras = useMemo(
    () => ({
      expiredEditMessageId,
      deletionRefusal,
      linkPreviewUnavailable,
      onLongPressMessage,
      onOpenMessageInfo,
      pinnedMessageIds,
      onToggleReaction,
      onOpenReactions,
    }),
    [
      expiredEditMessageId,
      deletionRefusal,
      linkPreviewUnavailable,
      onLongPressMessage,
      onOpenMessageInfo,
      pinnedMessageIds,
      onToggleReaction,
      onOpenReactions,
    ],
  );

  useEffect(() => {
    if (isLoading) positionedRef.current = false;
  }, [isLoading]);

  // Na conversa que cabe na tela, a linha nova empurra as outras para cima, e o iPhone rola a lista
  // atrás delas: a mensagem ficava abaixo da borda, sem mudança de tamanho que avisasse.
  useEffect(() => {
    const { contentHeight, viewportHeight } = metricsRef.current;
    if (viewportHeight > 0 && contentHeight < viewportHeight + 1) {
      listRef.current?.scrollToOffset({ offset: 0, animated: false });
    }
  }, [rows]);

  function setNearEnd(isNearEnd) {
    if (nearEndRef.current === isNearEnd) return;

    nearEndRef.current = isNearEnd;
    onFollowingChange?.(isNearEnd);
  }

  /** A pessoa quer o fim: a abertura deixa de valer. */
  function followEnd() {
    openedRef.current = true;
    openingRef.current = null;
    clearTimeout(rowTimerRef.current);
    setNearEnd(true);
  }

  // Quem lia as antigas também vê a mensagem que acabou de enviar.
  useSentMessage(pending, () => {
    followEnd();
    showListEnd(listRef);
  });

  /** Pede o trecho de cada lado quando a vista chega perto da borda do que está carregado. */
  function loadEdges() {
    const { offset, contentHeight, viewportHeight } = metricsRef.current;
    if (!positionedRef.current || !viewportHeight) return;

    if (hasMoreBefore && olderStatus === "idle" && offset < EDGE_DISTANCE) onLoadOlder?.();
    if (
      hasMoreAfter &&
      newerStatus === "idle" &&
      contentHeight - (offset + viewportHeight) < EDGE_DISTANCE
    ) {
      onLoadNewer?.();
    }
  }

  function handleScroll({ nativeEvent }) {
    const { contentOffset, contentSize, layoutMeasurement } = nativeEvent;
    metricsRef.current = {
      // O iPhone deixa puxar a lista além do começo.
      offset: Math.max(0, contentOffset.y),
      contentHeight: contentSize.height,
      viewportHeight: layoutMeasurement.height,
    };
    // No fim do que já chegou ainda faltam mensagens: a pessoa não está vendo o fim (FR-007).
    const isNearEnd = !hasMoreAfter && isNearListEnd(metricsRef.current);
    if (isNearEnd) goingToEndRef.current = false;
    else openingRef.current = null;
    if (!goingToEndRef.current) setNearEnd(isNearEnd);
    loadEdges();
  }

  /** A pessoa passou a rolar: a lista não segue para o fim nem para a linha da abertura. */
  function handleScrollBeginDrag() {
    goingToEndRef.current = false;
    clearTimeout(rowTimerRef.current);
  }

  function position() {
    const anchorIndex = anchorSeq
      ? rows.findIndex((row) => row.kind === "message" && !row.entry.pending && row.entry.message?.seq === anchorSeq)
      : -1;
    const dividerIndex =
      anchorIndex >= 0 ? anchorIndex : openedRef.current ? -1 : rows.findIndex((row) => row.kind === "unread");
    positionedRef.current = true;
    openedRef.current = true;
    openingRef.current =
      dividerIndex >= 0
        ? {
            rowKey: rows[dividerIndex].key,
            noticeCount: notices.length,
            lastMessageId: messages[messages.length - 1]?.id,
            viewportHeight: metricsRef.current.viewportHeight,
          }
        : null;
    goingToEndRef.current = false;

    // A conversa que cabe na tela mostra o fim mesmo aberta na primeira não lida. Quem decide é a
    // medida, com a lista nova no começo: o Android só avisa a rolagem que sai do lugar.
    metricsRef.current = { ...metricsRef.current, offset: 0 };
    nearEndRef.current = !hasMoreAfter && (dividerIndex < 0 || isNearListEnd(metricsRef.current));
    // A nova carga pode ter vindo de um salto, que deixou a conversa sem acompanhar o fim.
    onFollowingChange?.(nearEndRef.current);
    if (dividerIndex >= 0) {
      listRef.current?.scrollToIndex?.({ index: dividerIndex, viewPosition: 0, animated: false });
    } else {
      showListEnd(listRef);
    }
  }

  /** Depois da abertura, só chegaram avisos: ninguém escreveu, e o teclado não abriu. */
  function onlyNoticesCameSince(opening) {
    return (
      notices.length > opening.noticeCount &&
      messages[messages.length - 1]?.id === opening.lastMessageId &&
      opening.viewportHeight - metricsRef.current.viewportHeight < KEYBOARD_MIN_HEIGHT
    );
  }

  /** Quem via o fim continua vendo, com a janela de mensagens no fim. */
  function keepEnd() {
    if (hasMoreAfter) return;

    if (nearEndRef.current) showListEnd(listRef);
    // O fim que aparece sem rolagem, como ao fechar o teclado, o Android não avisa.
    else if (isNearListEnd(metricsRef.current)) setNearEnd(true);
  }

  function handleContentSizeChange(width, height) {
    metricsRef.current = { ...metricsRef.current, contentHeight: height };
    if (!hasContent) return;

    if (!positionedRef.current) {
      position();
      return;
    }
    // Os avisos do histórico chegam depois das mensagens: quem abriu na primeira não lida e já via o
    // fim continua nela (cenário 1.2).
    const opening = openingRef.current;
    openingRef.current = null;
    if (opening && nearEndRef.current && onlyNoticesCameSince(opening)) {
      setNearEnd(isNearListEnd({ ...metricsRef.current, offset: 0 }));
      showRowSoon(opening.rowKey);
    } else {
      keepEnd();
    }
    // A janela não enche a tela: o trecho seguinte não esperaria uma rolagem.
    loadEdges();
  }

  // O teclado e o campo que cresce encurtam a lista por baixo.
  function handleLayout({ nativeEvent }) {
    metricsRef.current = { ...metricsRef.current, viewportHeight: nativeEvent?.layout?.height ?? 0 };
    if (positionedRef.current) keepEnd();
  }

  /** Mostra a linha depois que as alturas chegarem: as das linhas vêm em seguida à do conteúdo. */
  function showRowSoon(rowKey) {
    const list = listRef.current;
    clearTimeout(rowTimerRef.current);
    rowTimerRef.current = setTimeout(() => {
      // Até lá, uma nova carga pode ter trocado a lista, ou outras linhas ter entrado nela.
      const index = list && list === listRef.current ? list.props.data.findIndex((row) => row.key === rowKey) : -1;
      if (index >= 0) list.scrollToIndex({ index, viewPosition: 0, animated: false });
    }, 50);
  }

  // A primeira não lida ainda não foi desenhada: chega perto pela altura média
  // e tenta de novo.
  function handleScrollToIndexFailed({ index, averageItemLength }) {
    listRef.current?.scrollToOffset?.({ offset: averageItemLength * index, animated: false });
    showRowSoon(rows[index].key);
  }

  function goToEnd() {
    followEnd();
    goingToEndRef.current = true;
    onGoToEnd?.();
    listRef.current?.getScrollResponder()?.scrollToEnd({ animated: true });
  }

  function renderItem({ item }) {
    switch (item.kind) {
      case "day":
        return (
          <View style={styles.dayRow}>
            <View style={styles.dayChip}>
              <Text style={styles.dayText}>{item.day}</Text>
            </View>
          </View>
        );
      case "unread":
        return <UnreadDivider count={item.count} />;
      case "notice":
        return <Notice notice={item.entry.notice} />;
      default: {
        const { entry, day } = item;
        return (
          <MessageBubble
            canRetry={Boolean(entry.pending?.canRetry)}
            context={context}
            day={day}
            deletionRefusal={
              deletionRefusal && !entry.pending && entry.message?.id === deletionRefusal.messageId
                ? deletionRefusal
                : undefined
            }
            editExpired={Boolean(expiredEditMessageId) && entry.message?.id === expiredEditMessageId && !entry.pending}
            isOwn={entry.pending ? true : entry.message.author?.id === viewerId}
            linkPreviewUnavailable={
              !entry.pending &&
              !entry.message.linkPreview &&
              linkPreviewUnavailable.includes(entry.message.clientMessageId)
            }
            message={entry.message}
            onLongPress={
              !entry.pending && onLongPressMessage ? () => onLongPressMessage(entry.message) : undefined
            }
            onDismissEditExpired={onDismissExpiredEdit}
            onOpenInfo={
              !entry.pending && onOpenMessageInfo ? () => onOpenMessageInfo(entry.message) : undefined
            }
            onRetry={entry.pending ? () => onRetry?.(entry.pending.clientMessageId) : undefined}
            isPinned={!entry.pending && Boolean(pinnedMessageIds?.has(entry.message.id))}
            onOpenReactions={
              !entry.pending && onOpenReactions ? (emoji) => onOpenReactions(entry.message, emoji) : undefined
            }
            onToggleReaction={
              !entry.pending && onToggleReaction ? (emoji) => onToggleReaction(entry.message, emoji) : undefined
            }
            onSendAsNew={onSendAsNew}
            onJumpToReply={onJumpToReply}
            onOpenThread={!entry.pending && onOpenThread ? () => onOpenThread(entry.message) : undefined}
            onOpenImage={!entry.pending ? onOpenImage : undefined}
            isOffline={isOffline}
            showAuthor={showAuthors}
            showDelivery={showDeliveryStatus}
            status={entry.status}
          />
        );
      }
    }
  }

  let header = null;
  if (hasContent && olderStatus === "loading") header = <OlderLoading />;
  else if (hasContent && olderStatus === "error") header = <OlderFailure onRetry={onRetryOlder} />;
  else if (hasContent && hasMoreBefore === false) header = historyStart;

  return (
    <View style={styles.area}>
      <FlatList
        // Cada carga abre uma lista nova, que avisa o tamanho do conteúdo. Na mesma lista, a conversa
        // que cabe na tela ocupa o mesmo que o "Carregando", e a abertura não seria posicionada.
        key={isLoading ? "loading" : "messages"}
        ListFooterComponent={
          hasContent && endNotice ? (
            <View style={styles.endNotice}>
              <Notice notice={endNotice} />
            </View>
          ) : null
        }
        ListEmptyComponent={isLoading ? <LoadingBubbles /> : (empty ?? <DefaultEmpty />)}
        ListHeaderComponent={header}
        ItemSeparatorComponent={RowSeparator}
        accessibilityLabel="Mensagens da conversa"
        contentContainerStyle={[styles.content, hasContent || isLoading ? styles.toBottom : styles.centered]}
        data={rows}
        // As recusas e a nota "Sem prévia" mudam o balão sem mudar as linhas
        // (SPEC-031 e SPEC-032).
        extraData={rowExtras}
        initialNumToRender={INITIAL_ROWS}
        keyExtractor={(row) => row.key}
        keyboardShouldPersistTaps="handled"
        // O trecho anterior entra logo acima da primeira mensagem, e por isso é ela que segura o lugar
        // da leitura: a data e os avisos antigos continuam no topo.
        maintainVisibleContentPosition={{
          minIndexForVisible: Math.max(
            0,
            rows.findIndex((row) => row.kind === "message"),
          ),
        }}
        onContentSizeChange={handleContentSizeChange}
        onLayout={handleLayout}
        onScroll={handleScroll}
        onScrollBeginDrag={handleScrollBeginDrag}
        onScrollToIndexFailed={handleScrollToIndexFailed}
        ref={listRef}
        // Por padrão, o Android tira da tela as linhas que não aparecem, e o índice acima passa a contar
        // só as que sobram: num grupo com muitos avisos antigos, ele não acharia a mensagem.
        removeClippedSubviews={false}
        renderItem={renderItem}
        scrollEventThrottle={16}
        showsVerticalScrollIndicator={false}
        style={styles.list}
      />
      {newCount > 0 && !isLoading ? <NewMessagesButton count={newCount} onPress={goToEnd} /> : null}
    </View>
  );
}

/**
 * As linhas da `FlatList` a partir da linha do tempo agrupada por data: a
 * divisão de data e, depois dela, as entradas do grupo (mensagem, aviso ou a
 * divisão de não lidas).
 */
function rowsOf(groups) {
  const rows = [];
  for (const group of groups) {
    if (group.day) {
      rows.push({ kind: "day", key: `day-${group.day}-${keyOf(group.entries[0])}`, day: group.day });
    }
    for (const entry of group.entries) {
      rows.push({ kind: entry.kind, key: keyOf(entry), entry, day: group.day, count: entry.count });
    }
  }

  return rows;
}

function RowSeparator() {
  return <View style={styles.separator} />;
}

/** Divisão de onde começam as não lidas (CHAT 26.01). */
function UnreadDivider({ count }) {
  const label = unreadLabelOf(count);

  return (
    <View accessibilityLabel={label} accessible style={styles.unread}>
      <View style={styles.unreadLine} />
      <View style={styles.unreadChip}>
        <Text style={styles.unreadText}>{label}</Text>
      </View>
      <View style={styles.unreadLine} />
    </View>
  );
}

/** Carregando o trecho anterior (CHAT 26.03). */
function OlderLoading() {
  return (
    <View accessibilityLabel="Carregando mensagens anteriores…" accessible style={styles.older}>
      <Icon color={colors.palette.primary[600]} name="loader" size={20} />
      <Text style={styles.olderText}>Carregando mensagens anteriores…</Text>
    </View>
  );
}

/** Falha do trecho anterior, com "Tentar novamente" (CHAT 26.13). */
function OlderFailure({ onRetry }) {
  return (
    <View accessibilityLiveRegion="polite" style={styles.olderFailure}>
      <Icon color={colors.palette.red[700]} name="alert-circle" size={16} />
      <Text style={styles.olderFailureText}>Não foi possível carregar as mensagens anteriores.</Text>
      <Pressable
        accessibilityRole="button"
        hitSlop={{ top: 12, bottom: 12, left: 8, right: 8 }}
        onPress={onRetry}
      >
        <Text style={styles.olderRetry}>Tentar novamente</Text>
      </Pressable>
    </View>
  );
}

/** Ida ao fim com a contagem das mensagens novas (CHAT 26.05). */
function NewMessagesButton({ count, onPress }) {
  const label = newMessagesLabelOf(count);

  return (
    <View pointerEvents="box-none" style={styles.newWrap}>
      <Pressable
        accessibilityHint="Vai para as mensagens mais recentes"
        accessibilityLabel={label}
        accessibilityRole="button"
        onPress={onPress}
        style={styles.newButton}
      >
        <Text style={styles.newText}>{label}</Text>
        <Icon color={colors.brand.onPrimary} name="arrow-down" size={16} />
      </Pressable>
    </View>
  );
}

/**
 * Toque longo e alfinete da mensagem já confirmada (SPEC-034, CHAT 34.01 e
 * 34.05); a pendente não tem ações.
 */
function keyOf(entry) {
  if (entry.kind === "notice") return `notice-${entry.notice.id}`;
  if (entry.kind === "unread") return "unread";

  return entry.pending ? `pending-${entry.pending.clientMessageId}` : `message-${entry.message.id}`;
}

function Notice({ notice }) {
  return (
    <View
      accessibilityLabel={[notice.text, notice.time].filter(Boolean).join(", ")}
      accessible
      style={styles.notice}
    >
      {notice.icon ? <Icon color={colors.icon.muted} name={notice.icon} size={16} /> : null}
      <Text style={styles.noticeText}>{notice.text}</Text>
    </View>
  );
}

/** Esqueleto dos balões (CHAT 24.02), também enquanto a conversa carrega. */
export function LoadingBubbles() {
  return (
    <View accessibilityLabel="Carregando mensagens…" accessible style={styles.loading}>
      {SKELETON_WIDTHS.map((width, index) => (
        <View
          key={width}
          style={[styles.skeleton, { width }, index % 2 === 0 ? styles.skeletonLeft : styles.skeletonRight]}
        />
      ))}
      <Text style={styles.loadingText}>Carregando mensagens…</Text>
    </View>
  );
}

function DefaultEmpty() {
  return (
    <View style={styles.empty}>
      <View style={styles.icon}>
        <Icon color={colors.brand.primary} name="thread" size={26} />
      </View>
      <Text style={styles.title}>Nenhuma mensagem por aqui</Text>
      <Text style={styles.description}>As mensagens desta conversa aparecem aqui.</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  area: { flex: 1, backgroundColor: colors.background.default },
  list: { flex: 1 },
  content: {
    flexGrow: 1,
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    padding: 12,
  },
  centered: { justifyContent: "center" },
  toBottom: { justifyContent: "flex-end" },
  // Espaço entre as linhas e a divisão de data (CHAT 26.01 a 26.05).
  separator: { height: 10 },
  // Aviso do sistema depois da última mensagem (CHAT 25.09).
  endNotice: { marginTop: 10 },
  dayRow: { alignItems: "center", paddingVertical: 4 },
  dayChip: {
    alignSelf: "center",
    paddingHorizontal: 12,
    paddingVertical: 4,
    borderRadius: 12,
    backgroundColor: colors.palette.brown[200],
  },
  dayText: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[600],
  },
  notice: {
    alignSelf: "stretch",
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 8,
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 8,
    backgroundColor: colors.palette.grey[100],
  },
  noticeText: {
    ...typography.small,
    ...fontVariants.inter.medium,
    flexShrink: 1,
    color: colors.text.secondary,
    textAlign: "center",
  },
  loading: { gap: 8 },
  skeleton: {
    height: 52,
    borderRadius: 16,
    backgroundColor: colors.palette.grey[200],
  },
  skeletonLeft: { alignSelf: "flex-start" },
  skeletonRight: { alignSelf: "flex-end" },
  loadingText: {
    ...typography.small,
    ...fontVariants.inter.regular,
    marginTop: 4,
    color: colors.text.muted,
    textAlign: "center",
  },
  empty: { alignItems: "center", gap: 8, paddingVertical: 32 },
  icon: {
    width: 52,
    height: 52,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 26,
    backgroundColor: colors.surface.tint,
  },
  title: {
    ...typography.h6,
    ...fontVariants.montserrat.bold,
    color: colors.text.input,
    textAlign: "center",
  },
  description: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.secondary,
    textAlign: "center",
  },
  // Divisão de não lidas (CHAT 26.01).
  unread: { flexDirection: "row", alignItems: "center", gap: 10 },
  unreadLine: { flex: 1, height: 1, backgroundColor: colors.palette.primary[400] },
  unreadChip: {
    paddingHorizontal: 12,
    paddingVertical: 4,
    borderRadius: 999,
    backgroundColor: colors.palette.primary[50],
  },
  unreadText: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.semiBold,
    color: colors.palette.primary[600],
  },
  // Carregando mensagens anteriores (CHAT 26.03).
  older: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 8,
    paddingVertical: 4,
    marginBottom: 10,
  },
  olderText: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.medium,
    color: colors.palette.grey[500],
  },
  // Falha ao carregar anteriores (CHAT 26.13).
  olderFailure: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    paddingHorizontal: 12,
    paddingVertical: 10,
    marginBottom: 10,
    borderRadius: 12,
    backgroundColor: colors.palette.red[50],
  },
  olderFailureText: {
    flex: 1,
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.medium,
    color: colors.palette.red[700],
  },
  olderRetry: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.bold,
    color: colors.palette.primary[600],
  },
  // Mensagem nova — ir ao fim (CHAT 26.05): centralizado, 12 acima do rodapé.
  newWrap: { position: "absolute", left: 0, right: 0, bottom: 12, alignItems: "center" },
  newButton: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: 999,
    backgroundColor: colors.palette.primary[600],
    shadowColor: colors.palette.primary[900],
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.25,
    shadowRadius: 12,
    elevation: 4,
  },
  newText: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.semiBold,
    color: colors.brand.onPrimary,
  },
});
