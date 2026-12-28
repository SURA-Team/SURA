import { Pressable, SectionList, StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import InlineNotice from "@/components/ui/InlineNotice";
import { ListLoadingCaption } from "@/features/chat/components/ChatParts";
import { TaskSkeletonCard } from "@/features/tasks/components/TaskListSkeleton";
import { groupsOf, hasMorePages } from "@/features/tasks/my-tasks-model";
import { colors, fontVariants } from "@/theme";

// Textos dos frames TAR 36.01 a 36.10, 38.11 e 38.12. Os marcados com PENDENTE não
// estão nos frames e ficam para a UX/UI confirmar.
const TEXTS = Object.freeze({
  retry: "Tentar novamente",
  completed: (count) => `Concluídas · ${count}`,
  completedHint: "Últimos 30 dias · toque para ver",
  completedHeading: "CONCLUÍDAS · ÚLTIMOS 30 DIAS",
  collapse: "Recolher",
  // PENDENTE (UX/UI): a falha ao buscar a página seguinte ou ao abrir as concluídas,
  // com tarefas já na tela, não está nos frames.
  moreError: "Não foi possível carregar mais tarefas.",
  completedError: "Não foi possível carregar as concluídas.",
});

const COMPLETED_KEY = "completed";

function GroupHeading({ title, isOverdue = false, onCollapse }) {
  const titleText = (
    <Text
      accessibilityRole={onCollapse ? undefined : "header"}
      style={[styles.groupTitle, isOverdue && styles.groupTitleOverdue]}
    >
      {title}
    </Text>
  );
  if (!onCollapse) return <View style={styles.groupHeading}>{titleText}</View>;

  // Com "Recolher", a linha inteira, de 44, é a área de toque (TAR 36.04).
  return (
    <Pressable
      accessibilityLabel="Recolher concluídas"
      accessibilityRole="button"
      accessibilityState={{ expanded: true }}
      onPress={onCollapse}
      style={({ pressed }) => [
        styles.groupHeading,
        styles.groupHeadingPressable,
        pressed && styles.pressed,
      ]}
      testID="completed-collapse"
    >
      {titleText}
      <Text style={styles.collapseLabel}>{TEXTS.collapse}</Text>
    </Pressable>
  );
}

/** Concluídas recolhido (TAR 36.01 e 38.12): a seção só é pedida ao abrir (D16). */
function CompletedCard({ count, onPress }) {
  return (
    <Pressable
      accessibilityLabel={`${TEXTS.completed(count)}, últimos 30 dias`}
      accessibilityRole="button"
      accessibilityState={{ expanded: false }}
      onPress={onPress}
      style={({ pressed }) => [styles.completedCard, pressed && styles.pressed]}
    >
      <Icon color={colors.tasks.done} name="check-circle" size={20} />
      <View style={styles.completedTexts}>
        <Text style={styles.completedTitle}>{TEXTS.completed(count)}</Text>
        <Text style={styles.completedHint}>{TEXTS.completedHint}</Text>
      </View>
      <Icon color={colors.palette.grey[500]} name="chevron-right" size={20} />
    </Pressable>
  );
}

/** Falha com os dados anteriores ainda na tela. */
export function TaskFailureNotice({ message, onRetry }) {
  return (
    <View style={styles.failure}>
      <InlineNotice message={message} />
      <Button
        buttonStyle={BUTTON_STYLES.CLEAR}
        label={TEXTS.retry}
        onPress={onRetry}
        size={BUTTON_SIZES.SMALL}
        style={styles.failureRetry}
      />
    </View>
  );
}

/** "Carregando suas tarefas…" em 13/19, cinza 500 (TAR 36.05 e 38.02). */
export function TaskLoadingCaption({ label }) {
  return <ListLoadingCaption label={label} style={styles.loadingCaption} />;
}

/**
 * Lista de tarefas por prazo, com as concluídas dos últimos 30 dias recolhidas no fim,
 * e a página seguinte ao rolar: a de Minhas tarefas (TAR 36.01 a 36.10) e a da pessoa
 * da equipe (TAR 38.11, 38.12 e 38.16). As tarefas são as de `useMyTasks`.
 *
 * @param {object} list retorno de `useMyTasks`.
 * @param {boolean} hasList se há uma carga a mostrar; sem ela, aparece `state`.
 * @param {boolean} isOffline sem conexão, a página seguinte não é pedida.
 * @param {string} loadingLabel legenda da página seguinte em carga.
 * @param {React.ReactNode} header o que vem antes da lista.
 * @param {React.ReactNode} [state] o que ocupa o lugar dos grupos quando não há tarefa.
 * @param {(item: object, options: { isCompleted: boolean }) => React.ReactNode} renderTask
 * @param {object} [contentStyle] ajuste do recuo do conteúdo.
 */
export default function TaskGroupList({
  list,
  hasList,
  isOffline,
  loadingLabel,
  header,
  state,
  renderTask,
  contentStyle,
}) {
  const { open, completed, counts, isExpanded, setExpanded, reload, loadMore } = list;

  function buildSections() {
    if (!hasList) return [];

    const sections = groupsOf(open.items, counts);
    // Concluídas fecha a lista: só aparece depois da última página das abertas.
    if (counts.completed > 0 && !hasMorePages(open)) {
      // A recém-concluída fica no lugar até o aviso sair: não aparece duas vezes.
      const openIds = new Set(open.items.map((item) => item.id));
      const done = (completed.items ?? []).filter((item) => !openIds.has(item.id));
      sections.push({ key: COMPLETED_KEY, data: isExpanded ? done : [] });
    }

    return sections;
  }

  function renderSectionHeader({ section }) {
    if (section.key !== COMPLETED_KEY) {
      return <GroupHeading isOverdue={section.isOverdue} title={section.title} />;
    }
    if (!isExpanded) {
      return <CompletedCard count={counts.completed} onPress={() => setExpanded(true)} />;
    }

    return <GroupHeading onCollapse={() => setExpanded(false)} title={TEXTS.completedHeading} />;
  }

  function renderItem({ item, index, section }) {
    return (
      <View
        style={[
          styles.cardRow,
          index === 0 && styles.cardTop,
          index === section.data.length - 1 && styles.cardBottom,
        ]}
      >
        {index === 0 ? null : <View style={styles.divider} />}
        {renderTask(item, { isCompleted: section.key === COMPLETED_KEY })}
      </View>
    );
  }

  function renderFooter() {
    if (!hasList) return null;
    if (open.isLoadingMore || completed.isLoadingMore) {
      return <TaskLoadingCaption label={loadingLabel} />;
    }
    if (open.moreError || (isExpanded && completed.moreError)) {
      return (
        <TaskFailureNotice message={TEXTS.moreError} onRetry={() => loadMore({ retry: true })} />
      );
    }
    if (isExpanded && completed.error) {
      return <TaskFailureNotice message={TEXTS.completedError} onRetry={reload} />;
    }
    if (isExpanded && completed.items === null) return <TaskSkeletonCard rows={2} />;

    return null;
  }

  return (
    <SectionList
      contentContainerStyle={[styles.content, contentStyle]}
      keyExtractor={(item) => item.id}
      ListEmptyComponent={state ? <View style={styles.state}>{state}</View> : null}
      ListFooterComponent={<View style={styles.footer}>{renderFooter()}</View>}
      ListHeaderComponent={header}
      onEndReached={isOffline ? undefined : () => loadMore()}
      onEndReachedThreshold={0.5}
      renderItem={renderItem}
      renderSectionHeader={renderSectionHeader}
      sections={buildSections()}
      showsVerticalScrollIndicator={false}
      stickySectionHeadersEnabled={false}
    />
  );
}

const GAP = 16;
const CARD_BORDER = colors.palette.grey[200];

const styles = StyleSheet.create({
  content: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingVertical: 24,
  },
  state: { marginTop: GAP, gap: GAP },
  footer: { marginTop: GAP },
  groupHeading: {
    marginVertical: GAP,
    paddingTop: 4,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
  },
  groupTitle: {
    ...fontVariants.inter.semiBold,
    flexShrink: 1,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  groupTitleOverdue: { color: colors.tasks.overdue },
  // A linha de 44 ocupa o mesmo espaço do cabeçalho sem toque: 16 + 4 + 19 + 16
  // (TAR 36.04).
  groupHeadingPressable: { minHeight: 44, marginVertical: 5.5 },
  collapseLabel: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 18,
    color: colors.brand.primary,
  },
  // O cartão do grupo é feito das linhas: a lista só monta as que aparecem.
  cardRow: {
    paddingHorizontal: 16,
    borderLeftWidth: 1,
    borderRightWidth: 1,
    borderColor: CARD_BORDER,
    backgroundColor: colors.surface.default,
  },
  cardTop: {
    paddingTop: 4,
    borderTopWidth: 1,
    borderTopLeftRadius: 16,
    borderTopRightRadius: 16,
  },
  cardBottom: {
    paddingBottom: 4,
    borderBottomWidth: 1,
    borderBottomLeftRadius: 16,
    borderBottomRightRadius: 16,
  },
  divider: { height: 1, backgroundColor: CARD_BORDER },
  completedCard: {
    marginTop: GAP,
    paddingHorizontal: 16,
    paddingVertical: 14,
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    borderWidth: 1,
    borderColor: CARD_BORDER,
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  completedTexts: { flex: 1, minWidth: 0 },
  completedTitle: {
    ...fontVariants.inter.semiBold,
    fontSize: 16,
    lineHeight: 22,
    color: colors.palette.grey[900],
  },
  completedHint: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 18,
    color: colors.palette.grey[500],
  },
  failure: { gap: 8 },
  failureRetry: { alignSelf: "flex-start" },
  loadingCaption: { fontSize: 13, lineHeight: 19, color: colors.palette.grey[500] },
  pressed: { opacity: 0.72 },
});
