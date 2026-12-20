import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import Avatar from "@/components/ui/Avatar";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import InlineNotice from "@/components/ui/InlineNotice";
import PageHeading from "@/components/ui/PageHeading";
import SearchField from "@/components/ui/SearchField";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import { Caption, SelectionMark } from "@/features/chat/components/ChatParts";
import useSearchAssignees from "@/features/tasks/search/useSearchAssignees";
import { TASK_SEARCH_MAX_LENGTH } from "@/services/tasks/tasks-service";
import { colors, fontVariants } from "@/theme";

// Textos do TAR 39.08. Os marcados com PENDENTE não estão no frame e ficam para
// a UX/UI confirmar (conferência da T029).
export const ASSIGNEE_FILTER_TEXTS = Object.freeze({
  title: "Filtrar por responsável",
  subtitle: "Só pessoas responsáveis por tarefas que você pode ver.",
  search: "Buscar pessoa",
  self: "Você",
  selfDetail: "Seus lembretes e tarefas recebidas",
  // PENDENTE (UX/UI): a carga, a falha, a lista vazia e a busca sem resultado.
  loading: "Carregando pessoas…",
  errorTitle: "Não foi possível carregar as pessoas",
  errorDescription: "Confira sua internet e tente novamente.",
  retry: "Tentar novamente",
  emptyTitle: "Nenhum responsável por enquanto",
  emptyDescription: "As pessoas aparecem aqui quando houver tarefas atribuídas a elas.",
  noResultTitle: "Nenhuma pessoa encontrada",
  noResultDescription: "Confira o nome digitado ou busque por parte dele.",
  clearSearch: "Limpar busca",
  loadMore: "Carregar mais pessoas",
  loadingMore: "Carregando…",
  moreError: "Não foi possível carregar mais pessoas.",
});

function PersonRow({ name, avatarName, detail, photoUrl, selected, isLast, onPress }) {
  return (
    <Pressable
      accessibilityLabel={[name, detail].filter(Boolean).join(", ")}
      accessibilityRole="radio"
      accessibilityState={{ checked: selected }}
      onPress={onPress}
      style={({ pressed }) => [styles.row, !isLast && styles.divider, pressed && styles.pressed]}
    >
      <Avatar colored name={avatarName} size={40} uri={photoUrl} />
      <View style={styles.texts}>
        <Text numberOfLines={1} style={styles.name}>
          {name}
        </Text>
        {detail ? (
          <Text numberOfLines={1} style={styles.detail}>
            {detail}
          </Text>
        ) : null}
      </View>
      <SelectionMark checked={selected} single />
    </Pressable>
  );
}

/**
 * Escolha da pessoa do filtro de responsável (SPEC-039, cenário 3.2; TAR 39.08),
 * em tela cheia, com "Voltar" para os filtros. Só aparecem as pessoas
 * responsáveis por tarefas que a busca alcança em `scope` (`listSearchAssignees`);
 * quem busca aparece como "Você", no topo.
 *
 * `onSelect` recebe `{ id, name }`, ou `null` quando a pessoa escolhida é tocada
 * de novo. `onFailure(error)` é chamado a cada falha da lista, para a tela tratar
 * quem deixou de ser gestor.
 */
export default function AssigneeFilterPicker({
  scope,
  selectedId,
  selfId,
  context,
  onSelect,
  onBack,
  onFailure,
}) {
  const [search, setSearch] = useState("");
  const people = useSearchAssignees(search, scope, context, onFailure);
  const texts = ASSIGNEE_FILTER_TEXTS;
  // Quem busca, quando é responsável de alguma tarefa, vem primeiro.
  const items = [
    ...people.items.filter((item) => item.id === selfId),
    ...people.items.filter((item) => item.id !== selfId),
  ];

  function choose(item) {
    const isSelf = item.id === selfId;
    onSelect(item.id === selectedId ? null : { id: item.id, name: isSelf ? texts.self : item.name });
  }

  function renderPeople() {
    if (people.isLoading) {
      return (
        <>
          <SkeletonList count={4} label={texts.loading} />
          <Caption>{texts.loading}</Caption>
        </>
      );
    }
    if (people.error) {
      return (
        <StateCard
          action={{ label: texts.retry, onPress: people.reload }}
          description={texts.errorDescription}
          icon="alert-triangle"
          title={texts.errorTitle}
          tone={STATE_CARD_TONES.ATTENTION}
          variant="frame"
        />
      );
    }
    if (items.length === 0) {
      return people.isSearching ? (
        <StateCard
          action={{ label: texts.clearSearch, onPress: () => setSearch("") }}
          description={texts.noResultDescription}
          icon="search"
          title={texts.noResultTitle}
          tone={STATE_CARD_TONES.TASK_NEUTRAL}
          variant="frame"
        />
      ) : (
        <StateCard
          description={texts.emptyDescription}
          icon="users"
          title={texts.emptyTitle}
          tone={STATE_CARD_TONES.TASK_NEUTRAL}
          variant="frame"
        />
      );
    }

    return (
      <>
        <View accessibilityLabel="Responsáveis" accessibilityRole="radiogroup" style={styles.card}>
          {items.map((item, index) => {
            const isSelf = item.id === selfId;

            return (
              <PersonRow
                avatarName={item.name}
                detail={isSelf ? texts.selfDetail : item.jobTitleName}
                isLast={index === items.length - 1}
                key={item.id}
                name={isSelf ? texts.self : item.name}
                onPress={() => choose(item)}
                photoUrl={item.photoUrl}
                selected={item.id === selectedId}
              />
            );
          })}
        </View>
        {people.loadMoreError ? <InlineNotice message={texts.moreError} /> : null}
        {people.hasMore ? (
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            label={people.loadMoreError ? texts.retry : texts.loadMore}
            loading={people.isLoadingMore}
            loadingLabel={texts.loadingMore}
            onPress={people.loadMore}
            size={BUTTON_SIZES.MEDIUM}
            style={styles.loadMore}
          />
        ) : null}
      </>
    );
  }

  return (
    <KeyboardAwareScrollView
      contentContainerStyle={styles.content}
      keyboardShouldPersistTaps="handled"
      showsVerticalScrollIndicator={false}
    >
      <PageHeading onBack={onBack} subtitle={texts.subtitle} title={texts.title} variant="frame" />
      <SearchField
        accessibilityLabel={texts.search}
        highlightOnFocus
        maxLength={TASK_SEARCH_MAX_LENGTH}
        onChangeText={setSearch}
        onClear={() => setSearch("")}
        placeholder={texts.search}
        style={styles.search}
        value={search}
        variant="frame"
      />
      {renderPeople()}
    </KeyboardAwareScrollView>
  );
}

// Medidas do TAR 39.08: cartão de raio 16 com 16 nas laterais, linhas de 12 em
// cima e embaixo, foto de 40, nome 16/23 e cargo 13/19.
const styles = StyleSheet.create({
  content: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 11,
    paddingBottom: 24,
    gap: 16,
  },
  search: { flexGrow: 0, flexShrink: 0, flexBasis: "auto", borderRadius: 12 },
  card: {
    paddingHorizontal: 16,
    paddingVertical: 4,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  row: { paddingVertical: 12, flexDirection: "row", alignItems: "center", gap: 12 },
  divider: { borderBottomWidth: 1, borderBottomColor: colors.palette.grey[200] },
  pressed: { opacity: 0.72 },
  texts: { flex: 1, minWidth: 0, gap: 2 },
  name: {
    ...fontVariants.inter.semiBold,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  detail: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  loadMore: { alignSelf: "center", borderRadius: 10 },
});
