import { router, useLocalSearchParams } from "expo-router";
import { useRef, useState } from "react";
import { StyleSheet, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import InlineNotice from "@/components/ui/InlineNotice";
import PageHeading from "@/components/ui/PageHeading";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import { ActionBar, OfflineBanner } from "@/features/chat/components/ChatParts";
import useTaskNotice from "@/features/chat/useTaskNotice";
import AssigneePicker from "@/features/tasks/components/AssigneePicker";
import TaskFormFields, {
  TASK_FORM_ERROR_MESSAGES,
} from "@/features/tasks/components/TaskFormFields";
import {
  buildTaskInput,
  chatSourceOf,
  createInitialTaskForm,
  fieldErrorOf,
  noticeConversationOf,
  TASK_FAILURE,
  taskFailureOf,
  validateTaskForm,
} from "@/features/tasks/task-form-model";
import { taskButtonStyles } from "@/features/tasks/task-button-styles";
import { showTaskNotice } from "@/features/tasks/task-notice";
import { taskOfflineBannerStyles } from "@/features/tasks/task-offline-banner-styles";
import { assignTargetOf } from "@/features/tasks/team/assign-target";
import useConnection from "@/features/tasks/useConnection";
import useServiceContext from "@/features/users/useServiceContext";
import useAuth from "@/hooks/useAuth";
import useBackTo from "@/hooks/useBackTo";
import { usePermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { createTask } from "@/services/tasks/tasks-service";
import { colors } from "@/theme";

// Textos dos frames TAR 35.01 a 35.09 e 35.21; os do colega, de 35.03 e 35.07. Os marcados com PENDENTE não estão
// nos frames e ficam para a UX/UI confirmar (conferência da T095).
const TEXTS = Object.freeze({
  title: "Nova tarefa",
  subtitle: "Anote algo para você ou peça a um colega.",
  // Frame 35.15: aberta a partir de uma mensagem do Chat.
  subtitleFromChat: "A partir de uma mensagem do Chat.",
  // Frame 38.15: aberta em "Atribuir tarefa", no Painel da equipe.
  subtitleFromTeam: (name) => `Para ${name}, da sua equipe.`,
  titleFromChatHint: "Começo da mensagem. Ajuste se quiser.",
  pastDue: "Esse prazo já passou. A tarefa vai ser criada como atrasada.",
  submit: "Criar lembrete",
  submitTask: "Criar tarefa",
  submitting: "Criando…",
  cancel: "Cancelar",
  offline: "Sem internet. Você pode continuar preenchendo. Criar volta quando a internet voltar.",
  serverError: "Não foi possível criar a tarefa. O que você preencheu continua aqui.",
  retry: "Tentar novamente",
  forbiddenTitle: "Você não pode criar tarefas",
  forbiddenDescription:
    "Você não tem permissão para criar tarefas. Fale com o administrador da propriedade.",
  back: "Voltar",
  // PENDENTE (UX/UI): o frame 35.07 mostra o aviso da tarefa enviada a um colega;
  // o do lembrete não está desenhado.
  created: "Lembrete criado.",
  sent: (name) => `Tarefa enviada para ${name}.`,
  // SPEC-030, história 5: aberta do Chat (CHAT 30.16 a 30.19).
  titleFromChat: "Criar tarefa",
  serverErrorFromChat: "Não foi possível criar a tarefa. O que você preencheu continua aqui. Tente novamente.",
  createdFromChat: (title) => `Tarefa “${title}” criada.`,
  viewTask: "Ver tarefa",
  forbiddenTitleFromChat: "Você não pode criar tarefas aqui",
  forbiddenDescriptionFromChat:
    "Você não tem permissão para criar tarefas nesta lista. Fale com o seu gestor.",
  understood: "Entendi",
});

const SELF_INITIALS_FALLBACK = "Eu";

/**
 * Criar tarefa (SPEC-035, história 1; frames TAR 35.01 a 35.09, 35.16, 35.20 e
 * 35.21) e atribuição a um colega (história 2; frames 35.03 e 35.10 a 35.14):
 * título, descrição, responsável e prazo com hora opcional. O responsável
 * começa como quem cria ("Eu (lembrete)"); "Trocar" abre a escolha de um
 * colega ativo da mesma propriedade. Se o servidor recusar o colega
 * (`assignee_not_eligible`, inativado ou transferido com o formulário aberto),
 * o resto do formulário fica, o aviso aparece no campo e a escolha reabre.
 *
 * A validação no campo só ajuda a preencher: o servidor confere de novo
 * (`VALIDATION_ERROR`). A chave do pedido é gerada ao abrir e mantida nas
 * novas tentativas, e o botão fica indisponível enquanto salva: o toque duplo
 * cria uma tarefa só (D8). Sem conexão, o formulário continua preenchível, e
 * criar fica indisponível até a conexão voltar.
 *
 * Sem `tasks.tasks.create`, a tela mostra o aviso de acesso negado; o 403 do
 * servidor mostra o mesmo aviso. No sucesso, o aviso flutuante e a volta para
 * a tela de onde a criação foi aberta (DEC-034 q2).
 *
 * Aberta a partir do Chat (história 3; frame 35.15), recebe na rota `text`,
 * `conversationId` e `messageId`: o título e a descrição vêm preenchidos com o
 * texto, que pode ser mudado, e a origem aparece abaixo da descrição e vai no
 * `source` de `createTask`. Salvar volta para a conversa; cancelar não cria
 * nada (cenários 3.1, 3.3, 3.4 e 3.8).
 *
 * Aberta em "Atribuir tarefa" no Painel da equipe (SPEC-038, cenário 3.1; frame 38.15),
 * recebe na rota `assigneeId` e começa com a pessoa como responsável. A rota leva só o
 * id: depois de recarregar a página, sem os dados da pessoa em memória, abre na escolha
 * do responsável.
 *
 * SPEC-030, história 5 (T079): aberta do Chat, pela ação na mensagem ou pelo
 * /tarefa (este só com `text` e `conversationId`, sem origem), o título é "Criar
 * tarefa" (CHAT 30.16). Depois de criar, pede o aviso "Fulano criou a tarefa X"
 * na conversa (`publishTaskNotice`), menos no lembrete, que só quem criou pode ver
 * (ADR-047, item 4), e mostra "Tarefa “X” criada." com "Ver tarefa" (CHAT 30.17). A falha mostra o aviso do CHAT 30.18, com "Tentar novamente" na
 * barra; o 403 mostra o pop-up do CHAT 30.19 sobre o formulário, e "Entendi"
 * volta para a conversa.
 */
export default function NewTaskScreen() {
  const { can, isLoading, hasError, reload } = usePermissionsState();
  const { user } = useAuth();
  const context = useServiceContext();
  const leave = useBackTo("/home");
  const connection = useConnection();
  // Aberta a partir do Chat (história 3; SPEC-030, história 5): o texto da
  // mensagem e a origem chegam como parâmetros da rota.
  const params = useLocalSearchParams();
  const isFromTeam = Boolean(params.assigneeId);
  const noticeConversationId = noticeConversationOf(params);
  const fromChat = Boolean(noticeConversationId);
  const publishNotice = useTaskNotice(context);
  const [form, setForm] = useState(() =>
    createInitialTaskForm(undefined, {
      text: Array.isArray(params.text) ? params.text[0] : params.text,
      source: chatSourceOf(params),
      assignee: assignTargetOf(params.assigneeId),
    }),
  );
  const [errors, setErrors] = useState({});
  const [hasServerError, setHasServerError] = useState(false);
  const [isForbidden, setIsForbidden] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isPickerOpen, setIsPickerOpen] = useState(isFromTeam && form.assignee === null);
  // O estado do React só muda no próximo render: a trava do toque duplo é síncrona.
  const submittingRef = useRef(false);

  const isOffline = !connection.online;
  // Trocado o responsável, "da sua equipe" pode não valer para o novo.
  const isForTeamMember = isFromTeam && form.assignee?.id === params.assigneeId;
  // A sessão não traz o nome: sem ele, as iniciais do avatar saem de "Eu", e não do
  // rótulo "Eu (lembrete)", que daria "E(".
  const selfName = user?.name || user?.fullName || SELF_INITIALS_FALLBACK;

  function update(field, value) {
    setForm((current) => ({ ...current, [field]: value }));
    if (errors[field]) setErrors((current) => ({ ...current, [field]: undefined }));
  }

  async function submit() {
    if (submittingRef.current || isOffline) return;

    const formErrors = validateTaskForm(form);
    setErrors(formErrors);
    if (Object.keys(formErrors).length > 0) return;

    submittingRef.current = true;
    setIsSubmitting(true);
    setHasServerError(false);

    try {
      const created = await createTask(buildTaskInput(form), form.idempotencyKey, context);
      if (fromChat) {
        // A tarefa já existe: o aviso na conversa não segura a volta (useTaskNotice).
        if (!created?.reminder) publishNotice(noticeConversationId, created?.id);
        const taskId = created?.id;
        showTaskNotice(TEXTS.createdFromChat(created?.title ?? form.title.trim()), {
          action: taskId
            ? { label: TEXTS.viewTask, onPress: () => router.push(`/tasks/${encodeURIComponent(taskId)}`) }
            : undefined,
        });
      } else {
        showTaskNotice(form.assignee ? TEXTS.sent(form.assignee.name) : TEXTS.created);
      }
      leave();
    } catch (caught) {
      submittingRef.current = false;
      setIsSubmitting(false);
      handleFailure(caught);
    }
  }

  function handleFailure(caught) {
    switch (taskFailureOf(caught)) {
      case TASK_FAILURE.OFFLINE:
        connection.markOffline();
        return;
      case TASK_FAILURE.FORBIDDEN:
        setIsForbidden(true);
        return;
      case TASK_FAILURE.SESSION_ENDED:
        // O app já foi para o login.
        return;
      case TASK_FAILURE.VALIDATION: {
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

  // Do Chat, o 403 aparece no pop-up sobre o formulário (CHAT 30.19).
  if (isLoading || hasError || (isForbidden && !fromChat) || !can(PERMISSIONS.TASKS_CREATE)) {
    return (
      <View style={styles.screen}>
        <View style={styles.content}>
          <PageHeading onBack={leave} title={fromChat ? TEXTS.titleFromChat : TEXTS.title} />
          {isLoading ? (
            <SkeletonList count={3} label="Carregando" />
          ) : hasError ? (
            <StateCard
              action={{ label: TEXTS.retry, onPress: reload }}
              description="Verifique sua conexão e tente novamente."
              icon="alert-circle"
              title="Não foi possível abrir a criação"
              tone={STATE_CARD_TONES.WARNING}
            />
          ) : (
            <StateCard
              action={{ label: TEXTS.back, onPress: leave }}
              description={TEXTS.forbiddenDescription}
              icon="lock"
              title={TEXTS.forbiddenTitle}
            />
          )}
        </View>
      </View>
    );
  }

  let subtitle = TEXTS.subtitle;
  if (form.source) subtitle = TEXTS.subtitleFromChat;
  else if (isForTeamMember) subtitle = TEXTS.subtitleFromTeam(form.assignee.name);

  if (isPickerOpen) {
    return (
      <View style={styles.screen}>
        <AssigneePicker
          context={context}
          notice={TASK_FORM_ERROR_MESSAGES[errors.assignee]}
          onBack={() => setIsPickerOpen(false)}
          onSelect={(option) => {
            update("assignee", option);
            setIsPickerOpen(false);
          }}
          selectedId={form.assignee?.id ?? null}
          selfName={selfName}
        />
      </View>
    );
  }

  return (
    <View style={styles.screen}>
      <KeyboardAwareScrollView
        contentContainerStyle={[styles.content, isFromTeam && styles.contentFromTeam]}
        keyboardShouldPersistTaps="handled"
        showsVerticalScrollIndicator={false}
      >
        <PageHeading
          onBack={leave}
          subtitle={subtitle}
          title={fromChat ? TEXTS.titleFromChat : TEXTS.title}
          variant={isFromTeam ? "frame" : "default"}
        />
        {isOffline ? (
          <OfflineBanner
            message={TEXTS.offline}
            {...(isFromTeam && {
              icon: "wifi-off",
              iconSize: 20,
              style: taskOfflineBannerStyles.banner,
              textStyle: taskOfflineBannerStyles.text,
            })}
          />
        ) : null}
        {hasServerError && fromChat ? (
          <InlineNotice message={TEXTS.serverErrorFromChat} />
        ) : hasServerError ? (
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
          errors={errors}
          form={form}
          isFromTeam={isFromTeam}
          isSubmitting={isSubmitting}
          onChange={update}
          onChangeAssignee={() => setIsPickerOpen(true)}
          pastDueText={TEXTS.pastDue}
          selfName={selfName}
          titleHint={form.source ? TEXTS.titleFromChatHint : undefined}
        />
      </KeyboardAwareScrollView>
      <ActionBar
        action={{
          disabled: isOffline,
          // CHAT 30.18: depois da falha, a barra tenta de novo.
          label:
            fromChat && hasServerError
              ? TEXTS.retry
              : form.assignee
                ? TEXTS.submitTask
                : TEXTS.submit,
          loading: isSubmitting,
          loadingLabel: TEXTS.submitting,
          onPress: submit,
          ...(isFromTeam && taskButtonStyles({ disabled: isOffline })),
        }}
        secondaryAction={{
          disabled: isSubmitting,
          label: TEXTS.cancel,
          onPress: leave,
          ...(isFromTeam && taskButtonStyles({ buttonStyle: BUTTON_STYLES.CLEAR })),
        }}
      />
      <AppModal
        description={TEXTS.forbiddenDescriptionFromChat}
        iconBackgroundColor={colors.palette.grey[100]}
        iconColor={colors.palette.grey[900]}
        iconName="lock"
        iconSize={32}
        onRequestClose={leave}
        primaryAction={{ label: TEXTS.understood }}
        title={TEXTS.forbiddenTitleFromChat}
        variant="frame"
        visible={fromChat && isForbidden}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  content: {
    paddingBottom: 24,
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 16,
    gap: 16,
  },
  // O "Voltar" do frame já tem 13 em cima do texto: 11 + 13 dão os 24.
  contentFromTeam: { paddingTop: 11 },
  serverError: { gap: 4 },
  retry: { alignSelf: "flex-start" },
});
