import { router } from "expo-router";
import { ScrollView, StyleSheet, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import EmptyState from "@/components/ui/EmptyState";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import ScreenHeader from "@/components/ui/ScreenHeader";
import SkeletonList from "@/components/ui/SkeletonList";
import { ChatLoadFailure } from "@/features/chat/components/ChatLoadStates";
import ConversationRow from "@/features/chat/components/ConversationRow";
import { LOAD_FAILURE, loadFailureOf } from "@/features/chat/conversation-presentation";
import useConversationPages from "@/features/chat/useConversationPages";
import useServiceContext from "@/features/users/useServiceContext";
import useBackTo from "@/hooks/useBackTo";
import { usePermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { colors } from "@/theme";

/**
 * Lista de conversas (SPEC-022, história 2; CHAT 22.01 a 22.03): conversas 1
 * pra 1, grupos e canais na ordem da API, com o tipo de cada uma. Para o
 * colaborador ativo, nunca fica vazia, porque há o canal geral. "Nova
 * conversa" abre a busca de colegas (história 1), e "Criar grupo", a criação
 * do grupo (história 3). Com `chat.channels.create`, o botão vira "Criar grupo
 * ou canal", porque a mesma tela também cria o canal manual (cenário 4.2).
 */
export default function ConversationListScreen() {
  const context = useServiceContext();
  const { can } = usePermissionsState();
  const canCreateChannel = can(PERMISSIONS.CHAT_CHANNELS_CREATE);
  const { items, error, isLoading, reload, hasMore, isLoadingMore, loadMoreError, loadMore } =
    useConversationPages(context);

  useBackTo("/home");

  function openConversation(conversation) {
    router.push(`/chat/${encodeURIComponent(conversation.id)}`);
  }

  function startConversation() {
    router.push("/chat/new");
  }

  function createGroup() {
    router.push("/chat/create");
  }

  // Sem conexão, a criação de conversa e de grupo fica bloqueada até a lista
  // voltar a carregar (CHAT 22.21).
  const isOffline = !isLoading && loadFailureOf(error) === LOAD_FAILURE.OFFLINE;

  function renderContent() {
    if (isLoading) return <SkeletonList count={4} label="Carregando conversas…" />;

    if (error) {
      return (
        <ChatLoadFailure
          errorTitle="Não foi possível carregar as conversas"
          failure={loadFailureOf(error)}
          onRetry={reload}
        />
      );
    }

    // Só quem ainda não está ativo recebe a lista vazia (contrato,
    // `listConversations`).
    if (items.length === 0) {
      return (
        <EmptyState
          description="Assim que o seu acesso estiver ativo, o canal geral e o canal da sua propriedade aparecem aqui."
          iconName="chat"
          title="Nenhuma conversa ainda"
        />
      );
    }

    const loadMoreFailure = loadFailureOf(loadMoreError);

    return (
      <>
        <View accessibilityLabel="Conversas" style={styles.list}>
          {items.map((conversation) => (
            <ConversationRow
              conversation={conversation}
              key={conversation.id}
              onPress={openConversation}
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
                : "Não foi possível carregar mais conversas"
            }
            tone={ALERT_TONES.DANGER}
          />
        ) : null}
        {hasMore ? (
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            label={loadMoreFailure ? "Tentar novamente" : "Carregar mais conversas"}
            loading={isLoadingMore}
            loadingLabel="Carregando…"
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
      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        <ScreenHeader subtitle="Canais, grupos e conversas 1 pra 1." title="Conversas" />
        <View style={styles.actions}>
          <Button
            accessibilityHint="Busca um colega para conversar"
            disabled={isOffline}
            iconLeft="plus"
            label="Nova conversa"
            onPress={startConversation}
            size={BUTTON_SIZES.MEDIUM}
            style={styles.newConversation}
          />
          <Button
            accessibilityHint={
              canCreateChannel
                ? "Cria um grupo ou um canal com colegas escolhidos"
                : "Cria um grupo com colegas escolhidos"
            }
            buttonStyle={BUTTON_STYLES.OUTLINE}
            disabled={isOffline}
            iconLeft="users"
            label={canCreateChannel ? "Criar grupo ou canal" : "Criar grupo"}
            onPress={createGroup}
            size={BUTTON_SIZES.MEDIUM}
            style={styles.newConversation}
          />
        </View>
        {renderContent()}
      </ScrollView>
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
  list: {
    borderTopWidth: 1,
    borderTopColor: colors.border.subtle,
  },
  actions: { flexDirection: "row", flexWrap: "wrap", gap: 12 },
  newConversation: { alignSelf: "flex-start", borderRadius: 10 },
  loadMore: { alignSelf: "center", borderRadius: 10 },
});
