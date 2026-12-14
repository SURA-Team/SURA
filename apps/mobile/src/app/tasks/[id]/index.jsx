import { router, useFocusEffect, useLocalSearchParams } from "expo-router";
import { Fragment, useCallback, useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import Avatar from "@/components/ui/Avatar";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import PageHeading from "@/components/ui/PageHeading";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import {
  ActionBar,
  FLOATING_NOTICE_TONES,
  InfoNote,
  OfflineBanner,
} from "@/features/chat/components/ChatParts";
import TaskSourceLink from "@/features/tasks/components/TaskSourceLink";
import TaskStatusBadge from "@/features/tasks/components/TaskStatusBadge";
import TaskStatusControl, {
  TaskStatusAction,
} from "@/features/tasks/components/TaskStatusControl";
import { dueLabelOf } from "@/features/tasks/my-tasks-model";
import {
  TASK_CHANGE_FAILURE,
  TASK_CHANGE_MESSAGES,
  taskActionsOf,
} from "@/features/tasks/task-actions-model";
import { taskButtonStyles } from "@/features/tasks/task-button-styles";
import {
  assigneeLineOf,
  boxLabelOf,
  creatorLineOf,
  datesLabelOf,
  detailBadgeOf,
  offlineMessageOf,
} from "@/features/tasks/task-detail-model";
import { showTaskNotice } from "@/features/tasks/task-notice";
import { takeTaskRefusal } from "@/features/tasks/task-refusal";
import useConnection from "@/features/tasks/useConnection";
import useTask from "@/features/tasks/useTask";
import useTaskStatusChange from "@/features/tasks/useTaskStatusChange";
import useServiceContext from "@/features/users/useServiceContext";
import useBackTo from "@/hooks/useBackTo";
import { usePermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { TASK_STATUS } from "@/services/tasks/tasks-service";
import { colors, fontVariants } from "@/theme";

// Textos dos frames TAR 36.11 a 36.16. Os marcados com PENDENTE não estão nos
// frames e ficam para a UX/UI confirmar (conferência da T052).
const TEXTS = Object.freeze({
  onlyCreatorEdits: "Só quem criou pode editar o título, a descrição, o prazo e o responsável.",
  edit: "Editar",
  unassigned: "Sem responsável",
  loading: "Carregando a tarefa…",
  retry: "Tentar novamente",
  // PENDENTE (UX/UI): o erro ao abrir, o acesso negado e a falha ao mudar o status
  // não estão nos frames; seguem os da lista.
  errorTitle: "Não foi possível carregar a tarefa",
  errorDescription: "Confira sua internet e tente novamente.",
  forbiddenTitle: "Você não pode ver tarefas",
  forbiddenDescription:
    "Você não tem permissão para ver tarefas. Fale com o administrador da propriedade.",
  changeError: "Não foi possível mudar o status. Tente novamente.",
});

/** Distância entre o aviso flutuante e a barra de ação (TAR 36.10). */
const NOTICE_GAP = 16;

/** Uma linha do cartão de dados: o ícone, o rótulo e o valor. */
function DataRow({ icon, label, children }) {
  return (
    <View style={styles.dataRow}>
      <Icon color={colors.palette.grey[500]} name={icon} size={20} />
      <View style={styles.dataTexts}>
        <Text style={styles.dataLabel}>{label}</Text>
        {children}
      </View>
    </View>
  );
}

function PersonLine({ person }) {
  return (
    <View style={styles.person}>
      <Avatar colored name={person.avatarName} size={32} uri={person.photoUrl} />
      <View style={styles.personTexts}>
        <Text numberOfLines={1} style={styles.personName}>
          {person.name}
        </Text>
        {person.detail ? (
          <Text numberOfLines={1} style={styles.personDetail}>
            {person.detail}
          </Text>
        ) : null}
      </View>
    </View>
  );
}

/** Prazo, pessoas, origem e datas (TAR 36.11 a 36.14; a origem, TAR 35.17). */
function TaskData({ task, userId }) {
  const assignee = assigneeLineOf(task, userId);
  const creator = creatorLineOf(task, userId);
  const rows = [
    <DataRow icon="calendar" key="due" label="Prazo">
      <Text style={[styles.dataValue, task.overdue && styles.dataValueOverdue]}>
        {dueLabelOf(task)}
      </Text>
    </DataRow>,
    <DataRow icon="user" key="assignee" label="Responsável">
      {assignee ? (
        <PersonLine person={assignee} />
      ) : (
        <Text style={[styles.dataValue, styles.dataValueEmpty]}>{TEXTS.unassigned}</Text>
      )}
    </DataRow>,
    creator && (
      <DataRow icon="user-add" key="creator" label="Criada por">
        <PersonLine person={creator} />
      </DataRow>
    ),
    task.source && (
      <DataRow icon="chat" key="source" label="Origem">
        <TaskSourceLink isInline source={task.source} />
      </DataRow>
    ),
    <DataRow icon="clock-outline" key="dates" label="Datas">
      <Text style={styles.dataValue}>{datesLabelOf(task)}</Text>
    </DataRow>,
  ].filter(Boolean);

  return (
    <View style={styles.dataCard}>
      {rows.map((row, index) => (
        <Fragment key={row.key}>
          {index === 0 ? null : <View style={styles.divider} />}
          {row}
        </Fragment>
      ))}
    </View>
  );
}

/** Aviso amarelo no corpo da tela (TAR 36.15). */
function AttentionNote({ message }) {
  return (
    <View accessibilityLiveRegion="polite" accessibilityRole="alert" style={styles.attention}>
      <Icon color={colors.tasks.returnedText} name="alert-triangle" size={20} />
      <Text style={styles.attentionText}>{message}</Text>
    </View>
  );
}

/**
 * Detalhe da tarefa (SPEC-036, história 3; frames TAR 36.11 a 36.16): os dados, o
 * status e as ações de quem vê. O responsável muda o andamento; ele e quem criou
 * concluem e reabrem; só quem criou edita. Quem decide é o servidor
 * (`task-actions-model`).
 *
 * A tarefa é consultada toda vez que a tela ganha o foco, também na volta da
 * edição (D18). Quando uma alteração é recusada porque a tarefa mudou, aqui ou na
 * edição, a tela mostra a tarefa atualizada e o aviso (D4 e D25). Quando ela não
 * está mais disponível, avisa e volta para a lista. Sem conexão, os dados
 * continuam na tela, e as ações ficam indisponíveis.
 *
 * Devolver (história 4) e Excluir (história 5) ainda não aparecem.
 */
export default function TaskDetailScreen() {
  const { id } = useLocalSearchParams();
  const permissions = usePermissionsState();
  const context = useServiceContext();
  const { online, markOffline } = useConnection();
  const leave = useBackTo("/tasks");
  const [isRefused, setIsRefused] = useState(false);
  const [actionBarHeight, setActionBarHeight] = useState(0);
  const { userId } = context;
  const isPermissionsReady = !permissions.isLoading && !permissions.hasError;
  const canRead = isPermissionsReady && permissions.can(PERMISSIONS.TASKS_READ);
  const canUpdate = isPermissionsReady && permissions.can(PERMISSIONS.TASKS_UPDATE);

  const leaveUnavailable = useCallback(() => {
    showTaskNotice(TASK_CHANGE_MESSAGES[TASK_CHANGE_FAILURE.UNAVAILABLE], {
      tone: FLOATING_NOTICE_TONES.ATTENTION,
    });
    leave();
  }, [leave]);

  const handleLoadFailure = useCallback(
    (loadFailure) => {
      if (loadFailure === TASK_CHANGE_FAILURE.UNAVAILABLE) leaveUnavailable();
      if (loadFailure === TASK_CHANGE_FAILURE.OFFLINE) markOffline();
    },
    [leaveUnavailable, markOffline],
  );
  const { task, failure, isLoading, load, setTask } = useTask({
    taskId: id,
    context,
    onFailure: handleLoadFailure,
  });

  useFocusEffect(
    useCallback(() => {
      if (!canRead) return;
      setIsRefused(takeTaskRefusal(id));
      load();
    }, [canRead, id, load]),
  );

  function showChanged(next, refused) {
    setTask(next);
    setIsRefused(refused);
  }

  const change = useTaskStatusChange({
    task,
    context,
    onChanged: (next) => showChanged(next, false),
    onRefused: (next) => showChanged(next, true),
    onUnavailable: leaveUnavailable,
    onFailure: (changeFailure) => {
      if (changeFailure === TASK_CHANGE_FAILURE.OFFLINE) {
        markOffline();
        return;
      }
      // Sem sessão, o app já foi para o login.
      if (changeFailure === TASK_CHANGE_FAILURE.SESSION_ENDED) return;
      showTaskNotice(TEXTS.changeError, {
        bottom: NOTICE_GAP + actionBarHeight,
        tone: FLOATING_NOTICE_TONES.ATTENTION,
      });
    },
  });

  /** O que ocupa o lugar da tarefa enquanto ela não pode ser mostrada. */
  function renderState() {
    if ((isPermissionsReady && !canRead) || failure === TASK_CHANGE_FAILURE.FORBIDDEN) {
      return (
        <StateCard
          description={TEXTS.forbiddenDescription}
          icon="lock"
          title={TEXTS.forbiddenTitle}
          tone={STATE_CARD_TONES.NEUTRAL}
        />
      );
    }
    // Nestas duas, a tela já está saindo.
    const isLeaving =
      failure === TASK_CHANGE_FAILURE.UNAVAILABLE || failure === TASK_CHANGE_FAILURE.SESSION_ENDED;
    if (permissions.hasError || (failure && !isLeaving)) {
      return (
        <StateCard
          action={{
            label: TEXTS.retry,
            onPress: permissions.hasError ? permissions.reload : load,
          }}
          description={TEXTS.errorDescription}
          icon="alert-triangle"
          title={TEXTS.errorTitle}
          tone={STATE_CARD_TONES.ATTENTION}
        />
      );
    }

    return <SkeletonList count={3} label={TEXTS.loading} />;
  }

  // Sem conexão, a tarefa já carregada continua na tela (TAR 36.16).
  if (!task || (failure && failure !== TASK_CHANGE_FAILURE.OFFLINE)) {
    return (
      <View style={styles.screen}>
        <View style={styles.content}>
          <PageHeading onBack={leave} />
          {renderState()}
        </View>
      </View>
    );
  }

  const isOffline = !online;
  const isDone = task.status === TASK_STATUS.DONE;
  const actions = canUpdate ? taskActionsOf(task, userId) : null;
  const hasActionBar = Boolean(actions && (actions.canComplete || actions.canReopen));
  const statusProps = { task, userId, change, isOffline, isBusy: isLoading };

  function renderNotice() {
    if (isOffline) {
      return <OfflineBanner icon="wifi-off" iconSize={20} message={offlineMessageOf(actions)} />;
    }
    if (isRefused) {
      return <AttentionNote message={TASK_CHANGE_MESSAGES[TASK_CHANGE_FAILURE.CHANGED]} />;
    }
    if (task.createdById !== userId && !isDone) {
      return <InfoNote message={TEXTS.onlyCreatorEdits} />;
    }

    return null;
  }

  return (
    <View style={styles.screen}>
      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        <PageHeading onBack={leave} />
        <View style={styles.statusRow}>
          <TaskStatusBadge badge={detailBadgeOf(task)} />
          <Text style={styles.box}>{boxLabelOf(task, userId)}</Text>
        </View>
        <View style={styles.heading}>
          <Text accessibilityRole="header" style={[styles.title, isDone && styles.titleDone]}>
            {task.title}
          </Text>
          {task.description ? <Text style={styles.description}>{task.description}</Text> : null}
        </View>
        {renderNotice()}
        {actions ? <TaskStatusControl {...statusProps} /> : null}
        <TaskData task={task} userId={userId} />
      </ScrollView>
      {hasActionBar ? (
        <View onLayout={(event) => setActionBarHeight(event.nativeEvent.layout.height)}>
          <ActionBar>
            <TaskStatusAction {...statusProps} />
            {actions.canEdit ? (
              <Button
                buttonStyle={BUTTON_STYLES.OUTLINE}
                disabled={isOffline || isLoading || change.pendingStatus !== null}
                label={TEXTS.edit}
                onPress={() => router.push(`/tasks/${encodeURIComponent(task.id)}/edit`)}
                size={BUTTON_SIZES.LARGE}
                {...taskButtonStyles({ buttonStyle: BUTTON_STYLES.OUTLINE, disabled: isOffline })}
              />
            ) : null}
          </ActionBar>
        </View>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  content: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 16,
    paddingBottom: 24,
    gap: 16,
  },
  statusRow: { flexDirection: "row", alignItems: "center", gap: 8 },
  box: {
    ...fontVariants.inter.medium,
    flexShrink: 1,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  heading: { gap: 6 },
  title: {
    ...fontVariants.inter.bold,
    fontSize: 22,
    lineHeight: 32,
    color: colors.palette.grey[900],
  },
  titleDone: { color: colors.palette.grey[500] },
  description: {
    ...fontVariants.inter.regular,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[600],
  },
  attention: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 10,
    paddingHorizontal: 14,
    paddingVertical: 12,
    borderRadius: 12,
    backgroundColor: colors.tasks.returnedBackground,
  },
  attentionText: {
    ...fontVariants.inter.medium,
    flex: 1,
    fontSize: 13,
    lineHeight: 19,
    color: colors.tasks.returnedText,
  },
  dataCard: {
    paddingHorizontal: 16,
    paddingVertical: 4,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  divider: { height: 1, backgroundColor: colors.palette.grey[200] },
  dataRow: { paddingVertical: 12, flexDirection: "row", alignItems: "flex-start", gap: 12 },
  dataTexts: { flex: 1, minWidth: 0, gap: 4 },
  dataLabel: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  dataValue: {
    ...fontVariants.inter.medium,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[900],
  },
  dataValueOverdue: { color: colors.tasks.overdue },
  dataValueEmpty: { color: colors.palette.grey[500] },
  person: { flexDirection: "row", alignItems: "center", gap: 10 },
  personTexts: { flex: 1, minWidth: 0 },
  personName: {
    ...fontVariants.inter.semiBold,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[900],
  },
  personDetail: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
});
