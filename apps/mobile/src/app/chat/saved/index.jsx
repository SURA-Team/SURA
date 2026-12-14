import { router } from "expo-router";
import { useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import PageHeading from "@/components/ui/PageHeading";
import { ChatLoadFailure } from "@/features/chat/components/ChatLoadStates";
import { ListCard, OfflineBanner } from "@/features/chat/components/ChatParts";
import SavedMessageRow from "@/features/chat/components/SavedMessageRow";
import { loadFailureOf } from "@/features/chat/conversation-presentation";
import { favoritesCountLabelOf } from "@/features/chat/saved-messages-model";
import useSavedMessages from "@/features/chat/useSavedMessages";
import useServiceContext from "@/features/users/useServiceContext";
import useBackTo from "@/hooks/useBackTo";
import { colors, fontVariants } from "@/theme";

/** Faixa do CHAT 34.18. */
export const SAVED_OFFLINE_NOTICE =
  "Sem internet. Você vê o que já foi carregado. Marcar e desmarcar voltam quando a internet voltar.";

/**
 * "Mensagens salvas" (SPEC-034, T049; CHAT 34.08 a 34.10 e 34.18), com a aba
 * Favoritas: as favoritas da pessoa, de todas as conversas, da mais recente
 * para a mais antiga (`useSavedMessages`).
 *
 * - Carregando: linhas em esqueleto (CHAT 34.09).
 * - Vazia: "Nenhuma mensagem favorita" (CHAT 34.10).
 * - Preenchida: "3 favoritas · de todas as conversas" e as linhas, com as
 *   categorias da pessoa (CHAT 34.08). A estrela desfavorita (cenário 2.4).
 * - Sem conexão: a faixa do CHAT 34.18 no topo, a lista já carregada visível e
 *   a estrela indisponível.
 *
 * A aba Categorias é da história 3 (T063) e ainda não abre. Tocar numa
 * favorita abre a conversa; ir até a mensagem espera o `aroundSeq` da SPEC-026
 * (T051).
 */
/** Linhas em esqueleto do CHAT 34.09. `divided` põe o divisor também acima da primeira. */
function SkeletonRows({ count, divided = false }) {
  return Array.from({ length: count }, (_, index) => (
    <View
      importantForAccessibility="no-hide-descendants"
      key={`skeleton-${index}`}
      style={[styles.skeletonRow, (divided || index > 0) && styles.divided]}
      testID="skeleton-row"
    >
      <View style={styles.skeletonAvatar} />
      <View style={styles.skeletonTexts}>
        <View style={[styles.skeletonLine, styles.skeletonLineStrong]} />
        <View style={[styles.skeletonLine, styles.skeletonLineSoft]} />
      </View>
    </View>
  ));
}

export default function SavedMessagesScreen() {
  const context = useServiceContext();
  const leave = useBackTo("/chat");
  const saved = useSavedMessages(context);
  const [toggleFailed, setToggleFailed] = useState(false);

  function openConversation(item) {
    const conversationId = item.conversation?.id ?? item.message?.conversationId;
    if (conversationId) router.push(`/chat/${encodeURIComponent(conversationId)}`);
  }

  async function unfavorite(item) {
    setToggleFailed(false);
    try {
      await saved.setFavorite(item.message.id, false);
    } catch {
      setToggleFailed(true);
    }
  }

  const isOffline = !saved.canMark;
  const hasList = saved.items.length > 0;

  function renderContent() {
    if (saved.isLoading) {
      return (
        <View
          accessibilityLabel="Carregando favoritas…"
          accessibilityRole="progressbar"
          accessibilityState={{ busy: true }}
          style={[styles.card, styles.list]}
        >
          <SkeletonRows count={3} />
        </View>
      );
    }

    if (saved.error && !hasList) {
      return (
        <ChatLoadFailure
          errorTitle="Não foi possível carregar as favoritas"
          failure={loadFailureOf(saved.error)}
          onRetry={saved.reload}
        />
      );
    }

    if (saved.isEmpty) {
      return (
        <View style={styles.empty}>
          <View style={styles.emptyIcon}>
            <Icon color={colors.palette.yellow[700]} name="star-regular" size={32} />
          </View>
          <Text accessibilityRole="header" style={styles.emptyTitle}>
            Nenhuma mensagem favorita
          </Text>
          <Text style={styles.emptyText}>
            Toque e segure uma mensagem e escolha “Favoritar” para guardá-la aqui.
          </Text>
        </View>
      );
    }

    const loadMoreFailure = saved.isLoadingMore ? null : loadFailureOf(saved.loadMoreError);

    return (
      <>
        {/* O CHAT 34.18 não traz o total. */}
        {isOffline ? null : <Text style={styles.count}>{favoritesCountLabelOf(saved.totalCount)}</Text>}
        <ListCard accessibilityLabel="Favoritas" style={styles.list}>
          {saved.items.map((item, index) => (
            <SavedMessageRow
              canMark={saved.canMark}
              first={index === 0}
              item={item}
              key={item.message.id}
              onOpen={openConversation}
              onToggleFavorite={unfavorite}
            />
          ))}
          {saved.isLoadingMore ? <SkeletonRows count={2} divided /> : null}
        </ListCard>
        {loadMoreFailure ? (
          <InlineAlert
            description="Tente novamente em alguns instantes."
            title="Não foi possível carregar mais favoritas"
            tone={ALERT_TONES.DANGER}
          />
        ) : null}
        {saved.hasMore && !saved.isLoadingMore ? (
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            label={loadMoreFailure ? "Tentar novamente" : "Carregar mais favoritas"}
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
          backAccessibilityLabel="Voltar ao Chat"
          onBack={leave}
          subtitle="Só você vê suas favoritas e categorias."
          title="Mensagens salvas"
        />
        <View accessibilityRole="tablist" style={styles.tabs}>
          <View accessibilityRole="tab" accessibilityState={{ selected: true }} style={[styles.tab, styles.tabActive]}>
            <Text style={[styles.tabText, styles.tabTextActive]}>Favoritas</Text>
          </View>
          {/* A aba Categorias abre com a história 3 (T063). */}
          <View accessibilityRole="tab" accessibilityState={{ selected: false, disabled: true }} style={styles.tab}>
            <Text style={styles.tabText}>Categorias</Text>
          </View>
        </View>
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

// Valores do CHAT 34.08 a 34.10 e 34.18.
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
  tabs: {
    flexDirection: "row",
    gap: 4,
    padding: 4,
    borderRadius: 12,
    backgroundColor: colors.palette.primary[50],
  },
  tab: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    paddingHorizontal: 8,
    paddingVertical: 12,
    borderRadius: 10,
  },
  tabActive: { backgroundColor: colors.surface.default },
  tabText: {
    fontSize: 14,
    lineHeight: 20,
    ...fontVariants.inter.medium,
    color: colors.palette.grey[600],
  },
  tabTextActive: { ...fontVariants.inter.semiBold, color: colors.palette.primary[600] },
  count: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.medium,
    color: colors.palette.grey[600],
  },
  card: {
    paddingHorizontal: 16,
    borderWidth: 1,
    borderRadius: 16,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  list: { paddingVertical: 4 },
  divided: { borderTopWidth: 1, borderTopColor: colors.palette.grey[200] },
  skeletonRow: { flexDirection: "row", alignItems: "center", gap: 12, paddingVertical: 12 },
  skeletonAvatar: { width: 36, height: 36, borderRadius: 18, backgroundColor: colors.palette.grey[200] },
  skeletonTexts: { flex: 1, gap: 8 },
  skeletonLine: { borderRadius: 6, backgroundColor: colors.palette.grey[200] },
  skeletonLineStrong: { width: 200, maxWidth: "80%", height: 12 },
  skeletonLineSoft: { width: 250, maxWidth: "100%", height: 10 },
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
    backgroundColor: colors.palette.yellow[50],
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
