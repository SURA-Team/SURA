import { router } from "expo-router";
import { useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import BackButton from "@/components/ui/BackButton";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import EmptyState from "@/components/ui/EmptyState";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import ScreenHeader from "@/components/ui/ScreenHeader";
import SearchField from "@/components/ui/SearchField";
import SkeletonList from "@/components/ui/SkeletonList";
import { ChatLoadFailure } from "@/features/chat/components/ChatLoadStates";
import ColleagueRow from "@/features/chat/components/ColleagueRow";
import { LOAD_FAILURE, loadFailureOf } from "@/features/chat/conversation-presentation";
import {
  CHAT_SEARCH_MAX_LENGTH,
  CHAT_SEARCH_MIN_LENGTH,
  isSearchable,
  OPEN_FAILURE,
  openFailureNoticeOf,
  openFailureOf,
} from "@/features/chat/new-conversation-model";
import useDirectorySearch from "@/features/chat/useDirectorySearch";
import useServiceContext from "@/features/users/useServiceContext";
import useBackTo from "@/hooks/useBackTo";
import useDebouncedValue from "@/hooks/useDebouncedValue";
import { openDirectConversation } from "@/services/chat/chat-service";
import { colors, fontVariants, typography } from "@/theme";

const OFFLINE_SEARCH_DESCRIPTION =
  "Verifique sua internet. A busca de colegas e a criação de conversas voltam assim que a conexão voltar.";

/**
 * Nova conversa (SPEC-022, história 1; CHAT 22.04 e 22.05): busca de colegas
 * pelo nome e abertura da conversa 1 pra 1 com o colega tocado.
 *
 * A busca vai ao servidor com 2 caracteres ou mais (`searchChatDirectory`) e
 * mostra só nome, foto, cargo e propriedade (cenário 1.1). Tocar num colega
 * chama `openDirectConversation`, que devolve a conversa existente (200,
 * cenário 1.3) ou a cria (201), e a conversa abre no lugar desta tela. Quem
 * pode conversar com quem é decidido pelo Serviço de Chat: a tela só mostra a
 * recusa (cenário 1.4, princípio VIII). Sem conexão, a criação fica bloqueada
 * até a busca voltar a responder (CHAT 22.21).
 */
export default function NewConversationScreen() {
  const context = useServiceContext();
  const leave = useBackTo("/chat");
  const [search, setSearch] = useState("");
  // O termo curto vale na hora: apagar a busca não mostra, por um instante, o
  // resultado anterior.
  const term = useDebouncedValue(search.trim(), 300, { isImmediate: (value) => !isSearchable(value) });
  const results = useDirectorySearch(term, context);
  const [openingId, setOpeningId] = useState(null);
  const [openFailure, setOpenFailure] = useState(null);

  const isOfflineBlocked = openFailure?.failure === OPEN_FAILURE.OFFLINE;
  const openNotice = openFailure ? openFailureNoticeOf(openFailure.failure, openFailure.name) : null;

  async function openWith(profile) {
    if (openingId || isOfflineBlocked) return;

    setOpeningId(profile.id);
    setOpenFailure(null);

    try {
      const conversation = await openDirectConversation({ userId: profile.id }, context);
      // A conversa toma o lugar da busca: voltar dela leva à lista.
      router.replace(`/chat/${encodeURIComponent(conversation.id)}`);
    } catch (caught) {
      const failure = openFailureOf(caught);
      setOpenFailure({ failure, name: profile.name });
      setOpeningId(null);

      // O colega deixou de estar disponível depois da busca: o resultado novo
      // já não o mostra.
      if (failure === OPEN_FAILURE.USER_UNAVAILABLE) results.reload();
    }
  }

  function retryAfterOffline() {
    setOpenFailure(null);
    results.reload();
  }

  function handleSearchChange(value) {
    setSearch(value);
    if (!isOfflineBlocked) setOpenFailure(null);
  }

  function renderResults() {
    if (results.isIdle) {
      return (
        <Text style={styles.hint}>
          {`Digite ao menos ${CHAT_SEARCH_MIN_LENGTH} letras do nome do colega.`}
        </Text>
      );
    }

    if (results.isLoading) return <SkeletonList count={4} label="Buscando colegas…" />;

    if (results.error) {
      return (
        <ChatLoadFailure
          errorTitle="Não foi possível buscar os colegas"
          failure={loadFailureOf(results.error)}
          offlineDescription={OFFLINE_SEARCH_DESCRIPTION}
          onRetry={retryAfterOffline}
        />
      );
    }

    if (results.items.length === 0) {
      return (
        <EmptyState
          description="Confira o nome digitado. A busca mostra só colegas ativos."
          iconName="search"
          title="Nenhum colega encontrado"
        />
      );
    }

    const loadMoreFailure = loadFailureOf(results.loadMoreError);

    return (
      <>
        <View accessibilityLabel="Colegas encontrados" style={styles.list}>
          {results.items.map((profile) => (
            <ColleagueRow
              busy={openingId === profile.id}
              disabled={Boolean(openingId) || isOfflineBlocked}
              key={profile.id}
              onPress={openWith}
              profile={profile}
            />
          ))}
        </View>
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
                : "Não foi possível carregar mais colegas"
            }
            tone={ALERT_TONES.DANGER}
          />
        ) : null}
        {results.hasMore ? (
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            label={loadMoreFailure ? "Tentar novamente" : "Carregar mais colegas"}
            loading={results.isLoadingMore}
            loadingLabel="Carregando…"
            onPress={results.loadMore}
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
        showsVerticalScrollIndicator={false}
      >
        <BackButton accessibilityLabel="Voltar às conversas" onPress={leave} />
        <ScreenHeader subtitle="Encontre um colega pelo nome." title="Nova conversa" />
        <SearchField
          accessibilityLabel="Buscar colega pelo nome"
          maxLength={CHAT_SEARCH_MAX_LENGTH}
          onChangeText={handleSearchChange}
          placeholder="Buscar colega pelo nome"
          style={styles.search}
          value={search}
        />
        {openNotice ? (
          <View style={styles.notice}>
            <InlineAlert
              description={openNotice.description}
              title={openNotice.title}
              tone={isOfflineBlocked ? ALERT_TONES.WARNING : ALERT_TONES.DANGER}
            />
            {isOfflineBlocked ? (
              <Button
                buttonStyle={BUTTON_STYLES.OUTLINE}
                label="Tentar novamente"
                onPress={retryAfterOffline}
                size={BUTTON_SIZES.MEDIUM}
                style={styles.loadMore}
              />
            ) : null}
          </View>
        ) : null}
        {renderResults()}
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
    paddingTop: 16,
    gap: 16,
  },
  search: { flex: 0 },
  notice: { gap: 12 },
  hint: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.muted,
  },
  list: {
    borderTopWidth: 1,
    borderTopColor: colors.border.subtle,
  },
  loadMore: { alignSelf: "center", borderRadius: 10 },
});
