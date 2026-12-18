import { router } from "expo-router";
import { useCallback, useState } from "react";
import { Pressable, SectionList, StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import InlineNotice from "@/components/ui/InlineNotice";
import SegmentedControl, { SEGMENTED_CONTROL_APPEARANCES } from "@/components/ui/SegmentedControl";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import { ActionBar, ListLoadingCaption, OfflineBanner } from "@/features/chat/components/ChatParts";
import TaskListItem from "@/features/tasks/components/TaskListItem";
import TaskListSkeleton, { TaskSkeletonCard } from "@/features/tasks/components/TaskListSkeleton";
import { groupsOf, hasMorePages, isBoxEmpty } from "@/features/tasks/my-tasks-model";
import { taskButtonStyles } from "@/features/tasks/task-button-styles";
import { taskOfflineBannerStyles } from "@/features/tasks/task-offline-banner-styles";
import { TASK_FAILURE, taskFailureOf } from "@/features/tasks/task-form-model";
import useConnection from "@/features/tasks/useConnection";
import useMyTasks from "@/features/tasks/useMyTasks";
import useTaskCompletion from "@/features/tasks/useTaskCompletion";
import useServiceContext from "@/features/users/useServiceContext";
import useBackTo from "@/hooks/useBackTo";
import { usePermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { TASK_BOXES, TASK_STATUS } from "@/services/tasks/tasks-service";
import { colors, fontVariants } from "@/theme";

// Textos dos frames TAR 36.01 a 36.10. Os marcados com PENDENTE não estão nos
// frames e ficam para a UX/UI confirmar (conferência da T033).
const TEXTS = Object.freeze({
  title: "Minhas tarefas",
  subtitle: "O que é seu e o que você pediu aos colegas.",
  search: "Buscar tarefas",
  create: "Nova tarefa",
  loading: "Carregando suas tarefas…",
  offline:
    "Sem internet. Você vê o que já carregou. Concluir, editar e criar voltam quando a internet voltar.",
  errorTitle: "Não foi possível carregar suas tarefas",
  errorDescription: "Confira sua internet e tente novamente.",
  retry: "Tentar novamente",
  completed: (count) => `Concluídas · ${count}`,
  completedHint: "Últimos 30 dias · toque para ver",
  completedHeading: "CONCLUÍDAS · ÚLTIMOS 30 DIAS",
  collapse: "Recolher",
  // PENDENTE (UX/UI): a falha ao atualizar, ao buscar a página seguinte ou ao
  // abrir as concluídas, com tarefas já na tela, não está nos frames.
  reloadError: "Não foi possível atualizar suas tarefas.",
  moreError: "Não foi possível carregar mais tarefas.",
  completedError: "Não foi possível carregar as concluídas.",
  // PENDENTE (UX/UI): o acesso negado à lista não está nos frames.
  forbiddenTitle: "Você não pode ver tarefas",
  forbiddenDescription:
    "Você não tem permissão para ver tarefas. Fale com o administrador da propriedade.",
});

// A ordem das abas e a que abre são as do TAR 36.01 (DEC-052 q1; a aba inicial
// espera a confirmação da UX/UI, plan.md, "Pendências").
const TABS = Object.freeze([
  { value: TASK_BOXES.REMINDERS, label: "Lembretes" },
  { value: TASK_BOXES.RECEIVED, label: "Recebidas" },
  { value: TASK_BOXES.SENT, label: "Enviadas" },
]);
const INITIAL_TAB = TASK_BOXES.RECEIVED;

const EMPTY_STATES = Object.freeze({
  [TASK_BOXES.REMINDERS]: {
    icon: "task-square",
    title: "Nenhum lembrete por aqui",
    description: "Anote o que precisa fazer para não esquecer.",
    actionLabel: "Criar lembrete",
  },
  [TASK_BOXES.RECEIVED]: {
    icon: "tray",
    title: "Nada recebido por enquanto",
    description: "Quando um colega te atribuir uma tarefa, ela aparece aqui.",
    actionLabel: "Criar tarefa",
  },
  // PENDENTE (UX/UI): o vazio de Enviadas não está nos frames; segue o cartão
  // das outras duas abas.
  [TASK_BOXES.SENT]: {
    icon: "task-square",
    title: "Nada enviado por enquanto",
    description: "Quando você pedir algo a um colega, a tarefa aparece aqui.",
    actionLabel: "Criar tarefa",
  },
});

const COMPLETED_KEY = "completed";
/** Distância entre o aviso flutuante e a barra de ação, ou a base da tela (TAR 36.10). */
const NOTICE_GAP = 16;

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

/** Concluídas recolhido (TAR 36.01): a seção só é pedida ao abrir (D16). */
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

function FailureNotice({ message, onRetry }) {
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

/**
 * Cartão dos estados sem lista, com as medidas dos TAR 36.06 a 36.08: o
 * `variant="frame"` dá 32 em cima e embaixo, ícone de 32, título 18/26, frase
 * 14/20 e botão de borda 1,5, raio 12 e texto 16/20; aqui, o botão de 48 com
 * recuo de 28 (20 + 8 do texto).
 */
function TaskStateCard({ action, ...props }) {
  return (
    <StateCard action={action && { ...action, style: styles.stateAction }} variant="frame" {...props} />
  );
}

/**
 * Minhas tarefas (SPEC-036, história 1; frames TAR 36.01 a 36.09): Lembretes,
 * Recebidas e Enviadas em abas (DEC-052 q1), com as tarefas abertas agrupadas
 * pelo prazo que o servidor manda e as concluídas dos últimos 30 dias num grupo
 * recolhido. Cada aba é pedida ao ser aberta (D16), e a página seguinte, ao
 * rolar. O toque no item abre `/tasks/{id}`.
 *
 * "Nova tarefa" e as opções de criar do estado vazio só aparecem com
 * `tasks.tasks.create`; na volta da criação, a aba é recarregada (DEC-034 q2).
 * Sem `tasks.tasks.read`, ou com o 403 do servidor, a tela mostra o aviso de
 * acesso negado. Sem conexão, o que já carregou continua na tela, e criar fica
 * indisponível. O campo "Buscar tarefas" abre a busca da SPEC-039 (DEC-052 q2;
 * TAR 36.01).
 *
 * O círculo conclui a tarefa com um toque (história 2; TAR 36.10), com
 * `tasks.tasks.update` e conexão: o item fica riscado no lugar enquanto o aviso
 * com "Desfazer" está na tela e depois vai para Concluídas (`useTaskCompletion`).
 */
export default function MyTasksScreen() {
  const permissions = usePermissionsState();
  const context = useServiceContext();
  const { online, markOffline } = useConnection();
  const [box, setBox] = useState(INITIAL_TAB);
  const [actionBarHeight, setActionBarHeight] = useState(0);
  const canRead = permissions.can(PERMISSIONS.TASKS_READ);
  const canCreate = permissions.can(PERMISSIONS.TASKS_CREATE);
  const canUpdate = permissions.can(PERMISSIONS.TASKS_UPDATE);
  const isPermissionsReady = !permissions.isLoading && !permissions.hasError;

  const handleFailure = useCallback(
    (error) => {
      if (taskFailureOf(error) === TASK_FAILURE.OFFLINE) markOffline();
    },
    [markOffline],
  );
  const {
    open,
    completed,
    counts,
    isExpanded,
    setExpanded,
    reload,
    markStale,
    changeItem,
    loadMore,
  } = useMyTasks({
    box,
    context,
    enabled: isPermissionsReady && canRead,
    onFailure: handleFailure,
  });

  useBackTo("/home");

  const isOffline = !online;
  const isForbidden =
    (isPermissionsReady && !canRead) ||
    (open.error !== null && taskFailureOf(open.error) === TASK_FAILURE.FORBIDDEN);
  const hasList = open.items !== null && !isForbidden;
  const isEmpty = hasList && isBoxEmpty(counts);
  const hasActionBar = canCreate && hasList && !isEmpty;

  const { complete, isCompleting } = useTaskCompletion({
    context,
    changeItem,
    markStale,
    onOffline: markOffline,
    noticeBottom: NOTICE_GAP + (hasActionBar ? actionBarHeight : 0),
  });

  function openTask(task) {
    router.push(`/tasks/${encodeURIComponent(task.id)}`);
  }

  function startTask() {
    router.push("/tasks/new");
  }

  function openSearch() {
    router.push("/tasks/search");
  }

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
        <TaskListItem
          box={box}
          isCompleting={isCompleting(item.id)}
          isJustCompleted={section.key !== COMPLETED_KEY && item.status === TASK_STATUS.DONE}
          isOffline={isOffline}
          item={item}
          onComplete={canUpdate ? (task) => complete(task, box) : undefined}
          onPress={openTask}
        />
      </View>
    );
  }

  /** O que ocupa o lugar da lista enquanto não há nenhuma tarefa a mostrar. */
  function renderState() {
    if (isForbidden) {
      return (
        <TaskStateCard
          description={TEXTS.forbiddenDescription}
          icon="lock"
          title={TEXTS.forbiddenTitle}
          tone={STATE_CARD_TONES.TASK_NEUTRAL}
        />
      );
    }
    if (permissions.hasError || open.error) {
      return (
        <TaskStateCard
          action={{
            label: TEXTS.retry,
            onPress: permissions.hasError ? permissions.reload : reload,
          }}
          description={TEXTS.errorDescription}
          icon="alert-triangle"
          title={TEXTS.errorTitle}
          tone={STATE_CARD_TONES.ATTENTION}
        />
      );
    }
    if (isEmpty) {
      const { actionLabel, ...empty } = EMPTY_STATES[box];

      return (
        <TaskStateCard
          {...empty}
          action={
            canCreate ? { label: actionLabel, onPress: startTask, disabled: isOffline } : undefined
          }
          tone={STATE_CARD_TONES.TASK_NEUTRAL}
        />
      );
    }

    return (
      <>
        <TaskListSkeleton />
        <ListLoadingCaption label={TEXTS.loading} style={styles.loadingCaption} />
      </>
    );
  }

  function renderFooter() {
    if (!hasList) return null;
    if (open.isLoadingMore || completed.isLoadingMore) {
      return <ListLoadingCaption label={TEXTS.loading} style={styles.loadingCaption} />;
    }
    if (open.moreError || (isExpanded && completed.moreError)) {
      return <FailureNotice message={TEXTS.moreError} onRetry={() => loadMore({ retry: true })} />;
    }
    if (isExpanded && completed.error) {
      return <FailureNotice message={TEXTS.completedError} onRetry={reload} />;
    }
    if (isExpanded && completed.items === null) return <TaskSkeletonCard rows={2} />;

    return null;
  }

  return (
    <View style={styles.screen}>
      <SectionList
        contentContainerStyle={styles.content}
        keyExtractor={(item) => item.id}
        ListEmptyComponent={<View style={styles.state}>{renderState()}</View>}
        ListFooterComponent={<View style={styles.footer}>{renderFooter()}</View>}
        ListHeaderComponent={
          <View style={styles.header}>
            <View style={styles.heading}>
              <Text accessibilityRole="header" style={styles.title}>
                {TEXTS.title}
              </Text>
              <Text style={styles.subtitle}>{TEXTS.subtitle}</Text>
            </View>
            {isForbidden ? null : (
              <Pressable
                accessibilityHint="Abre a busca de tarefas"
                accessibilityLabel={TEXTS.search}
                accessibilityRole="search"
                onPress={openSearch}
                style={({ pressed }) => [styles.searchEntry, pressed && styles.pressed]}
                testID="tasks-search-entry"
              >
                <Icon color={colors.palette.grey[500]} name="search" size={20} />
                <Text style={styles.searchPlaceholder}>{TEXTS.search}</Text>
              </Pressable>
            )}
            {isForbidden ? null : (
              <SegmentedControl
                accessibilityLabel={TEXTS.title}
                appearance={SEGMENTED_CONTROL_APPEARANCES.SOFT}
                onChange={setBox}
                options={TABS}
                value={box}
              />
            )}
            {hasList && isOffline ? (
              <OfflineBanner
                icon="wifi-off"
                iconSize={20}
                message={TEXTS.offline}
                style={taskOfflineBannerStyles.banner}
                textStyle={taskOfflineBannerStyles.text}
              />
            ) : null}
            {hasList && !isOffline && open.error ? (
              <FailureNotice message={TEXTS.reloadError} onRetry={reload} />
            ) : null}
          </View>
        }
        onEndReached={isOffline ? undefined : () => loadMore()}
        onEndReachedThreshold={0.5}
        renderItem={renderItem}
        renderSectionHeader={renderSectionHeader}
        sections={buildSections()}
        showsVerticalScrollIndicator={false}
        stickySectionHeadersEnabled={false}
      />
      {hasActionBar ? (
        <View onLayout={(event) => setActionBarHeight(event.nativeEvent.layout.height)}>
          <ActionBar
            action={{
              disabled: isOffline,
              label: TEXTS.create,
              onPress: startTask,
              ...taskButtonStyles({ disabled: isOffline }),
            }}
          />
        </View>
      ) : null}
    </View>
  );
}

const GAP = 16;
const CARD_BORDER = colors.palette.grey[200];

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  content: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingVertical: 24,
  },
  header: { gap: GAP },
  heading: { gap: 4 },
  // Campo "Buscar tarefas" do TAR 36.01: abre a busca, que tem o próprio campo.
  searchEntry: {
    minHeight: 48,
    paddingHorizontal: 14,
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    borderWidth: 1,
    borderColor: CARD_BORDER,
    borderRadius: 12,
    backgroundColor: colors.surface.default,
  },
  searchPlaceholder: {
    ...fontVariants.inter.regular,
    flex: 1,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[500],
  },
  title: {
    ...fontVariants.inter.bold,
    fontSize: 22,
    lineHeight: 28,
    color: colors.palette.grey[900],
  },
  subtitle: {
    ...fontVariants.inter.regular,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[500],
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
  stateAction: { height: 48, paddingHorizontal: 28 },
  // "Carregando suas tarefas…" em 13/19, cinza 500 (TAR 36.05).
  loadingCaption: { fontSize: 13, lineHeight: 19, color: colors.palette.grey[500] },
  pressed: { opacity: 0.72 },
});
