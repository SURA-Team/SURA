import { router } from "expo-router";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import ScreenHeader from "@/components/ui/ScreenHeader";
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
import {
  CONVERSATION_KIND,
  conversationKindOf,
  formatCount,
  LOAD_FAILURE,
  loadFailureOf,
} from "@/features/chat/conversation-presentation";
import useConversationPages from "@/features/chat/useConversationPages";
import useServiceContext from "@/features/users/useServiceContext";
import useBackTo from "@/hooks/useBackTo";
import { colors, fontVariants, typography } from "@/theme";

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
 * guardado no aparelho.
 */
export default function ConversationListScreen() {
  const context = useServiceContext();
  const { items, error, isLoading, reload, hasMore, isLoadingMore, loadMoreError, loadMore } =
    useConversationPages(context);

  useBackTo("/home");

  function openConversation(conversation) {
    router.push(`/chat/${encodeURIComponent(conversation.id)}`);
  }

  function startConversation() {
    router.push("/chat/new");
  }

  const failure = isLoading ? null : loadFailureOf(error);
  const isOffline = failure === LOAD_FAILURE.OFFLINE;
  // Com a lista já na tela, a falha de uma nova carga não a tira de lá.
  const keepsList = Boolean(error) && items.length > 0;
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

    // Só quem ainda não está ativo recebe a lista vazia (contrato,
    // `listConversations`).
    if (items.length === 0) {
      return (
        <StateCard
          description="Assim que o seu acesso estiver ativo, o canal geral e o canal da sua propriedade aparecem aqui."
          icon="chat"
          title="Nenhuma conversa ainda"
        />
      );
    }

    const loadMoreFailure = isFetching ? null : loadFailureOf(loadMoreError);

    return (
      <>
        <SectionLabel
          right={<Text style={styles.order}>Mais recentes primeiro</Text>}
          style={styles.listHeading}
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
            />
          ))}
          {isFetching ? <SkeletonRows count={3} /> : null}
        </ListCard>
        {isFetching ? <ListLoadingCaption label="Carregando conversas…" /> : null}
        {hasOnlyAutomaticChannels(items) && !hasMore && !isFetching ? (
          <StateCard
            description="Você já participa do canal geral e do canal da sua propriedade. Procure um colega pelo nome para conversar."
            icon="edit"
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
      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        {isOffline && keepsList ? (
          <OfflineBanner message="Sem conexão. Mostrando as conversas já carregadas." />
        ) : null}
        <ScreenHeader subtitle="Converse com a equipe da rede." title="Chat" />
        {renderContent()}
      </ScrollView>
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
    paddingBottom: 24,
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 24,
    gap: 16,
  },
  listHeading: { marginBottom: -4 },
  order: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.muted,
  },
  loadMore: { alignSelf: "center", borderRadius: 10 },
});
