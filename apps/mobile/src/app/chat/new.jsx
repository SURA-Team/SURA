import { router } from "expo-router";
import { useMemo, useState } from "react";
import { StyleSheet, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import PageHeading, { PAGE_HEADING_APPEARANCES } from "@/components/ui/PageHeading";
import SearchField, { SEARCH_FIELD_APPEARANCES } from "@/components/ui/SearchField";
import SkeletonList from "@/components/ui/SkeletonList";
import { ChatLoadFailure } from "@/features/chat/components/ChatLoadStates";
import { ListCard, OptionRow, rowDivider } from "@/features/chat/components/ChatParts";
import ColleagueList, { NoMatchState, OpenFailureNotice } from "@/features/chat/components/ColleagueList";
import { formatCount, loadFailureOf } from "@/features/chat/conversation-presentation";
import { CREATE_KIND } from "@/features/chat/group-model";
import { CHAT_SEARCH_MAX_LENGTH, isSearchable } from "@/features/chat/new-conversation-model";
import useDirectorySearch from "@/features/chat/useDirectorySearch";
import useOpenColleague from "@/features/chat/useOpenColleague";
import usePresence from "@/features/chat/usePresence";
import useServiceContext from "@/features/users/useServiceContext";
import useBackTo from "@/hooks/useBackTo";
import useDebouncedValue from "@/hooks/useDebouncedValue";
import { usePermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { colors } from "@/theme";

const OFFLINE_SEARCH_DESCRIPTION =
  "Verifique sua internet. A busca de colegas e a criação de conversas voltam assim que a conexão voltar.";

/**
 * Nova conversa (SPEC-022, histórias 1, 3 e 4; CHAT 22.04 a 22.06): as opções
 * de criar grupo e, com `chat.channels.create`, canal (cenário 4.2), e a busca
 * de colegas para a conversa 1 pra 1.
 *
 * Antes de digitar, a lista mostra as sugestões: os colegas ativos que o
 * contrato devolve sem `search`. Com 2 caracteres ou mais, a busca vai ao
 * servidor pelo nome (`searchChatDirectory`) e mostra só nome, foto, cargo e
 * propriedade (cenário 1.1). Tocar num colega abre a conversa existente
 * (cenário 1.3) ou a cria, no lugar desta tela; a recusa do servidor vira aviso
 * (cenário 1.4; `useOpenColleague`). Sem conexão, a criação fica bloqueada até a
 * busca voltar a responder.
 */
export default function NewConversationScreen() {
  const context = useServiceContext();
  const leave = useBackTo("/chat");
  const { can } = usePermissionsState();
  const canCreateChannel = can(PERMISSIONS.CHAT_CHANNELS_CREATE);
  const [search, setSearch] = useState("");
  // O termo curto vale na hora: apagar a busca não mostra, por um instante, o
  // resultado anterior.
  const term = useDebouncedValue(search.trim(), 300, { isImmediate: (value) => !isSearchable(value) });
  const results = useDirectorySearch(term, context);
  const opening = useOpenColleague(context, {
    // A conversa toma o lugar da busca: voltar dela leva à lista.
    onOpen: (conversation) => router.replace(`/chat/${encodeURIComponent(conversation.id)}`),
    onUnavailable: results.reload,
  });
  // SPEC-027 (T033): presença dos colegas exibidos, até 100.
  const presenceIds = useMemo(() => (results.items ?? []).map((profile) => profile.id), [results.items]);
  const presenceOf = usePresence(presenceIds);

  function retryAfterOffline() {
    opening.clearFailure();
    results.reload();
  }

  function handleSearchChange(value) {
    setSearch(value);
    if (!opening.isOfflineBlocked) opening.clearFailure();
  }

  function clearSearch() {
    handleSearchChange("");
  }

  function renderResults() {
    if (results.isLoading) return <SkeletonList count={3} label="Buscando colegas…" />;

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
      return <NoMatchState onClear={results.isSuggestion ? undefined : clearSearch} />;
    }

    return (
      <ColleagueList
        colleagues={results.items}
        directory={results}
        label={results.isSuggestion ? "SUGESTÕES" : `COLEGAS · ${formatCount(results.totalItems)}`}
        opening={opening}
        presenceOf={presenceOf}
      />
    );
  }

  return (
    <View style={styles.screen}>
      <KeyboardAwareScrollView
        contentContainerStyle={styles.content}
        keyboardShouldPersistTaps="handled"
        showsVerticalScrollIndicator={false}
      >
        <PageHeading
          appearance={PAGE_HEADING_APPEARANCES.FRAME}
          backAccessibilityLabel="Voltar às conversas"
          onBack={leave}
          title="Nova conversa"
        />
        <ListCard accessibilityLabel="Criar">
          <View style={canCreateChannel ? rowDivider : undefined}>
            <OptionRow
              accessibilityHint="Cria um grupo com colegas escolhidos"
              description="Escolha os participantes"
              disabled={opening.isOfflineBlocked}
              icon="users"
              onPress={() => router.push("/chat/create")}
              title="Novo grupo"
            />
          </View>
          {/* Sem `chat.channels.create`, a opção não aparece (CHAT 22.06). */}
          {canCreateChannel ? (
            <OptionRow
              accessibilityHint="Cria um canal em que só publica quem você liberar"
              description="Só quem você liberar pode escrever. Os outros leem."
              disabled={opening.isOfflineBlocked}
              icon="hash"
              onPress={() => router.push(`/chat/create?kind=${CREATE_KIND.CHANNEL}`)}
              title="Novo canal"
            />
          ) : null}
        </ListCard>
        <SearchField
          accessibilityLabel="Buscar colega pelo nome"
          appearance={SEARCH_FIELD_APPEARANCES.FRAME}
          highlightOnFocus
          maxLength={CHAT_SEARCH_MAX_LENGTH}
          onChangeText={handleSearchChange}
          onClear={clearSearch}
          placeholder="Buscar colega pelo nome"
          value={search}
        />
        <OpenFailureNotice onRetry={retryAfterOffline} opening={opening} />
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
    paddingTop: 11,
    gap: 16,
  },
});
