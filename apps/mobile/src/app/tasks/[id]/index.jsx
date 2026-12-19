import { router, useFocusEffect, useLocalSearchParams } from "expo-router";
import { Fragment, useCallback, useEffect, useRef, useState } from "react";
import { AppState, ScrollView, StyleSheet, Text, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import Avatar from "@/components/ui/Avatar";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import PageHeading from "@/components/ui/PageHeading";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import { ActionBar, FLOATING_NOTICE_TONES, OfflineBanner } from "@/features/chat/components/ChatParts";
import ReturnTaskSheet from "@/features/tasks/components/ReturnTaskSheet";
import TaskNote from "@/features/tasks/components/TaskNote";
import TaskSourceLink from "@/features/tasks/components/TaskSourceLink";
import TaskStatusBadge from "@/features/tasks/components/TaskStatusBadge";
import TaskStatusControl, {
  TaskStatusAction,
} from "@/features/tasks/components/TaskStatusControl";
import { dueLabelOf } from "@/features/tasks/my-tasks-model";
import {
  TASK_CHANGE_FAILURE,
  TASK_CHANGE_MESSAGES,
} from "@/features/tasks/task-actions-model";
import { taskButtonStyles } from "@/features/tasks/task-button-styles";
import { forgetTask } from "@/features/tasks/task-cache";
import { requestTaskChange } from "@/features/tasks/task-change-request";
import {
  TASK_NEEDS_INTERNET_TEXTS,
  TaskNeedsInternetCard,
} from "@/features/tasks/components/TaskUnavailable";
import { taskOfflineBannerStyles } from "@/features/tasks/task-offline-banner-styles";
import {
  assigneeLineOf,
  boxLabelOf,
  creatorLineOf,
  datesLabelOf,
  detailActionsOf,
  detailBadgesOf,
  isManagerView,
  offlineMessageOf,
  returnNoteOf,
} from "@/features/tasks/task-detail-model";
import { LIST_NOTICE_OPTIONS, showTaskNotice } from "@/features/tasks/task-notice";
import { takeTaskRefusal } from "@/features/tasks/task-refusal";
import useConnection from "@/features/tasks/useConnection";
import useConversationAbsence from "@/features/tasks/useConversationAbsence";
import { useBackOnce } from "@/features/tasks/useLeaveOnce";
import useTask from "@/features/tasks/useTask";
import useTaskStatusChange from "@/features/tasks/useTaskStatusChange";
import useNotifications from "@/features/notifications/useNotifications";
import useOpenNotificationItem from "@/features/notifications/useOpenNotificationItem";
import useServiceContext from "@/features/users/useServiceContext";
import { usePermissionsState } from "@/hooks/useUserPermissions";
import { subscribeNotificationsReceived } from "@/services/notifications/notification-handler";
import { NOTIFICATION_MODULES } from "@/services/notifications/notification-types";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { deleteTask, TASK_STATUS } from "@/services/tasks/tasks-service";
import { colors, fontVariants } from "@/theme";

// Espera antes de ler de novo, com a rede no ar, a tarefa aberta sem internet.
const READ_AGAIN_DELAY_MS = 1000;

// Textos dos frames TAR 36.11 a 36.16, 36.23 a 36.26 e 38.13. Os marcados com PENDENTE não
// estão nos frames e ficam para a UX/UI confirmar (conferência da T052, da T062 e da
// T069).
const TEXTS = Object.freeze({
  onlyCreatorEdits: "Só quem criou pode editar o título, a descrição, o prazo e o responsável.",
  // O frame TAR 38.13 diz "ou a responsável podem mudar"; o contrato não traz o gênero
  // da pessoa, e o texto ficou neutro (PENDENTE, UX/UI).
  onlyToSee:
    "Só para ver. Você acompanha esta tarefa como gestor. Só quem criou ou é responsável pode mudar.",
  edit: "Editar",
  assign: "Atribuir a outra pessoa",
  returnTask: "Devolver a quem criou",
  returned: (name) => `Tarefa devolvida para ${name}.`,
  remove: "Excluir",
  removeTitle: "Excluir este lembrete?",
  removeDescription:
    "Ele sai das suas tarefas e não volta. Para tarefas de colegas, use concluir ou devolver.",
  removeConfirm: "Sim, excluir",
  cancel: "Cancelar",
  removed: "Lembrete excluído.",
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
  // PENDENTE (UX/UI): a devolução sem o nome de quem criou, a exclusão em curso e a
  // falha dela também não estão nos frames.
  returnedWithoutName: "Tarefa devolvida para quem criou.",
  removing: "Excluindo…",
  removeError: "Não foi possível excluir o lembrete. Tente novamente.",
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
function TaskData({ task, userId, isOutsideChat }) {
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
        <TaskSourceLink isAbsent={isOutsideChat} isInline source={task.source} />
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

/** Botão com contorno da barra de ação, ao lado dos outros da mesma linha (TAR 36.14). */
function SecondaryAction({ label, onPress, isOffline, isBusy, isDanger = false }) {
  const { style, textStyle } = taskButtonStyles({
    buttonStyle: BUTTON_STYLES.OUTLINE,
    disabled: isOffline,
    isDanger,
  });

  return (
    <Button
      buttonStyle={BUTTON_STYLES.OUTLINE}
      disabled={isOffline || isBusy}
      label={label}
      onPress={onPress}
      size={BUTTON_SIZES.LARGE}
      style={[style, styles.secondaryAction]}
      textStyle={textStyle}
    />
  );
}

/**
 * Detalhe da tarefa (SPEC-036, histórias 3 a 5; frames TAR 36.11 a 36.16 e 36.21 a
 * 36.26): os dados, o status e as ações de quem vê. O responsável muda o andamento e
 * devolve; ele e quem criou concluem e reabrem; só quem criou edita, atribui de novo a
 * devolvida e exclui o lembrete. Quem decide é o servidor (`task-actions-model`).
 *
 * A tarefa é consultada toda vez que a tela ganha o foco, também na volta da
 * edição (D18). Quando uma alteração é recusada porque a tarefa mudou, aqui ou na
 * edição, a tela mostra a tarefa atualizada e o aviso (D4 e D25). Quando ela não
 * está mais disponível, avisa e volta para a lista. Sem conexão, os dados
 * continuam na tela, e as ações ficam indisponíveis; aberta pelo aviso sem
 * conexão, mostra os últimos dados lidos ou avisa que precisa de internet
 * (SPEC-037, TAR 37.06). Abrir a tarefa marca os avisos dela como lidos. Com a tela
 * aberta, o push da tarefa não aparece: a tela lê a tarefa de novo quando ele chega e
 * quando o aplicativo volta ao primeiro plano.
 *
 * Devolver e excluir tiram a tarefa da vista de quem pede: no sucesso, a tela volta
 * para a lista, com o aviso.
 *
 * O gestor do responsável também vê a tarefa, sem nenhuma ação, com o aviso de que é só
 * para ver (SPEC-038, cenários 2.2 e 2.3; TAR 38.13). Nas que ele criou, tem as ações de
 * quem criou (cenário 2.4); `from=team`, na rota, mostra de onde ela foi aberta (TAR
 * 38.14).
 */
export default function TaskDetailScreen() {
  const { id, from } = useLocalSearchParams();
  const isFromTeam = from === "team";
  const permissions = usePermissionsState();
  const context = useServiceContext();
  const { online, markOffline } = useConnection();
  const { leave, canLeave } = useBackOnce(isFromTeam ? "/tasks/team" : "/tasks");
  const [isRefused, setIsRefused] = useState(false);
  const [actionBarHeight, setActionBarHeight] = useState(0);
  const [isReturning, setIsReturning] = useState(false);
  const [isConfirmingRemoval, setIsConfirmingRemoval] = useState(false);
  const [canRetryPermissions, setCanRetryPermissions] = useState(false);
  const { userId } = context;
  const isPermissionsReady = !permissions.isLoading && !permissions.hasError;
  const canRead = isPermissionsReady && permissions.can(PERMISSIONS.TASKS_READ);
  // As permissões são lidas a cada tela, e sem internet essa leitura também falha. A
  // tarefa é pedida mesmo assim: quem decide quem vê é o servidor, e sem ele a tela
  // mostra os últimos dados ou o aviso de que precisa de internet (TAR 37.06).
  const canLoad = canRead || permissions.hasError;

  const { markItemsRead } = useNotifications();
  const markItemsReadRef = useRef(markItemsRead);
  useEffect(() => {
    markItemsReadRef.current = markItemsRead;
  }, [markItemsRead]);

  const leaveUnavailable = useCallback(() => {
    // Os avisos da tarefa que saiu da vista também ficam lidos: ela não abre mais, e o
    // contador de Minhas tarefas ficaria com um item que a lista não mostra.
    markItemsReadRef.current?.(NOTIFICATION_MODULES.TASKS, [id])?.catch?.(() => {});
    // A tela já saiu, pelo toque ou por outra resposta: este motivo não vale mais.
    if (!canLeave()) return;
    showTaskNotice(TASK_CHANGE_MESSAGES[TASK_CHANGE_FAILURE.UNAVAILABLE], {
      tone: FLOATING_NOTICE_TONES.ATTENTION,
    });
    leave();
  }, [canLeave, id, leave]);

  const handleLoadFailure = useCallback(
    (loadFailure) => {
      if (loadFailure === TASK_CHANGE_FAILURE.UNAVAILABLE) leaveUnavailable();
      if (loadFailure === TASK_CHANGE_FAILURE.OFFLINE) markOffline();
    },
    [leaveUnavailable, markOffline],
  );
  const { task, failure, isLoading, load, refresh, setTask } = useTask({
    taskId: id,
    context,
    onFailure: handleLoadFailure,
    keepLastData: true,
  });
  const isLoadOffline = failure === TASK_CHANGE_FAILURE.OFFLINE;
  // O servidor pode voltar entre as duas leituras: a das permissões falha, e a da tarefa
  // dá certo. Depois de uma falha de conexão, as permissões têm mais uma tentativa.
  if (isLoadOffline && !canRetryPermissions) setCanRetryPermissions(true);
  const isWaitingServer = isLoadOffline || (canRetryPermissions && permissions.hasError);
  // Sem conexão, a tarefa já carregada continua na tela (TAR 36.16), também a aberta
  // pelo aviso com os últimos dados (TAR 37.06). As outras falhas ocupam o lugar dela.
  const isTaskShown = Boolean(task) && (isWaitingServer || !(failure || permissions.hasError));
  // Os avisos da tarefa ficam lidos quando ela aparece, em todos os aparelhos, e o push
  // dela não aparece com a tela aberta (SPEC-037, cenário 3.4 e D13).
  useOpenNotificationItem(NOTIFICATION_MODULES.TASKS, isTaskShown ? [task.id] : []);

  const isOnlyManager = task !== null && isManagerView(task, userId);
  const isOutsideChat = useConversationAbsence(isOnlyManager ? task.source : null, context);

  useFocusEffect(
    useCallback(() => {
      if (!canLoad) return undefined;
      setIsRefused(takeTaskRefusal(id));
      load();
      // O push desta tarefa não aparece e já fica lido: quem mostra a mudança é a tela.
      // Lida sem a pessoa pedir, a falha do servidor deixa a tarefa como estava.
      const stopListening = subscribeNotificationsReceived((data) => {
        if (data?.module === NOTIFICATION_MODULES.TASKS && String(data?.itemId) === id) refresh();
      });
      const subscription = AppState.addEventListener("change", (state) => {
        if (state === "active") refresh();
      });

      return () => {
        stopListening();
        subscription?.remove?.();
      };
    }, [canLoad, id, load, refresh]),
  );

  // Sem as permissões lidas, as ações aparecem indisponíveis, como no TAR 36.16, até
  // elas chegarem.
  const canUpdate = isPermissionsReady
    ? permissions.can(PERMISSIONS.TASKS_UPDATE)
    : isWaitingServer;
  // Com as permissões de volta, a tarefa é pedida de novo pelo efeito do foco.
  const retry = permissions.hasError ? permissions.reload : load;

  // A tarefa aberta sem internet é lida de novo sozinha, até uma leitura dar certo.
  // Depois de cada falha, `online` só volta quando o aparelho está na rede
  // (`useConnection`): vale também para o servidor que não respondeu com a rede no ar.
  const isReading = isLoading || permissions.isLoading;
  const shouldReadAgain = isWaitingServer && online && !isReading;
  useFocusEffect(
    useCallback(() => {
      if (!shouldReadAgain) return undefined;
      const timer = setTimeout(() => {
        if (!isLoadOffline) setCanRetryPermissions(false);
        retry();
      }, READ_AGAIN_DELAY_MS);
      return () => clearTimeout(timer);
    }, [isLoadOffline, retry, shouldReadAgain]),
  );

  function showChanged(next, refused) {
    setTask(next);
    setIsRefused(refused);
  }

  /** As falhas que não mudam a tarefa na tela. */
  function showFailure(changeFailure, message) {
    if (changeFailure === TASK_CHANGE_FAILURE.OFFLINE) {
      markOffline();
      return;
    }
    // Sem sessão, o app já foi para o login.
    if (changeFailure === TASK_CHANGE_FAILURE.SESSION_ENDED) return;
    showTaskNotice(message, {
      bottom: NOTICE_GAP + actionBarHeight,
      tone: FLOATING_NOTICE_TONES.ATTENTION,
    });
  }

  const change = useTaskStatusChange({
    task,
    context,
    onChanged: (next) => showChanged(next, false),
    onRefused: (next) => showChanged(next, true),
    onUnavailable: leaveUnavailable,
    onFailure: (changeFailure) => showFailure(changeFailure, TEXTS.changeError),
  });

  /**
   * A tarefa saiu da vista de quem pediu: volta para a lista, com o aviso. O aviso vale
   * mesmo que uma consulta paralela já tenha recebido 404 e saído, e troca o dela.
   */
  function leaveToList(message) {
    // Devolvida ou excluída, ela não abre mais com os últimos dados (TAR 37.06).
    forgetTask(userId, id);
    showTaskNotice(message, LIST_NOTICE_OPTIONS);
    leave();
  }

  // O `AppModal` mostra o andamento, trava o toque duplo e fecha no fim.
  async function removeReminder() {
    const { failure: removalFailure, freshTask } = await requestTaskChange(task.id, context, () =>
      deleteTask(task.id, task.version, context),
    );

    if (removalFailure === null) leaveToList(TEXTS.removed);
    else if (removalFailure === TASK_CHANGE_FAILURE.CHANGED) showChanged(freshTask, true);
    else if (removalFailure === TASK_CHANGE_FAILURE.UNAVAILABLE) leaveUnavailable();
    else showFailure(removalFailure, TEXTS.removeError);
  }

  /** O que ocupa o lugar da tarefa enquanto ela não pode ser mostrada. */
  function renderState() {
    if ((isPermissionsReady && !canRead) || failure === TASK_CHANGE_FAILURE.FORBIDDEN) {
      return (
        <StateCard
          description={TEXTS.forbiddenDescription}
          icon="lock"
          title={TEXTS.forbiddenTitle}
          tone={STATE_CARD_TONES.TASK_NEUTRAL}
        />
      );
    }
    // Nestas duas, a tela já está saindo.
    const isLeaving =
      failure === TASK_CHANGE_FAILURE.UNAVAILABLE || failure === TASK_CHANGE_FAILURE.SESSION_ENDED;
    if (!isLoading && (permissions.hasError || (failure && !isLeaving))) {
      return (
        <StateCard
          action={{ label: TEXTS.retry, onPress: retry }}
          description={TEXTS.errorDescription}
          icon="alert-triangle"
          title={TEXTS.errorTitle}
          tone={STATE_CARD_TONES.ATTENTION}
        />
      );
    }

    return <SkeletonList count={3} label={TEXTS.loading} />;
  }

  // Sem conexão e sem dados da tarefa, o aviso de que precisa de internet (TAR 37.06).
  if (!task && isLoadOffline) {
    return (
      <View style={styles.screen}>
        <View style={styles.content}>
          <PageHeading onBack={leave} variant="frame" />
          <OfflineBanner
            icon="wifi-off"
            iconSize={20}
            message={TASK_NEEDS_INTERNET_TEXTS.banner}
            style={taskOfflineBannerStyles.banner}
            textStyle={taskOfflineBannerStyles.text}
          />
          <TaskNeedsInternetCard isRetrying={isReading} onRetry={retry} />
        </View>
      </View>
    );
  }

  if (!isTaskShown) {
    return (
      <View style={styles.screen}>
        <View style={[styles.content, isFromTeam && styles.contentFromTeam]}>
          <PageHeading onBack={leave} variant="frame" />
          {renderState()}
        </View>
      </View>
    );
  }

  // Os dados da última leitura que falhou são antigos, mesmo com a rede de volta.
  const isOffline = !online || isWaitingServer;
  const isDone = task.status === TASK_STATUS.DONE;
  const actions = canUpdate ? detailActionsOf(task, userId) : null;
  const hasActionBar = Boolean(actions && (actions.canComplete || actions.canReopen));
  const hasSecondaryActions = Boolean(
    actions && (actions.canEdit || actions.canReturn || actions.canDelete),
  );
  const isBusy = isLoading || change.pendingStatus !== null;
  const editPath = `/tasks/${encodeURIComponent(task.id)}/edit`;
  const returnNote = returnNoteOf(task);
  const isTeam = isFromTeam || isOnlyManager;
  const statusProps = { task, userId, change, isOffline, isBusy: isLoading };

  function renderNotice() {
    if (isOffline) {
      return (
        <OfflineBanner
          icon="wifi-off"
          iconSize={20}
          message={offlineMessageOf(actions)}
          style={taskOfflineBannerStyles.banner}
          textStyle={taskOfflineBannerStyles.text}
        />
      );
    }
    if (isRefused) {
      return (
        <TaskNote
          accessibilityLiveRegion="polite"
          accessibilityRole="alert"
          message={TASK_CHANGE_MESSAGES[TASK_CHANGE_FAILURE.CHANGED]}
        />
      );
    }
    if (isOnlyManager) return <TaskNote icon="eye" isInfo message={TEXTS.onlyToSee} />;
    if (task.createdById !== userId && !isDone) {
      return <TaskNote icon="info" isInfo message={TEXTS.onlyCreatorEdits} />;
    }

    return null;
  }

  return (
    <View style={styles.screen}>
      <ScrollView
        contentContainerStyle={[styles.content, isTeam && styles.contentFromTeam]}
        showsVerticalScrollIndicator={false}
      >
        <PageHeading onBack={leave} variant="frame" />
        <View style={styles.statusRow}>
          {detailBadgesOf(task, { isTeam }).map((badge) => (
            <TaskStatusBadge badge={badge} key={badge} />
          ))}
          <Text numberOfLines={1} style={styles.box}>
            {boxLabelOf(task, userId, { isTeam })}
          </Text>
        </View>
        <View style={[styles.heading, isTeam && styles.headingFromTeam]}>
          <Text accessibilityRole="header" style={[styles.title, isDone && styles.titleDone]}>
            {task.title}
          </Text>
          {task.description ? <Text style={styles.description}>{task.description}</Text> : null}
        </View>
        {renderNotice()}
        {returnNote ? <TaskNote icon="reply" message={returnNote} /> : null}
        {actions ? <TaskStatusControl {...statusProps} /> : null}
        <TaskData isOutsideChat={isOutsideChat} task={task} userId={userId} />
      </ScrollView>
      {hasActionBar ? (
        <View onLayout={(event) => setActionBarHeight(event.nativeEvent.layout.height)}>
          <ActionBar>
            {actions.canAssign ? (
              <Button
                disabled={isOffline || isBusy}
                label={TEXTS.assign}
                onPress={() => router.push(`${editPath}?chooseAssignee=1`)}
                size={BUTTON_SIZES.LARGE}
                {...taskButtonStyles({ disabled: isOffline })}
              />
            ) : null}
            <TaskStatusAction {...statusProps} />
            {hasSecondaryActions ? (
              <View style={styles.secondaryActions}>
                {actions.canEdit ? (
                  <SecondaryAction
                    isBusy={isBusy}
                    isOffline={isOffline}
                    label={TEXTS.edit}
                    onPress={() => router.push(editPath)}
                  />
                ) : null}
                {actions.canReturn ? (
                  <SecondaryAction
                    isBusy={isBusy}
                    isOffline={isOffline}
                    label={TEXTS.returnTask}
                    onPress={() => setIsReturning(true)}
                  />
                ) : null}
                {actions.canDelete ? (
                  // PENDENTE (UX/UI): no lembrete concluído, que nenhum frame desenha,
                  // fica abaixo de Reabrir (FR-010).
                  <SecondaryAction
                    isBusy={isBusy}
                    isDanger
                    isOffline={isOffline}
                    label={TEXTS.remove}
                    onPress={() => setIsConfirmingRemoval(true)}
                  />
                ) : null}
              </View>
            ) : null}
          </ActionBar>
        </View>
      ) : null}
      {isReturning ? (
        <ReturnTaskSheet
          context={context}
          isOffline={isOffline}
          onClose={() => setIsReturning(false)}
          onOffline={markOffline}
          onRefused={(next) => {
            setIsReturning(false);
            showChanged(next, true);
          }}
          onReturned={() => {
            setIsReturning(false);
            const creatorName = task.createdBy?.name;
            leaveToList(creatorName ? TEXTS.returned(creatorName) : TEXTS.returnedWithoutName);
          }}
          onUnavailable={() => {
            setIsReturning(false);
            leaveUnavailable();
          }}
          task={task}
        />
      ) : null}
      <AppModal
        description={TEXTS.removeDescription}
        iconBackgroundColor={colors.tasks.overdueBackground}
        iconColor={colors.tasks.overdue}
        iconName="trash-can"
        iconSize={32}
        onRequestClose={() => setIsConfirmingRemoval(false)}
        primaryAction={{
          buttonStyle: BUTTON_STYLES.DANGER,
          label: TEXTS.removeConfirm,
          loadingLabel: TEXTS.removing,
          onPress: removeReminder,
        }}
        secondaryAction={{ label: TEXTS.cancel }}
        title={TEXTS.removeTitle}
        variant="frame"
        visible={isConfirmingRemoval}
      />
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
  // O "Voltar" dos frames TAR 38.13 e 38.14 já tem 13 em cima do texto: 11 + 13 dão os 24.
  contentFromTeam: { paddingTop: 11 },
  statusRow: { flexDirection: "row", alignItems: "center", gap: 8 },
  box: {
    ...fontVariants.inter.medium,
    flexShrink: 1,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  heading: { gap: 6 },
  headingFromTeam: { gap: 16 },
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
  secondaryActions: { flexDirection: "row", gap: 12 },
  secondaryAction: { flex: 1 },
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
  // Prazo atrasado em SemiBold vermelho (TAR 36.21).
  dataValueOverdue: { ...fontVariants.inter.semiBold, color: colors.tasks.overdue },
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
