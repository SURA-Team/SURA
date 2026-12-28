import { router, useLocalSearchParams } from "expo-router";
import { useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import PageHeading, { PAGE_HEADING_APPEARANCES } from "@/components/ui/PageHeading";
import { ChatLoadFailure } from "@/features/chat/components/ChatLoadStates";
import { ListCard, OfflineBanner, SkeletonRows } from "@/features/chat/components/ChatParts";
import SavedMessageRow from "@/features/chat/components/SavedMessageRow";
import { messageRouteOf } from "@/features/chat/history-presentation";
import { LOAD_FAILURE, loadFailureOf } from "@/features/chat/conversation-presentation";
import useMessageCategories from "@/features/chat/useMessageCategories";
import useSavedMessages from "@/features/chat/useSavedMessages";
import useServiceContext from "@/features/users/useServiceContext";
import useBackTo from "@/hooks/useBackTo";
import { colors, fontVariants } from "@/theme";
import { SAVED_OFFLINE_NOTICE } from "../index";

/** "6 mensagens · categoria pessoal" ou, sem mensagens, "Categoria pessoal" (CHAT 34.16 e 34.17). */
export function categorySubtitleOf(totalCount) {
  const total = totalCount ?? 0;
  if (total === 0) return "Categoria pessoal";

  return `${total} ${total === 1 ? "mensagem" : "mensagens"} · categoria pessoal`;
}

/**
 * Lista da categoria (SPEC-034, T063; CHAT 34.16 e 34.17): as mensagens que a
 * pessoa marcou com a categoria, de todas as conversas, da mais recente para a
 * mais antiga (`useSavedMessages` com `categoryId`).
 *
 * - O título é o nome da categoria, da lista de categorias da pessoa
 *   (`useMessageCategories`): o nome não vai na rota, e a lista não tem rota
 *   própria de uma categoria.
 * - Preenchida: "6 mensagens · categoria pessoal" e as linhas, sem as
 *   categorias de cada uma (CHAT 34.16). A estrela da favorita desfavorita.
 * - Vazia: "Nenhuma mensagem nesta categoria" (CHAT 34.17).
 * - Sem conexão: a faixa do CHAT 34.18 e a lista já carregada.
 * - O carregamento e a falha não têm frame e seguem os das favoritas (pedido à
 *   UX/UI). A categoria excluída em outro aparelho responde 404 e cai na falha.
 *
 * Tocar numa mensagem abre a conversa; ir até a mensagem espera o `aroundSeq`
 * da SPEC-026 (T051).
 */
export default function CategoryMessagesScreen() {
  const { categoryId } = useLocalSearchParams();
  const context = useServiceContext();
  const leave = useBackTo("/chat/saved");
  const saved = useSavedMessages(context, { categoryId });
  const categories = useMessageCategories(context);
  const [toggleFailed, setToggleFailed] = useState(false);

  const category = categories.items.find((item) => item.id === categoryId);
  const isOffline = !saved.canMark;
  const hasList = saved.items.length > 0;
  const ready = !saved.isLoading && !(saved.error && !hasList);

  function openConversation(item) {
    const conversationId = item.conversation?.id ?? item.message?.conversationId;
    if (!conversationId) return;

    // Abre em volta da mensagem, como a favorita (`aroundSeq` da SPEC-026).
    const seq = item.message?.seq;
    router.push(
      Number.isInteger(seq) ? messageRouteOf(conversationId, seq) : `/chat/${encodeURIComponent(conversationId)}`,
    );
  }

  async function unfavorite(item) {
    setToggleFailed(false);
    try {
      await saved.setFavorite(item.message.id, false);
    } catch {
      setToggleFailed(true);
    }
  }

  function renderContent() {
    if (saved.isLoading) {
      return (
        <View
          accessibilityLabel="Carregando mensagens…"
          accessibilityRole="progressbar"
          accessibilityState={{ busy: true }}
          style={[styles.card, styles.list]}
        >
          <SkeletonRows avatarSize={40} count={3} />
        </View>
      );
    }

    if (saved.error && !hasList) {
      return (
        <ChatLoadFailure
          errorTitle="Não foi possível carregar as mensagens"
          failure={loadFailureOf(saved.error)}
          onRetry={saved.reload}
        />
      );
    }

    if (saved.isEmpty) {
      return (
        <View style={styles.empty}>
          <View style={styles.emptyIcon}>
            <Icon color={colors.palette.primary[600]} name="tag" size={32} />
          </View>
          <Text accessibilityRole="header" style={styles.emptyTitle}>
            Nenhuma mensagem nesta categoria
          </Text>
          <Text style={styles.emptyText}>
            Toque e segure uma mensagem e escolha “Categorizar” para adicioná-la aqui.
          </Text>
        </View>
      );
    }

    const loadMoreFailure = saved.isLoadingMore ? null : loadFailureOf(saved.loadMoreError);
    const loadMoreOffline = loadMoreFailure === LOAD_FAILURE.OFFLINE;

    return (
      <>
        <ListCard accessibilityLabel={category?.name ?? "Mensagens da categoria"} style={styles.list}>
          {saved.items.map((item, index) => (
            <SavedMessageRow
              canMark={saved.canMark}
              first={index === 0}
              item={item}
              key={item.message.id}
              onOpen={openConversation}
              onToggleFavorite={unfavorite}
              showCategories={false}
            />
          ))}
          {saved.isLoadingMore ? <SkeletonRows avatarSize={40} count={2} /> : null}
        </ListCard>
        {loadMoreFailure ? (
          // Padrão do CHAT 22 (Suricato ef322258, 034-10).
          <InlineAlert
            description={
              loadMoreOffline ? "Verifique sua internet e tente novamente." : "Tente novamente em alguns instantes."
            }
            title={loadMoreOffline ? "Sem conexão" : "Não foi possível carregar mais mensagens"}
            tone={ALERT_TONES.DANGER}
          />
        ) : null}
        {saved.hasMore && !saved.isLoadingMore ? (
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            label={loadMoreFailure ? "Tentar novamente" : "Carregar mais mensagens"}
            onPress={saved.loadMore}
            size={BUTTON_SIZES.MEDIUM}
          />
        ) : null}
      </>
    );
  }

  return (
    <View style={styles.screen}>
      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        {isOffline && hasList ? <OfflineBanner message={SAVED_OFFLINE_NOTICE} /> : null}
        <PageHeading
          appearance={PAGE_HEADING_APPEARANCES.FRAME}
          backAccessibilityLabel="Voltar às mensagens salvas"
          onBack={leave}
          subtitle={ready ? categorySubtitleOf(saved.totalCount) : undefined}
          title={category?.name ?? ""}
        />
        {toggleFailed ? (
          <InlineAlert
            description="Tente de novo em alguns instantes."
            title="Não foi possível desfavoritar a mensagem"
            tone={ALERT_TONES.DANGER}
          />
        ) : null}
        {renderContent()}
      </ScrollView>
    </View>
  );
}

// Valores do CHAT 34.16 e 34.17.
const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  content: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    gap: 16,
    paddingHorizontal: 16,
    paddingTop: 11,
    paddingBottom: 24,
  },
  card: {
    paddingHorizontal: 16,
    borderWidth: 1,
    borderRadius: 16,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  list: { paddingVertical: 4 },
  empty: {
    alignItems: "center",
    gap: 12,
    paddingHorizontal: 24,
    paddingVertical: 32,
    borderWidth: 1,
    borderRadius: 16,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  emptyIcon: {
    width: 64,
    height: 64,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 32,
    backgroundColor: colors.palette.primary[50],
  },
  emptyTitle: {
    fontSize: 18,
    lineHeight: 26,
    ...fontVariants.inter.bold,
    color: colors.palette.grey[900],
    textAlign: "center",
  },
  emptyText: {
    fontSize: 14,
    lineHeight: 20,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
    textAlign: "center",
  },
});
