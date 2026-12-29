import { router, useFocusEffect } from "expo-router";
import { useCallback, useMemo, useRef, useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import ScreenHeader from "@/components/ui/ScreenHeader";
import SearchField, { SEARCH_FIELD_APPEARANCES } from "@/components/ui/SearchField";
import StateCard from "@/components/ui/StateCard";
import { ChatLoadFailure } from "@/features/chat/components/ChatLoadStates";
import {
  ActionBar,
  ListCard,
  ListLoadingCaption,
  OfflineBanner,
  SectionLabel,
  SkeletonRows,
} from "@/features/chat/components/ChatParts";
import ConversationRow from "@/features/chat/components/ConversationRow";
import ConversationSearchResults from "@/features/chat/components/ConversationSearchResults";
import { PillTabs, RequestSummaryCard } from "@/features/chat/components/RequestParts";
import {
  CONVERSATION_KIND,
  conversationKindOf,
  formatCount,
  LOAD_FAILURE,
  loadFailureOf,
} from "@/features/chat/conversation-presentation";
import { openingParamsOf } from "@/features/chat/history-presentation";
import { CHAT_SEARCH_MAX_LENGTH, isSearchable } from "@/features/chat/new-conversation-model";
import { CHAT_TAB } from "@/features/chat/request-model";
import { normalizeSearchText } from "@/features/chat/search-model";
import useConversationPages from "@/features/chat/useConversationPages";
import useConversationRequestsSummary from "@/features/chat/useConversationRequestsSummary";
import usePresence from "@/features/chat/usePresence";
import useRealtimeStatus from "@/features/chat/useRealtimeStatus";
import NotificationsOffNotice from "@/features/notifications/components/NotificationsOffNotice";
import useServiceContext from "@/features/users/useServiceContext";
import useBackTo from "@/hooks/useBackTo";
import useDebouncedValue from "@/hooks/useDebouncedValue";
import { markUserInteraction } from "@/services/chat/realtime/user-activity";
import { colors, fontVariants, typography } from "@/theme";

const SEARCH_LABEL = "Buscar conversa ou colega";
const OFFLINE_NOTICE = "Sem internet. Os números mostram o último valor carregado.";
const OFFLINE_SEARCH_NOTICE = "Sem internet. A busca mostra só as conversas já carregadas.";

const AUTOMATIC_KINDS = new Set([CONVERSATION_KIND.GENERAL_CHANNEL, CONVERSATION_KIND.PROPERTY_CHANNEL]);

/** Se a lista tem só os canais automáticos: o primeiro acesso (CHAT 22.03). */
function hasOnlyAutomaticChannels(items) {
  return items.length > 0 && items.every((item) => AUTOMATIC_KINDS.has(conversationKindOf(item)));
}

/**
 * Lista de conversas (SPEC-022, história 2; CHAT 22.01 a 22.03, 22.21 e
 * 22.22): conversas 1 pra 1, grupos e canais na ordem da API, com o tipo de
 * cada uma. Para o colaborador ativo, nunca fica vazia, porque há o canal
 * geral; no primeiro acesso, com só os canais automáticos, a tela convida a
 * começar uma conversa.
 *
 * "Nova conversa", fixo no rodapé, abre a busca de colegas, de onde também se
 * cria o grupo e, com `chat.channels.create`, o canal (CHAT 22.04 e 22.06).
 *
 * Carregando, as conversas que já chegaram ficam no cartão, com linhas em
 * esqueleto abaixo delas e "Carregando conversas…" (CHAT 22.02): na primeira
 * carga, o cartão só tem o esqueleto; ao tentar de novo ou ao carregar mais, a
 * lista já na tela continua.
 *
 * Sem conexão, a lista já carregada continua na tela com a faixa de aviso, e a
 * criação fica bloqueada até reconectar (CHAT 22.21, DEC-017 q4). Nada é
 * guardado no aparelho. A faixa aparece também quando a conexão em tempo real
 * está fora (SPEC-024, cenário 3.1), e a lista é buscada de novo quando ela
 * volta.
 *
 * Com a SPEC-024, a linha mostra a prévia da última mensagem e a não lida, e a
 * conversa que recebe mensagem sobe para o topo pela conexão em tempo real, sem
 * recarregar a lista (CHAT 24.11; `useConversationPages`).
 *
 * SPEC-028 (T014; CHAT 28.01 e 28.09): cada linha mostra o número de não
 * lidas, cinza e com o sino cortado na silenciada, e a aba "Conversas" mostra o
 * total sem as silenciadas e sem Solicitações. Sem conexão, os números ficam no
 * último valor carregado, e a faixa diz isso.
 *
 * Com 2 caracteres ou mais em "Buscar conversa ou colega", o resultado fica no lugar da
 * lista, do cartão de solicitações e do aviso de notificações (AJUSTE-038;
 * `ConversationSearchResults`), com a linha que leva o mesmo texto à busca de mensagens.
 * Apagar o texto volta à lista.
 *
 * À direita do título, o ícone de "Mensagens salvas" abre as favoritas e as
 * categorias da pessoa, na aba Favoritas (SPEC-034, T053; CHAT 22.01, DEC-102
 * q1).
 */
export default function ConversationListScreen() {
  const context = useServiceContext();
  const { items, error, isLoading, reload, hasMore, isLoadingMore, loadMoreError, loadMore, unreadTotal } =
    useConversationPages(context);
  const { isOffline: isRealtimeOffline } = useRealtimeStatus();
  // Solicitações ficam fora desta lista (SPEC-023, CHAT 23.01).
  const requestsSummary = useConversationRequestsSummary(context);
  // Ponto de online no avatar das conversas 1 pra 1 (CHAT 22.01; SPEC-027).
  const presenceIds = useMemo(() => items.map((item) => item.counterpart?.id).filter(Boolean), [items]);
  const [search, setSearch] = useState("");
  // O texto curto vale na hora: apagar a busca volta à lista sem esperar.
  const term = useDebouncedValue(normalizeSearchText(search), 300, {
    isImmediate: (value) => !isSearchable(value),
  });
  const isSearching = isSearchable(term);
  // Durante a busca, a presença é a de quem está no resultado.
  const presenceOf = usePresence(presenceIds, { enabled: !isSearching });

  useBackTo("/home");
  const searchFieldRef = useRef(null);
  // Voltar à lista conta como interação para a conexão em tempo real
  // (ADR-043, item 4). Ao sair dela, o campo perde o foco: sem isso, o teclado podia
  // cobrir a tela que abre ou reaparecer na volta.
  useFocusEffect(
    useCallback(() => {
      markUserInteraction();

      return () => searchFieldRef.current?.blur?.();
    }, []),
  );

  // A conversa abre pelo item da lista: na primeira não lida ou nas mais
  // recentes (SPEC-026, T030), sem esperar `getConversation`.
  function openConversation(conversation) {
    const query = Object.entries(openingParamsOf(conversation))
      .map(([key, value]) => `${key}=${encodeURIComponent(value)}`)
      .join("&");
    router.push(`/chat/${encodeURIComponent(conversation.id)}?${query}`);
  }

  function startConversation() {
    router.push("/chat/new");
  }

  function openSavedMessages() {
    router.push("/chat/saved");
  }

  function openRequests() {
    router.replace("/chat/requests");
  }

  const failure = isLoading ? null : loadFailureOf(error);
  // Com a lista já na tela, a falha de uma nova carga não a tira de lá.
  const keepsList = Boolean(error) && items.length > 0;
  // Durante a busca, a falha guardada da lista não conta: a internet já pode ter voltado, e
  // os pedidos da busca mostram a própria falha, com "Tentar novamente".
  const isOffline =
    isRealtimeOffline || (failure === LOAD_FAILURE.OFFLINE && !(isSearching && keepsList));
  const showsOfflineBanner = isOffline && items.length > 0;
  const isFetching = isLoading || isLoadingMore;

  function renderContent() {
    if (isLoading && items.length === 0) {
      return (
        <>
          <ListCard accessibilityLabel="Conversas">
            <SkeletonRows count={4} />
          </ListCard>
          <ListLoadingCaption label="Carregando conversas…" />
        </>
      );
    }

    if (!isLoading && error && !keepsList) {
      return (
        <ChatLoadFailure
          errorTitle="Não foi possível carregar as conversas"
          failure={failure}
          onRetry={reload}
        />
      );
    }

    if (isSearching) {
      return (
        <ConversationSearchResults
          context={context}
          hasMore={hasMore}
          isOffline={isOffline}
          items={items}
          onClear={() => setSearch("")}
          onOpenConversation={openConversation}
          term={term}
        />
      );
    }

    // Só quem ainda não está ativo recebe a lista vazia (contrato,
    // `listConversations`).
    if (items.length === 0) {
      return (
        <StateCard
          description="Assim que o seu acesso estiver ativo, o canal geral e o canal da sua propriedade aparecem aqui."
          icon="thread"
          title="Nenhuma conversa ainda"
        />
      );
    }

    const loadMoreFailure = isFetching ? null : loadFailureOf(loadMoreError);

    return (
      <>
        <SectionLabel
          right={<Text style={styles.order}>Mais recentes primeiro</Text>}
          labelStyle={styles.total}
        >
          {/* Paginação por cursor: o total só se conhece com a última página. */}
          {hasMore ? "Conversas" : `${formatCount(items.length)} ${items.length === 1 ? "conversa" : "conversas"}`}
        </SectionLabel>
        <ListCard accessibilityLabel="Conversas">
          {items.map((conversation, index) => (
            <ConversationRow
              conversation={conversation}
              isLast={index === items.length - 1 && !isFetching}
              key={conversation.id}
              onPress={openConversation}
              presence={presenceOf(conversation.counterpart?.id)}
              viewerId={context.userId}
            />
          ))}
          {isFetching ? <SkeletonRows count={3} /> : null}
        </ListCard>
        {isFetching ? <ListLoadingCaption label="Carregando conversas…" /> : null}
        {hasOnlyAutomaticChannels(items) && !hasMore && !isFetching ? (
          <StateCard
            description="Você já participa do canal geral e do canal da sua propriedade. Procure um colega pelo nome para conversar."
            icon="message-plus"
            title="Comece uma conversa"
          />
        ) : null}
        {loadMoreFailure ? (
          <InlineAlert
            description={
              loadMoreFailure === LOAD_FAILURE.OFFLINE
                ? "Verifique sua internet e tente novamente."
                : "Tente novamente em alguns instantes."
            }
            title={
              loadMoreFailure === LOAD_FAILURE.OFFLINE
                ? "Sem conexão"
                : "Não foi possível carregar mais conversas"
            }
            tone={ALERT_TONES.DANGER}
          />
        ) : null}
        {hasMore && !isFetching ? (
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            label={loadMoreFailure ? "Tentar novamente" : "Carregar mais conversas"}
            onPress={loadMore}
            size={BUTTON_SIZES.MEDIUM}
            style={styles.loadMore}
          />
        ) : null}
      </>
    );
  }

  return (
    <View style={styles.screen}>
      <KeyboardAwareScrollView
        contentContainerStyle={styles.content}
        extraBottomInset={24}
        showsVerticalScrollIndicator={false}
      >
        {showsOfflineBanner ? (
          <OfflineBanner icon="wifi-off" message={isSearching ? OFFLINE_SEARCH_NOTICE : OFFLINE_NOTICE} />
        ) : null}
        <ScreenHeader
          action={
            <Pressable
              accessibilityLabel="Mensagens salvas"
              accessibilityRole="button"
              onPress={openSavedMessages}
              style={({ pressed }) => [styles.savedButton, pressed && styles.pressed]}
            >
              <Icon color={colors.palette.grey[900]} name="bookmark" size={24} />
            </Pressable>
          }
          subtitle="Converse com a equipe da rede."
          title="Chat"
          variant="frame"
        />
        <SearchField
          accessibilityLabel={SEARCH_LABEL}
          appearance={SEARCH_FIELD_APPEARANCES.FRAME}
          highlightOnFocus
          inputRef={searchFieldRef}
          maxLength={CHAT_SEARCH_MAX_LENGTH}
          onChangeText={setSearch}
          onClear={() => setSearch("")}
          placeholder={SEARCH_LABEL}
          value={search}
        />
        <PillTabs
          accessibilityLabel="Chat"
          onChange={(tab) => (tab === CHAT_TAB.REQUESTS ? openRequests() : undefined)}
          tabs={[
            { value: CHAT_TAB.CONVERSATIONS, label: "Conversas", count: unreadTotal },
            { value: CHAT_TAB.REQUESTS, label: "Solicitações", count: requestsSummary.pendingCount },
          ]}
          value={CHAT_TAB.CONVERSATIONS}
        />
        {isSearching ? null : (
          <>
            {/* Notificações desligadas no celular, entre as abas e a lista (NOTIF 40.11). */}
            <NotificationsOffNotice />
            <RequestSummaryCard
              count={requestsSummary.pendingCount}
              onPress={openRequests}
              preview={requestsSummary.preview}
            />
          </>
        )}
        {renderContent()}
      </KeyboardAwareScrollView>
      <ActionBar
        action={{
          accessibilityHint: "Busca um colega para conversar ou cria um grupo",
          disabled: isOffline,
          label: "Nova conversa",
          onPress: startConversation,
        }}
        caption={isOffline ? "Criar conversa e grupo fica disponível quando a conexão voltar." : null}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  content: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 24,
    gap: 16,
  },
  total: { ...typography.p, color: colors.palette.grey[900] },
  order: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.medium,
    color: colors.palette.grey[500],
  },
  loadMore: { alignSelf: "center", borderRadius: 10 },
  // Botão de ícone de 44 do CHAT 22.01 (SPEC-034, T053).
  savedButton: { width: 44, height: 44, alignItems: "center", justifyContent: "center" },
  pressed: { opacity: 0.72 },
});
