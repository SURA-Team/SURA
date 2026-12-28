import { router } from "expo-router";
import { useMemo, useState } from "react";
import { StyleSheet, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import PageHeading, { PAGE_HEADING_APPEARANCES } from "@/components/ui/PageHeading";
import SearchField, { SEARCH_FIELD_APPEARANCES } from "@/components/ui/SearchField";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard from "@/components/ui/StateCard";
import { ChatLoadFailure } from "@/features/chat/components/ChatLoadStates";
import {
  Caption,
  ListCard,
  OptionRow,
  rowDivider,
  SectionLabel,
} from "@/features/chat/components/ChatParts";
import ColleagueRow from "@/features/chat/components/ColleagueRow";
import { formatCount, LOAD_FAILURE, loadFailureOf } from "@/features/chat/conversation-presentation";
import { CREATE_KIND } from "@/features/chat/group-model";
import {
  CHAT_SEARCH_MAX_LENGTH,
  isSearchable,
  OPEN_FAILURE,
  openFailureNoticeOf,
  openFailureOf,
} from "@/features/chat/new-conversation-model";
import { RESTRICTED_CONTACT_TAG } from "@/features/chat/request-model";
import useDirectorySearch from "@/features/chat/useDirectorySearch";
import usePresence from "@/features/chat/usePresence";
import useServiceContext from "@/features/users/useServiceContext";
import useBackTo from "@/hooks/useBackTo";
import useDebouncedValue from "@/hooks/useDebouncedValue";
import { usePermissionsState } from "@/hooks/useUserPermissions";
import { openDirectConversation } from "@/services/chat/chat-service";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { colors } from "@/theme";

// SPEC-027 (T043; CHAT 27.03): a página tem pessoa de perfil restrito, que
// aparece sem indicador para quem não pode conversar com ela (FR-005a).
export const RESTRICTED_PRESENCE_NOTICE = "Só quem pode conversar com estas pessoas vê se elas estão online.";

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
 * propriedade (cenário 1.1). Tocar num colega chama `openDirectConversation`,
 * que devolve a conversa existente (200, cenário 1.3) ou a cria (201), e a
 * conversa abre no lugar desta tela. Quem pode conversar com quem é decidido
 * pelo Serviço de Chat: a tela só mostra a recusa (cenário 1.4, princípio
 * VIII). Sem conexão, a criação fica bloqueada até a busca voltar a responder.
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
  const [openingId, setOpeningId] = useState(null);
  // SPEC-027 (T033): presença dos colegas exibidos, até 100.
  const presenceIds = useMemo(() => (results.items ?? []).map((profile) => profile.id), [results.items]);
  const presenceOf = usePresence(presenceIds);
  const hasRestricted = (results.items ?? []).some((profile) => profile.contactRestricted);
  const [openFailure, setOpenFailure] = useState(null);

  const isOfflineBlocked = openFailure?.failure === OPEN_FAILURE.OFFLINE;
  const openNotice = openFailure ? openFailureNoticeOf(openFailure.failure, openFailure.name) : null;

  async function openWith(profile) {
    if (openingId || isOfflineBlocked) return;

    // Pessoa de perfil restrito, sem a permissão: o aviso, sem criar conversa
    // (SPEC-023, cenário 2.1; CHAT 23.15). O servidor recusaria com 403.
    if (profile.contactRestricted) {
      router.push(`/chat/restricted?profile=${encodeURIComponent(JSON.stringify(profile))}`);
      return;
    }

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
      return (
        <StateCard
          action={results.isSuggestion ? undefined : { label: "Limpar busca", onPress: clearSearch }}
          description="Confira o nome digitado ou busque por parte dele."
          icon="search"
          title="Nenhum colega encontrado"
        />
      );
    }

    const loadMoreFailure = loadFailureOf(results.loadMoreError);

    return (
      <>
        <SectionLabel>
          {results.isSuggestion ? "SUGESTÕES" : `COLEGAS · ${formatCount(results.totalItems)}`}
        </SectionLabel>
        <ListCard accessibilityLabel="Colegas encontrados">
          {results.items.map((profile, index) => (
            <ColleagueRow
              busy={openingId === profile.id}
              disabled={Boolean(openingId) || isOfflineBlocked}
              isLast={index === results.items.length - 1}
              key={profile.id}
              onPress={openWith}
              presence={presenceOf(profile.id)}
              profile={profile}
              tag={profile.contactRestricted ? RESTRICTED_CONTACT_TAG : undefined}
            />
          ))}
        </ListCard>
        {hasRestricted ? <InlineAlert description={RESTRICTED_PRESENCE_NOTICE} /> : null}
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
        <Caption>O Chat mostra só nome, foto, cargo e propriedade dos colegas.</Caption>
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
              disabled={isOfflineBlocked}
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
              disabled={isOfflineBlocked}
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
    paddingTop: 11,
    gap: 16,
  },
  // Fora de uma linha, o campo não cresce: `flex: 0` zeraria a altura na web.
  search: { flexGrow: 0, flexShrink: 0, flexBasis: "auto" },
  notice: { gap: 12 },
  loadMore: { alignSelf: "center", borderRadius: 10 },
});
