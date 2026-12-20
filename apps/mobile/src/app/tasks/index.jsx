import { router } from "expo-router";
import { useCallback, useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import SegmentedControl, { SEGMENTED_CONTROL_APPEARANCES } from "@/components/ui/SegmentedControl";
import { STATE_CARD_TONES } from "@/components/ui/StateCard";
import { ActionBar, OfflineBanner } from "@/features/chat/components/ChatParts";
import TaskGroupList, {
  TaskFailureNotice,
  TaskLoadingCaption,
} from "@/features/tasks/components/TaskGroupList";
import TaskListItem from "@/features/tasks/components/TaskListItem";
import TaskListSkeleton from "@/features/tasks/components/TaskListSkeleton";
import TaskStateCard from "@/features/tasks/components/TaskStateCard";
import { isBoxEmpty } from "@/features/tasks/my-tasks-model";
import { taskButtonStyles } from "@/features/tasks/task-button-styles";
import { taskOfflineBannerStyles } from "@/features/tasks/task-offline-banner-styles";
import { TASK_FAILURE, taskFailureOf } from "@/features/tasks/task-form-model";
import useConnection from "@/features/tasks/useConnection";
import useMyTasks from "@/features/tasks/useMyTasks";
import useTasksNews from "@/features/tasks/useTasksNews";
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
  // PENDENTE (UX/UI): a falha ao atualizar, com tarefas já na tela, não está nos
  // frames.
  reloadError: "Não foi possível atualizar suas tarefas.",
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

/** Distância entre o aviso flutuante e a barra de ação, ou a base da tela (TAR 36.10). */
const NOTICE_GAP = 16;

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
  const list = useMyTasks({
    box,
    context,
    enabled: isPermissionsReady && canRead,
    onFailure: handleFailure,
  });
  const { open, counts, reload, markStale, changeItem } = list;

  // Marca de novo dos itens com aviso não lido (SPEC-037, TAR 37.09).
  const news = useTasksNews({ enabled: isPermissionsReady && canRead });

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

  function renderTask(item, { isCompleted }) {
    return (
      <TaskListItem
        box={box}
        isCompleting={isCompleting(item.id)}
        isJustCompleted={!isCompleted && item.status === TASK_STATUS.DONE}
        isNew={news.isNew(item.id)}
        isOffline={isOffline}
        item={item}
        onComplete={canUpdate ? (task) => complete(task, box) : undefined}
        onPress={openTask}
      />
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
        <TaskLoadingCaption label={TEXTS.loading} />
      </>
    );
  }

  return (
    <View style={styles.screen}>
      <TaskGroupList
        hasList={hasList}
        header={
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
              <TaskFailureNotice message={TEXTS.reloadError} onRetry={reload} />
            ) : null}
          </View>
        }
        isOffline={isOffline}
        list={list}
        loadingLabel={TEXTS.loading}
        renderTask={renderTask}
        state={renderState()}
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

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  header: { gap: 16 },
  heading: { gap: 4 },
  // Campo "Buscar tarefas" do TAR 36.01: abre a busca, que tem o próprio campo.
  searchEntry: {
    minHeight: 48,
    paddingHorizontal: 14,
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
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
  pressed: { opacity: 0.72 },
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
});
