import { useLocalSearchParams } from "expo-router";
import { useCallback, useEffect, useRef, useState } from "react";
import { StyleSheet, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import InlineNotice from "@/components/ui/InlineNotice";
import PageHeading from "@/components/ui/PageHeading";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import { ActionBar, OfflineBanner } from "@/features/chat/components/ChatParts";
import AssigneePicker from "@/features/tasks/components/AssigneePicker";
import TaskFormFields, {
  TASK_FORM_ERROR_MESSAGES,
} from "@/features/tasks/components/TaskFormFields";
import {
  TASK_CHANGE_FAILURE,
  taskActionsOf,
  taskChangeFailureOf,
} from "@/features/tasks/task-actions-model";
import { taskButtonStyles } from "@/features/tasks/task-button-styles";
import {
  buildTaskChanges,
  createEditTaskForm,
  fieldErrorOf,
  isUnassigned,
  newDueNoticeNameOf,
  validateTaskForm,
} from "@/features/tasks/task-form-model";
import { markTaskRefused } from "@/features/tasks/task-refusal";
import useConnection from "@/features/tasks/useConnection";
import useLeaveOnce from "@/features/tasks/useLeaveOnce";
import useTask from "@/features/tasks/useTask";
import useServiceContext from "@/features/users/useServiceContext";
import useAuth from "@/hooks/useAuth";
import { useHardwareBackAction } from "@/hooks/useBackTo";
import { usePermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { updateTask } from "@/services/tasks/tasks-service";
import { colors } from "@/theme";

// Textos dos frames TAR 36.17 a 36.20. Os marcados com PENDENTE não estão nos
// frames e ficam para a UX/UI confirmar (conferência da T052).
const TEXTS = Object.freeze({
  title: "Editar tarefa",
  reminderTitle: "Editar lembrete",
  subtitle: "As mudanças ficam no histórico da tarefa.",
  reminderBecomesTask: (name) =>
    `Ao salvar, sai de Lembretes e vai para Enviadas. ${name} passa a ver.`,
  newDueNotice: (name) => `${name} vai ser avisado do novo prazo.`,
  submit: "Salvar alterações",
  submitting: "Salvando…",
  cancel: "Cancelar",
  retry: "Tentar novamente",
  loading: "Carregando a tarefa…",
  // PENDENTE (UX/UI): os textos abaixo seguem os da criação (TAR 35.04, 35.08 e
  // 35.09) e os da lista (TAR 36.08).
  pastDue: "Esse prazo já passou. A tarefa vai ficar atrasada.",
  offline: "Sem internet. Você pode continuar preenchendo. Salvar volta quando a internet voltar.",
  serverError: "Não foi possível salvar as alterações. O que você preencheu continua aqui.",
  errorTitle: "Não foi possível carregar a tarefa",
  errorDescription: "Confira sua internet e tente novamente.",
});

const SELF_INITIALS_FALLBACK = "Eu";

/**
 * O formulário, com a tarefa como ela foi lida ao abrir: o que mudou e a versão
 * enviada saem dela.
 */
function EditTaskForm({ task, context, leave, canLeave, startsChoosingAssignee }) {
  const { user } = useAuth();
  const connection = useConnection();
  const [form, setForm] = useState(() => createEditTaskForm(task));
  const [errors, setErrors] = useState({});
  const [hasServerError, setHasServerError] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isPickerOpen, setIsPickerOpen] = useState(startsChoosingAssignee);
  // O estado do React só muda no próximo render: a trava do toque duplo é síncrona.
  const submittingRef = useRef(false);

  const isOffline = !connection.online;
  const newDueNoticeName = newDueNoticeNameOf(task, form);
  // Só quem criou chega aqui.
  const selfName =
    user?.name || user?.fullName || task.createdBy?.name || SELF_INITIALS_FALLBACK;

  const goBack = useCallback(() => {
    if (isPickerOpen) setIsPickerOpen(false);
    // Durante o envio, sair não desfaz a mudança: espera a resposta.
    else if (!submittingRef.current) leave();
  }, [isPickerOpen, leave]);
  useHardwareBackAction(goBack);

  function update(field, value) {
    setForm((current) => ({
      ...current,
      [field]: value,
      // Sem data, a hora fica indisponível e não vale: sai junto.
      ...(field === "dueDate" && !value ? { dueTime: "" } : {}),
    }));
    if (errors[field]) setErrors((current) => ({ ...current, [field]: undefined }));
  }

  async function submit() {
    if (submittingRef.current || isOffline) return;

    const formErrors = validateTaskForm(form);
    setErrors(formErrors);
    if (Object.keys(formErrors).length > 0) return;

    const changes = buildTaskChanges(task, form);
    if (Object.keys(changes).length === 0) {
      leave();
      return;
    }

    submittingRef.current = true;
    setIsSubmitting(true);
    setHasServerError(false);

    try {
      await updateTask(task.id, changes, task.version, context);
      leave();
    } catch (caught) {
      submittingRef.current = false;
      setIsSubmitting(false);
      handleFailure(caught);
    }
  }

  function handleFailure(caught) {
    switch (taskChangeFailureOf(caught)) {
      case TASK_CHANGE_FAILURE.CHANGED:
        // Quem já saiu não volta mais uma tela, nem deixa o aviso para depois.
        if (canLeave()) markTaskRefused(task.id);
        leave();
        return;
      case TASK_CHANGE_FAILURE.UNAVAILABLE:
        // O detalhe consulta a tarefa de novo, avisa e volta para a lista.
        leave();
        return;
      case TASK_CHANGE_FAILURE.OFFLINE:
        connection.markOffline();
        return;
      case TASK_CHANGE_FAILURE.SESSION_ENDED:
        // O app já foi para o login.
        return;
      case TASK_CHANGE_FAILURE.VALIDATION: {
        const fieldError = fieldErrorOf(caught);
        if (fieldError?.field === "assigneeId") {
          // O colega saiu da propriedade ou foi inativado: escolher de novo.
          setErrors({ assignee: fieldError.error });
          setIsPickerOpen(true);
          return;
        }
        if (fieldError) {
          setErrors({ [fieldError.field]: fieldError.error });
          return;
        }
        setHasServerError(true);
        return;
      }
      default:
        setHasServerError(true);
    }
  }

  if (isPickerOpen) {
    return (
      <AssigneePicker
        context={context}
        hasNoSelection={isUnassigned(form.assignee)}
        notice={TASK_FORM_ERROR_MESSAGES[errors.assignee]}
        onBack={goBack}
        onSelect={(option) => {
          update("assignee", option);
          setIsPickerOpen(false);
        }}
        selectedId={form.assignee?.id ?? null}
        selfName={selfName}
      />
    );
  }

  return (
    <>
      <KeyboardAwareScrollView
        contentContainerStyle={styles.content}
        keyboardShouldPersistTaps="handled"
        showsVerticalScrollIndicator={false}
      >
        <PageHeading
          onBack={goBack}
          subtitle={TEXTS.subtitle}
          title={task.reminder ? TEXTS.reminderTitle : TEXTS.title}
          variant="frame"
        />
        {isOffline ? <OfflineBanner message={TEXTS.offline} /> : null}
        {hasServerError ? (
          <View style={styles.serverError}>
            <InlineNotice message={TEXTS.serverError} />
            <Button
              buttonStyle={BUTTON_STYLES.CLEAR}
              label={TEXTS.retry}
              onPress={submit}
              size={BUTTON_SIZES.SMALL}
              style={styles.retry}
            />
          </View>
        ) : null}
        <TaskFormFields
          assigneeWarning={
            task.reminder && form.assignee
              ? TEXTS.reminderBecomesTask(form.assignee.name)
              : undefined
          }
          errors={errors}
          form={form}
          isEditing
          isSubmitting={isSubmitting}
          newDueNotice={newDueNoticeName ? TEXTS.newDueNotice(newDueNoticeName) : undefined}
          onChange={update}
          onChangeAssignee={() => setIsPickerOpen(true)}
          pastDueText={TEXTS.pastDue}
          selfName={selfName}
        />
      </KeyboardAwareScrollView>
      <ActionBar
        action={{
          disabled: isOffline || isSubmitting,
          label: isSubmitting ? TEXTS.submitting : TEXTS.submit,
          onPress: submit,
          ...taskButtonStyles({ disabled: isOffline || isSubmitting }),
        }}
        secondaryAction={{ disabled: isSubmitting, label: TEXTS.cancel, onPress: goBack }}
      />
    </>
  );
}

/**
 * Editar a tarefa ou o lembrete (SPEC-036, história 3; frames TAR 36.17 a 36.20):
 * título, descrição, prazo e responsável, só para quem criou e enquanto não está
 * concluída. Quem não pode editar volta para o detalhe. Com `chooseAssignee` na rota,
 * abre já na escolha do responsável, como "Atribuir a outra pessoa" pede (TAR 36.24).
 *
 * A tarefa é lida uma vez por abertura, e o formulário fica com ela até sair: com uma
 * tarefa mais nova, ele mandaria os valores antigos com a versão nova e apagaria a
 * mudança de outra pessoa.
 *
 * O `PATCH` leva só o que mudou, com a versão lida ao abrir. Depois de salvar, a
 * tela volta ao detalhe, que consulta a tarefa de novo (D18). Se ela mudou nesse
 * meio-tempo, a volta é com o aviso do TAR 36.15 (D4). Nas demais falhas e sem
 * conexão, o que foi preenchido continua no formulário.
 */
export default function EditTaskScreen() {
  const { id, chooseAssignee } = useLocalSearchParams();
  const permissions = usePermissionsState();
  const context = useServiceContext();
  const { leave, canLeave } = useLeaveOnce(`/tasks/${encodeURIComponent(id)}`);
  // A tarefa como foi lida ao abrir o formulário.
  const [openedTask, setOpenedTask] = useState(null);
  const isOpen = openedTask !== null;
  const canLoad = !permissions.isLoading && !permissions.hasError;

  const handleLoadFailure = useCallback(
    (loadFailure) => {
      // O detalhe consulta a tarefa de novo, avisa e volta para a lista.
      if (loadFailure === TASK_CHANGE_FAILURE.UNAVAILABLE) leave();
    },
    [leave],
  );
  const { task, failure, load } = useTask({ taskId: id, context, onFailure: handleLoadFailure });

  useEffect(() => {
    if (canLoad && !isOpen) load();
  }, [canLoad, isOpen, load]);

  const canEdit =
    task !== null &&
    permissions.can(PERMISSIONS.TASKS_UPDATE) &&
    taskActionsOf(task, context.userId).canEdit;
  if (canEdit && !isOpen) setOpenedTask(task);
  // Com o formulário aberto, quem recusa é o servidor, ao salvar: a releitura das
  // permissões não tira a pessoa da tela com o texto digitado.
  const isRefused = canLoad && task !== null && !canEdit && !isOpen;

  useEffect(() => {
    if (isRefused) leave();
  }, [isRefused, leave]);

  const hasError =
    permissions.hasError || (failure !== null && failure !== TASK_CHANGE_FAILURE.UNAVAILABLE);

  return (
    <View style={styles.screen}>
      {isOpen ? (
        <EditTaskForm
          canLeave={canLeave}
          context={context}
          leave={leave}
          startsChoosingAssignee={Boolean(chooseAssignee)}
          task={openedTask}
        />
      ) : (
        <View style={styles.content}>
          <PageHeading onBack={leave} title={TEXTS.title} variant="frame" />
          {hasError ? (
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
          ) : (
            <SkeletonList count={3} label={TEXTS.loading} />
          )}
        </View>
      )}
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
  serverError: { gap: 4 },
  retry: { alignSelf: "flex-start" },
});
