import { router } from "expo-router";
import { useState } from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import PageHeading, { PAGE_HEADING_APPEARANCES } from "@/components/ui/PageHeading";
import CategoryNameSheet, { categoryLimitMessageOf } from "@/features/chat/components/CategoryNameSheet";
import CategoryRow, {
  categoriesCountLabelOf,
  deleteCategoryDescriptionOf,
} from "@/features/chat/components/CategoryRow";
import { ChatLoadFailure } from "@/features/chat/components/ChatLoadStates";
import { ActionBar, ListCard, OfflineBanner } from "@/features/chat/components/ChatParts";
import SavedMessageRow from "@/features/chat/components/SavedMessageRow";
import { LOAD_FAILURE, loadFailureOf } from "@/features/chat/conversation-presentation";
import { messageRouteOf } from "@/features/chat/history-presentation";
import { CATEGORY_REFUSAL } from "@/features/chat/message-categories-model";
import { favoritesCountLabelOf } from "@/features/chat/saved-messages-model";
import useMessageCategories from "@/features/chat/useMessageCategories";
import useSavedMessages from "@/features/chat/useSavedMessages";
import useServiceContext from "@/features/users/useServiceContext";
import useBackTo from "@/hooks/useBackTo";
import { colors, fontVariants } from "@/theme";

/** Abas de "Mensagens salvas". */
export const SAVED_TABS = Object.freeze({ FAVORITES: "favorites", CATEGORIES: "categories" });

// Avisos de falha das categorias (respostas da UX/UI na tarefa do Suricato
// ef322258, 034-14): a frase inteira é o aviso.
export const CATEGORY_FAILURES = Object.freeze({
  create: "Não deu para criar a categoria. Confira a internet e tente de novo.",
  rename: "Não deu para renomear a categoria. Confira a internet e tente de novo.",
  delete: "Não deu para excluir a categoria. Confira a internet e tente de novo.",
});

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
 * A aba Categorias (T063; CHAT 34.11, 34.12 e 34.14) lista as categorias da
 * pessoa, da mais antiga para a mais nova (`useMessageCategories`):
 *
 * - Vazia: "Nenhuma categoria ainda" (CHAT 34.12).
 * - Carregando: o esqueleto do CHAT 34.09, com a aba Categorias ativa e sem a
 *   barra fixa (CHAT 34.22).
 * - Preenchida: "4 de 20 categorias", "+ Nova categoria" e as linhas, com
 *   quantas mensagens, o lápis e a lixeira (CHAT 34.11). Tocar numa categoria
 *   abre a lista dela (CHAT 34.16 e 34.17).
 * - "Nova categoria" na barra fixa e no "+ Nova categoria" abre a folha do
 *   CHAT 34.13; o lápis, a mesma folha para renomear (T065, CHAT 34.19); a
 *   lixeira, a confirmação do CHAT 34.14 (cenário 3.4).
 * - Com o limite (`maxCategories`, 20): "+ Nova categoria" e o botão da barra
 *   ficam indisponíveis, com o aviso do limite acima do botão (T066, CHAT
 *   34.20).
 * - Sem conexão: a faixa do CHAT 34.18, a lista visível, criar, renomear e
 *   excluir indisponíveis.
 * - A falha da carga das categorias segue a das favoritas.
 *
 * Tocar numa favorita abre a conversa em volta da mensagem (cenário 2.3,
 * T051): `open=message&seq`, pelo `aroundSeq` da SPEC-026.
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
  const categories = useMessageCategories(context);
  const [tab, setTab] = useState(SAVED_TABS.FAVORITES);
  const [toggleFailed, setToggleFailed] = useState(false);
  const [naming, setNaming] = useState(false);
  const [renameTarget, setRenameTarget] = useState(null);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [categoryFailure, setCategoryFailure] = useState(null);

  function openConversation(item) {
    const conversationId = item.conversation?.id ?? item.message?.conversationId;
    if (!conversationId) return;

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

  function openCategory(category) {
    router.push(`/chat/saved/categories/${encodeURIComponent(category.id)}`);
  }

  function closeNaming() {
    setNaming(false);
    setRenameTarget(null);
  }

  function failCategory(outcome) {
    const renaming = Boolean(renameTarget);
    closeNaming();
    // A categoria que já sumiu (excluída em outro aparelho) sai da lista sem aviso.
    if (renaming && outcome?.refusal === CATEGORY_REFUSAL.CATEGORY_NOT_FOUND) return;
    setCategoryFailure(renaming ? CATEGORY_FAILURES.rename : CATEGORY_FAILURES.create);
  }

  function submitName(name) {
    return renameTarget ? categories.renameCategory(renameTarget.id, name) : categories.createCategory(name);
  }

  async function deleteCategory(category) {
    let outcome;
    try {
      outcome = await categories.deleteCategory(category.id);
    } catch {
      setCategoryFailure(CATEGORY_FAILURES.delete);
      return;
    }
    // A categoria que já sumiu (excluída em outro aparelho) sai da lista sem aviso.
    const done = outcome?.ok || outcome?.refusal === CATEGORY_REFUSAL.CATEGORY_NOT_FOUND;
    if (!done && outcome?.refusal !== CATEGORY_REFUSAL.BUSY) setCategoryFailure(CATEGORY_FAILURES.delete);
  }

  const isOffline = !saved.canMark;
  const onCategories = tab === SAVED_TABS.CATEGORIES;
  const hasList = onCategories ? categories.items.length > 0 : saved.items.length > 0;
  const canEditCategories = categories.canEdit;
  const maxCategories = categories.maxCategories ?? 20;
  const atCategoryLimit = categories.maxCategories != null && categories.items.length >= categories.maxCategories;
  const canCreateCategory = canEditCategories && !atCategoryLimit;

  function renderCategories() {
    if (categories.isLoading) {
      return (
        <View
          accessibilityLabel="Carregando categorias…"
          accessibilityRole="progressbar"
          accessibilityState={{ busy: true }}
          style={[styles.card, styles.list]}
        >
          <SkeletonRows count={3} />
        </View>
      );
    }

    if (categories.error && !hasList) {
      return (
        <ChatLoadFailure
          errorTitle="Não foi possível carregar as categorias"
          failure={loadFailureOf(categories.error)}
          onRetry={categories.reload}
        />
      );
    }

    if (categories.isEmpty) {
      return (
        <View style={styles.empty}>
          <View style={[styles.emptyIcon, styles.emptyIconCategories]}>
            <Icon color={colors.palette.primary[600]} name="tag" size={32} />
          </View>
          <Text accessibilityRole="header" style={styles.emptyTitle}>
            Nenhuma categoria ainda
          </Text>
          <Text style={styles.emptyText}>
            {`Crie até ${categories.maxCategories ?? 20} categorias pessoais para organizar mensagens importantes.`}
          </Text>
        </View>
      );
    }

    return (
      <>
        <View style={styles.total}>
          <Text style={styles.count}>{categoriesCountLabelOf(categories.items.length, maxCategories)}</Text>
          <Pressable
            accessibilityLabel="Nova categoria"
            accessibilityRole="button"
            accessibilityState={{ disabled: !canCreateCategory }}
            disabled={!canCreateCategory}
            hitSlop={12}
            onPress={() => setNaming(true)}
            style={({ pressed }) => [
              !canEditCategories && !atCategoryLimit && styles.disabled,
              pressed && styles.pressed,
            ]}
          >
            {/* No limite, o texto em cinza do CHAT 34.20. */}
            <Text style={[styles.newCategory, atCategoryLimit && styles.newCategoryAtLimit]}>+ Nova categoria</Text>
          </Pressable>
        </View>
        <ListCard accessibilityLabel="Categorias" style={styles.list}>
          {categories.items.map((category, index) => (
            <CategoryRow
              canEdit={canEditCategories}
              category={category}
              first={index === 0}
              key={category.id}
              onDelete={setDeleteTarget}
              onOpen={openCategory}
              onRename={setRenameTarget}
            />
          ))}
        </ListCard>
      </>
    );
  }

  function renderContent() {
    if (onCategories) return renderCategories();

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
    const loadMoreOffline = loadMoreFailure === LOAD_FAILURE.OFFLINE;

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
          // Padrão do CHAT 22 (Suricato ef322258, 034-10).
          <InlineAlert
            description={
              loadMoreOffline ? "Verifique sua internet e tente novamente." : "Tente novamente em alguns instantes."
            }
            title={loadMoreOffline ? "Sem conexão" : "Não foi possível carregar mais favoritas"}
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
          appearance={PAGE_HEADING_APPEARANCES.FRAME}
          backAccessibilityLabel="Voltar ao Chat"
          onBack={leave}
          subtitle="Só você vê suas favoritas e categorias."
          title="Mensagens salvas"
        />
        <View accessibilityRole="tablist" style={styles.tabs}>
          {[
            [SAVED_TABS.FAVORITES, "Favoritas"],
            [SAVED_TABS.CATEGORIES, "Categorias"],
          ].map(([value, label]) => {
            const selected = tab === value;

            return (
              <Pressable
                accessibilityLabel={label}
                accessibilityRole="tab"
                accessibilityState={{ selected }}
                key={value}
                onPress={() => setTab(value)}
                style={[styles.tab, selected && styles.tabActive]}
              >
                <Text style={[styles.tabText, selected && styles.tabTextActive]}>{label}</Text>
              </Pressable>
            );
          })}
        </View>
        {toggleFailed && !onCategories ? (
          <InlineAlert
            description="Tente de novo em alguns instantes."
            title="Não foi possível desfavoritar a mensagem"
            tone={ALERT_TONES.DANGER}
          />
        ) : null}
        {renderContent()}
      </ScrollView>
      {onCategories && !categories.isLoading ? (
        <ActionBar
          action={{
            label: "Nova categoria",
            disabled: !canCreateCategory,
            onPress: () => setNaming(true),
          }}
          note={atCategoryLimit ? categoryLimitMessageOf(categories.maxCategories) : null}
        />
      ) : null}
      <CategoryNameSheet
        category={renameTarget}
        maxCategories={categories.maxCategories}
        onClose={closeNaming}
        onCreated={closeNaming}
        onFailure={failCategory}
        onSubmit={submitName}
        visible={naming || Boolean(renameTarget)}
      />
      <AppModal
        description={deleteCategoryDescriptionOf(deleteTarget?.messagesCount)}
        iconColor={colors.palette.red[700]}
        iconBackgroundColor={colors.palette.red[50]}
        iconName="trash-regular"
        iconSize={32}
        onRequestClose={() => setDeleteTarget(null)}
        primaryAction={{
          label: "Sim, excluir",
          buttonStyle: BUTTON_STYLES.DANGER,
          onPress: () => deleteCategory(deleteTarget),
        }}
        secondaryAction={{ label: "Cancelar", onPress: () => {} }}
        title={deleteTarget ? `Excluir a categoria “${deleteTarget.name}”?` : ""}
        variant="frame"
        visible={Boolean(deleteTarget)}
      />
      <AppModal
        onRequestClose={() => setCategoryFailure(null)}
        primaryAction={{ label: "Entendi", onPress: () => {} }}
        title={categoryFailure ?? ""}
        variant="frame"
        visible={Boolean(categoryFailure)}
      />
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
  total: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 12 },
  newCategory: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.semiBold,
    color: colors.palette.primary[600],
  },
  newCategoryAtLimit: { color: colors.palette.grey[400] },
  disabled: { opacity: 0.45 },
  pressed: { opacity: 0.72 },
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
  emptyIconCategories: { backgroundColor: colors.palette.primary[50] },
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
