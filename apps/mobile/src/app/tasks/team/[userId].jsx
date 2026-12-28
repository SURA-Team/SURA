import { router, useLocalSearchParams } from "expo-router";
import { useCallback, useEffect, useMemo, useRef } from "react";
import { StyleSheet, View } from "react-native";
import PageHeading from "@/components/ui/PageHeading";
import { STATE_CARD_TONES } from "@/components/ui/StateCard";
import {
  ActionBar,
  FLOATING_NOTICE_TONES,
  OfflineBanner,
} from "@/features/chat/components/ChatParts";
import TaskGroupList, {
  TaskFailureNotice,
  TaskLoadingCaption,
} from "@/features/tasks/components/TaskGroupList";
import TaskListItem from "@/features/tasks/components/TaskListItem";
import TaskListSkeleton from "@/features/tasks/components/TaskListSkeleton";
import TaskNote from "@/features/tasks/components/TaskNote";
import TaskStateCard from "@/features/tasks/components/TaskStateCard";
import TeamAccessDenied, { isAccessFailure } from "@/features/tasks/components/TeamAccessDenied";
import TeamMemberCard from "@/features/tasks/components/TeamMemberCard";
import { taskButtonStyles } from "@/features/tasks/task-button-styles";
import { showTaskNotice } from "@/features/tasks/task-notice";
import { taskOfflineBannerStyles } from "@/features/tasks/task-offline-banner-styles";
import { setAssignTarget } from "@/features/tasks/team/assign-target";
import {
  assignNoticeOf,
  firstNameOf,
  hasFilter,
  NO_FILTER,
  openCountOf,
  TEAM_FAILURE,
  teamFailureOf,
  teamOfflineMessageOf,
  teamTaskPersonLineOf,
} from "@/features/tasks/team/team-panel-model";
import useTeamPanel from "@/features/tasks/team/useTeamPanel";
import useConnection from "@/features/tasks/useConnection";
import { useBackOnce } from "@/features/tasks/useLeaveOnce";
import useMyTasks from "@/features/tasks/useMyTasks";
import useServiceContext from "@/features/users/useServiceContext";
import { usePermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { listTeamMemberTasks, TASK_BOXES } from "@/services/tasks/tasks-service";
import { colors } from "@/theme";

// Textos dos frames TAR 38.11, 38.12 e 38.16. Os marcados com PENDENTE não estão nos
// frames e ficam para a UX/UI confirmar.
const TEXTS = Object.freeze({
  assign: (name) => `Atribuir tarefa a ${firstNameOf(name)}`,
  emptyTitle: "Nenhuma tarefa aberta",
  emptyDescription: (name) => `${name} não tem tarefas atribuídas agora.`,
  // PENDENTE (UX/UI): a carga, o erro e a pessoa que saiu da equipe não estão nos frames.
  loading: "Carregando as tarefas…",
  errorTitle: "Não foi possível carregar as tarefas",
  errorDescription: "Confira sua internet e tente novamente.",
  reloadError: "Não foi possível atualizar as tarefas.",
  retry: "Tentar novamente",
  unavailable: "Essa pessoa não está mais na sua equipe.",
});

// As tarefas da pessoa são o bloco "Recebidas" dela (plan.md, D5).
const BOX = TASK_BOXES.RECEIVED;

/**
 * Tarefas de uma pessoa da equipe (SPEC-038, história 2; frames TAR 38.11, 38.12 e
 * 38.16): os números dela e as tarefas atribuídas a ela, agrupadas como em Minhas
 * tarefas, só para ver. O toque abre o detalhe, em que o gestor só tem as ações das
 * tarefas que criou.
 *
 * "Atribuir tarefa" (história 3) só aparece quando o servidor diz que a pessoa pode
 * receber tarefa do gestor (`canAssign`), para quem tem `tasks.tasks.create`; fica
 * indisponível sem conexão. Na volta da criação, a lista e os números são pedidos de
 * novo (cenário 3.2).
 *
 * Quem deixou a equipe (cenário 2.5) não é mais mostrado: a tela avisa e volta para o
 * painel. O painel sem filtro para em 200 pessoas (plan.md, D9): quem não está nele é
 * procurado de novo na unidade do filtro com que o painel abriu a pessoa, antes de se
 * concluir que saiu.
 */
export default function TeamMemberScreen() {
  const { userId: memberId, propertyId = null, sectorId = null } = useLocalSearchParams();
  const routeFilter = useMemo(
    () => (propertyId ? { propertyId, sectorId: sectorId ?? null } : NO_FILTER),
    [propertyId, sectorId],
  );
  const permissions = usePermissionsState();
  const context = useServiceContext();
  const { online, markOffline } = useConnection();
  const { leave, canLeave } = useBackOnce("/tasks/team");
  const isPermissionsReady = !permissions.isLoading && !permissions.hasError;
  const canRead = permissions.can(PERMISSIONS.TASKS_READ);
  const enabled = isPermissionsReady && canRead;

  const leaveUnavailable = useCallback(() => {
    // As duas consultas podem avisar: só a primeira sai.
    if (!canLeave()) return;
    showTaskNotice(TEXTS.unavailable, { tone: FLOATING_NOTICE_TONES.ATTENTION });
    leave();
  }, [canLeave, leave]);

  const handleFailure = useCallback(
    (failure) => {
      if (failure === TEAM_FAILURE.OFFLINE) markOffline();
      if (failure === TEAM_FAILURE.UNAVAILABLE) leaveUnavailable();
    },
    [leaveUnavailable, markOffline],
  );
  const handleListFailure = useCallback(
    (error) => handleFailure(teamFailureOf(error)),
    [handleFailure],
  );
  const listPage = useCallback(
    ({ section, page }, caller) => listTeamMemberTasks(memberId, { section, page }, caller),
    [memberId],
  );

  const {
    panel,
    filter: panelFilter,
    failure: panelFailure,
    isLoading: isPanelLoading,
    reload: reloadPanel,
    applyFilter,
  } = useTeamPanel({
    context,
    enabled,
    onFailure: handleFailure,
  });
  const list = useMyTasks({
    box: BOX,
    context,
    enabled,
    listPage,
    onFailure: handleListFailure,
  });

  const member = panel?.members.find((candidate) => candidate.id === memberId) ?? null;
  const isPanelSettled = panel !== null && !isPanelLoading && panelFailure === null;
  // Fora das 200 do painel sem filtro, a pessoa é procurada uma vez na unidade dela.
  const hasTriedUnitRef = useRef(false);
  useEffect(() => {
    if (!isPanelSettled || member !== null) return;
    if (hasFilter(routeFilter) && !hasFilter(panelFilter) && !hasTriedUnitRef.current) {
      hasTriedUnitRef.current = true;
      applyFilter(routeFilter);
      return;
    }
    // A lista pode ter respondido antes de a pessoa sair da equipe: o painel também diz.
    leaveUnavailable();
  }, [applyFilter, isPanelSettled, leaveUnavailable, member, panel, panelFilter, routeFilter]);

  const { open, counts } = list;
  const listFailure = open.error === null ? null : teamFailureOf(open.error);
  const accessFailure = [panelFailure, listFailure].find(isAccessFailure);
  if ((isPermissionsReady && !canRead) || accessFailure) {
    return <TeamAccessDenied failure={accessFailure ?? TEAM_FAILURE.FORBIDDEN} onBack={leave} />;
  }

  const isOffline = !online;
  const hasList = member !== null && open.items !== null;
  // A pessoa que saiu da equipe some do painel, e a lista dela responde 404: a tela está
  // de saída, e não com erro.
  const isLeaving = listFailure === TEAM_FAILURE.UNAVAILABLE;
  const failure = isLeaving ? null : (panelFailure ?? listFailure);
  const hasError = permissions.hasError || (!hasList && failure !== null);
  const canAssign =
    hasList && member.canAssign && permissions.can(PERMISSIONS.TASKS_CREATE);

  function reload() {
    if (permissions.hasError) {
      permissions.reload();
      return;
    }
    reloadPanel();
    list.reload();
  }

  function openTask(task) {
    // `from=team` mostra o detalhe como visto pelo painel (TAR 38.14).
    router.push(`/tasks/${encodeURIComponent(task.id)}?from=team`);
  }

  function assignTask() {
    setAssignTarget(member);
    router.push(`/tasks/new?assigneeId=${encodeURIComponent(member.id)}`);
  }

  function renderNotice() {
    if (isOffline) {
      return (
        <OfflineBanner
          icon="wifi-off"
          iconSize={20}
          message={teamOfflineMessageOf(panel.generatedAt, { canAssign })}
          style={taskOfflineBannerStyles.banner}
          textStyle={taskOfflineBannerStyles.text}
        />
      );
    }

    return failure ? <TaskFailureNotice message={TEXTS.reloadError} onRetry={reload} /> : null;
  }

  function renderState() {
    if (hasError) {
      return (
        <TaskStateCard
          action={{ label: TEXTS.retry, onPress: reload }}
          description={TEXTS.errorDescription}
          icon="alert-triangle"
          title={TEXTS.errorTitle}
          tone={STATE_CARD_TONES.ATTENTION}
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
        contentStyle={styles.content}
        hasList={hasList}
        header={
          <View style={styles.header}>
            <PageHeading onBack={leave} variant="frame" />
            {member && !hasError ? <TeamMemberCard member={member} /> : null}
            {hasList ? renderNotice() : null}
            {hasList && !member.canAssign ? (
              <TaskNote icon="info" isInfo message={assignNoticeOf(member, panel.members)} />
            ) : null}
            {hasList && openCountOf(counts) === 0 ? (
              <TaskStateCard
                description={TEXTS.emptyDescription(member.name)}
                icon="task-square"
                title={TEXTS.emptyTitle}
                tone={STATE_CARD_TONES.TASK_NEUTRAL}
              />
            ) : null}
          </View>
        }
        isOffline={isOffline}
        list={list}
        loadingLabel={TEXTS.loading}
        renderTask={(item) => (
          <TaskListItem
            box={BOX}
            hasCircle={false}
            item={item}
            onPress={openTask}
            personLine={teamTaskPersonLineOf(item, context.userId)}
          />
        )}
        state={hasList ? null : renderState()}
      />
      {canAssign ? (
        <ActionBar
          action={{
            disabled: isOffline,
            label: TEXTS.assign(member.name),
            onPress: assignTask,
            ...taskButtonStyles({ disabled: isOffline }),
          }}
        />
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  // O "Voltar" já tem 13 em cima do texto: 11 + 13 dão os 24 do frame.
  content: { paddingTop: 11 },
  header: { gap: 16 },
});
