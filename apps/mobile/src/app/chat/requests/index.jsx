import { router, useFocusEffect } from "expo-router";
import { useCallback, useEffect, useRef, useState } from "react";
import { Keyboard, StyleSheet, Text, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import ScreenHeader from "@/components/ui/ScreenHeader";
import SearchField, { SEARCH_FIELD_APPEARANCES } from "@/components/ui/SearchField";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import { ListCard, OfflineBanner, SkeletonRows } from "@/features/chat/components/ChatParts";
import {
  FilterPills,
  PillTabs,
  RequestRow,
  TintNote,
} from "@/features/chat/components/RequestParts";
import { LOAD_FAILURE, loadFailureOf } from "@/features/chat/conversation-presentation";
import { CHAT_SEARCH_MAX_LENGTH, isSearchable } from "@/features/chat/new-conversation-model";
import {
  ARCHIVED_HINT,
  CHAT_TAB,
  emptyFolderOf,
  filteredCountCaptionOf,
  INBOX_HINT,
  noResultsDescriptionOf,
  REQUEST_FILTERS,
  REQUESTS_OFFLINE_NOTICE,
} from "@/features/chat/request-model";
import useConversationRequests from "@/features/chat/useConversationRequests";
import useConversationRequestsSummary from "@/features/chat/useConversationRequestsSummary";
import useRealtimeStatus from "@/features/chat/useRealtimeStatus";
import useServiceContext from "@/features/users/useServiceContext";
import useBackTo from "@/hooks/useBackTo";
import useDebouncedValue from "@/hooks/useDebouncedValue";
import { markUserInteraction } from "@/services/chat/realtime/user-activity";
import { REQUEST_FOLDER } from "@/services/chat/chat-types";
import { colors, fontVariants } from "@/theme";

/** Folga acima da busca quando ela sobe para o topo da rolagem. */
const TOOLS_TOP_MARGIN = 12;

/**
 * Solicitações (SPEC-023, histórias 1 e 3; CHAT 23.02 a 23.06, 23.11, 23.12,
 * 23.20 e 23.21): as conversas 1 pra 1 novas que esperam o aceite, em "Novas"
 * e "Arquivadas", com a busca pelo nome de quem enviou e o filtro Sede ou
 * Hotel. A busca espera 300 ms depois da última tecla; a busca e o filtro são
 * aplicados pelo servidor (`listConversationRequests`).
 *
 * Tocar numa solicitação abre a conversa, que mostra aceitar, arquivar e
 * excluir no lugar do campo de escrever (CHAT 23.07). Sem internet, a lista já
 * carregada fica na tela com a faixa de aviso, e as ações ficam bloqueadas na
 * conversa (CHAT 23.20).
 */
export default function ConversationRequestsScreen() {
  const context = useServiceContext();
  useBackTo("/chat");
  const [folder, setFolder] = useState(REQUEST_FOLDER.INBOX);
  const [search, setSearch] = useState("");
  const [propertyType, setPropertyType] = useState(null);
  // O termo curto vale na hora: limpar a busca não mostra, por um instante, o
  // resultado anterior.
  const term = useDebouncedValue(search.trim(), 300, { isImmediate: (value) => !isSearchable(value) });
  const requests = useConversationRequests({ folder, term, propertyType }, context);
  const summary = useConversationRequestsSummary(context);
  const { isOffline: isRealtimeOffline } = useRealtimeStatus();

  useFocusEffect(
    useCallback(() => {
      markUserInteraction();
    }, []),
  );

  function changeFolder(next) {
    setFolder(next);
    clearSearchAndFilter();
  }

  function clearSearchAndFilter() {
    setSearch("");
    setPropertyType(null);
  }

  function openRequest(request) {
    router.push(`/chat/${encodeURIComponent(request.conversationId)}`);
  }

  const failure = requests.isLoading ? null : loadFailureOf(requests.error);
  const keepsList = Boolean(requests.error) && requests.items.length > 0;
  const showsOffline =
    (failure === LOAD_FAILURE.OFFLINE && keepsList) || (isRealtimeOffline && requests.items.length > 0);
  const isFiltered = Boolean(search.trim() || propertyType);
  const hasItems = requests.items.length > 0;
  const isEmptyFolder = !requests.isLoading && !requests.error && !hasItems && !isFiltered;
  const showsTools = !isEmptyFolder && !(requests.error && !keepsList);
  const hasNoResults = !requests.isLoading && !requests.error && !hasItems && isFiltered;

  // Com o teclado aberto, "Limpar busca e filtro" ficava atrás dele (cenário 3.3). A
  // busca sobe para o topo, e o cartão inteiro cabe acima do teclado.
  const scrollRef = useRef(null);
  const toolsTopRef = useRef(0);
  useEffect(() => {
    if (!hasNoResults || !Keyboard.isVisible()) return undefined;

    const frame = requestAnimationFrame(() =>
      scrollRef.current?.scrollTo({ y: Math.max(0, toolsTopRef.current - TOOLS_TOP_MARGIN), animated: true }),
    );
    return () => cancelAnimationFrame(frame);
  }, [hasNoResults, term, propertyType]);

  function renderList() {
    if (requests.isLoading && !hasItems) {
      return (
        <ListCard accessibilityLabel="Carregando solicitações">
          <SkeletonRows count={3} />
        </ListCard>
      );
    }

    if (requests.error && !keepsList) {
      // CHAT 23.21.
      return (
        <StateCard
          action={{ label: "Tentar novamente", onPress: requests.reload }}
          description="Confira sua internet e tente novamente."
          icon="alert-circle"
          title="Não foi possível carregar as solicitações"
          tone={STATE_CARD_TONES.WARNING}
        />
      );
    }

    if (!hasItems && isFiltered) {
      // CHAT 23.06.
      return (
        <StateCard
          action={{ label: "Limpar busca e filtro", onPress: clearSearchAndFilter }}
          description={noResultsDescriptionOf(search, propertyType)}
          icon="search"
          title="Nenhuma solicitação encontrada"
        />
      );
    }

    if (!hasItems) {
      // CHAT 23.04 e 23.12.
      const empty = emptyFolderOf(folder);
      return <StateCard description={empty.description} icon={empty.icon} title={empty.title} />;
    }

    const caption = filteredCountCaptionOf(requests.items.length, propertyType);
    const loadMoreFailure = requests.isLoadingMore ? null : loadFailureOf(requests.loadMoreError);

    return (
      <>
        {caption && !requests.hasMore ? <Text style={styles.caption}>{caption}</Text> : null}
        <ListCard accessibilityLabel={folder === REQUEST_FOLDER.ARCHIVED ? "Solicitações arquivadas" : "Solicitações"}>
          {requests.items.map((request, index) => (
            <RequestRow
              isLast={index === requests.items.length - 1 && !requests.isLoadingMore}
              key={request.conversationId}
              onPress={openRequest}
              request={request}
            />
          ))}
          {requests.isLoadingMore ? <SkeletonRows count={2} /> : null}
        </ListCard>
        {loadMoreFailure ? (
          <InlineAlert
            description="Tente novamente em alguns instantes."
            title="Não foi possível carregar mais solicitações"
            tone={ALERT_TONES.DANGER}
          />
        ) : null}
        {requests.hasMore && !requests.isLoadingMore ? (
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            label={loadMoreFailure ? "Tentar novamente" : "Carregar mais solicitações"}
            onPress={requests.loadMore}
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
        keyboardShouldPersistTaps="handled"
        ref={scrollRef}
        showsVerticalScrollIndicator={false}
      >
        {showsOffline ? <OfflineBanner message={REQUESTS_OFFLINE_NOTICE} /> : null}
        <ScreenHeader subtitle="Converse com a equipe da rede." title="Chat" variant="frame" />
        <PillTabs
          accessibilityLabel="Chat"
          onChange={(tab) => (tab === CHAT_TAB.CONVERSATIONS ? router.replace("/chat") : undefined)}
          tabs={[
            { value: CHAT_TAB.CONVERSATIONS, label: "Conversas" },
            { value: CHAT_TAB.REQUESTS, label: "Solicitações", count: summary.pendingCount },
          ]}
          value={CHAT_TAB.REQUESTS}
        />
        <PillTabs
          accessibilityLabel="Pastas de Solicitações"
          onChange={changeFolder}
          tabs={[
            { value: REQUEST_FOLDER.INBOX, label: "Novas", count: summary.pendingCount },
            { value: REQUEST_FOLDER.ARCHIVED, label: "Arquivadas" },
          ]}
          value={folder}
        />
        {folder === REQUEST_FOLDER.ARCHIVED && showsTools && !requests.isLoading ? (
          <TintNote icon="bell-off" message={ARCHIVED_HINT} />
        ) : null}
        {folder === REQUEST_FOLDER.INBOX && hasItems && !isFiltered ? (
          <Text style={styles.hint}>{INBOX_HINT}</Text>
        ) : null}
        {showsTools ? (
          <View
            onLayout={(event) => {
              toolsTopRef.current = event.nativeEvent.layout.y;
            }}
            style={styles.tools}
          >
            <SearchField
              accessibilityLabel="Buscar solicitação pelo nome"
              appearance={SEARCH_FIELD_APPEARANCES.FRAME}
              highlightOnFocus
              maxLength={CHAT_SEARCH_MAX_LENGTH}
              onChangeText={setSearch}
              onClear={() => setSearch("")}
              placeholder="Buscar por nome"
              style={styles.search}
              value={search}
            />
            <FilterPills onChange={setPropertyType} options={REQUEST_FILTERS} value={propertyType} />
          </View>
        ) : null}
        {renderList()}
      </KeyboardAwareScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  content: {
    paddingBottom: 24,
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 24,
    gap: 16,
  },
  hint: { fontSize: 13, lineHeight: 19, ...fontVariants.inter.regular, color: colors.palette.grey[500] },
  caption: { fontSize: 13, lineHeight: 19, ...fontVariants.inter.medium, color: colors.text.secondary },
  tools: { gap: 16 },
  search: { flexGrow: 0, flexShrink: 0, flexBasis: "auto" },
  loadMore: { alignSelf: "center", borderRadius: 10 },
});
