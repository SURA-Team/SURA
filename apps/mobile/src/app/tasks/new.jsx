import { useLocalSearchParams } from "expo-router";
import { useRef, useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import Avatar from "@/components/ui/Avatar";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import FieldError from "@/components/ui/FieldError";
import Icon from "@/components/ui/Icon";
import InlineNotice from "@/components/ui/InlineNotice";
import PageHeading from "@/components/ui/PageHeading";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import TextField, { fieldStyles } from "@/components/ui/TextField";
import { ActionBar, OfflineBanner } from "@/features/chat/components/ChatParts";
import AssigneePicker from "@/features/tasks/components/AssigneePicker";
import TaskSourceLink from "@/features/tasks/components/TaskSourceLink";
import {
  buildTaskInput,
  chatSourceOf,
  createInitialTaskForm,
  fieldErrorOf,
  isPastDue,
  maskDate,
  maskTime,
  singleLineTitle,
  TASK_DESCRIPTION_MAX_LENGTH,
  TASK_FAILURE,
  TASK_FORM_ERRORS,
  TASK_TITLE_MAX_LENGTH,
  taskFailureOf,
  validateTaskForm,
} from "@/features/tasks/task-form-model";
import { showTaskNotice } from "@/features/tasks/task-notice";
import useConnection from "@/features/tasks/useConnection";
import useServiceContext from "@/features/users/useServiceContext";
import useAuth from "@/hooks/useAuth";
import useBackTo from "@/hooks/useBackTo";
import { usePermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { createTask } from "@/services/tasks/tasks-service";
import { colors, fontVariants, typography } from "@/theme";

// Textos dos frames TAR 35.01 a 35.09 e 35.21; os do colega, de 35.03 e 35.07. Os marcados com PENDENTE não estão
// nos frames e ficam para a UX/UI confirmar (conferência da T095).
const TEXTS = Object.freeze({
  title: "Nova tarefa",
  subtitle: "Anote algo para você ou peça a um colega.",
  // Frame 35.15: aberta a partir de uma mensagem do Chat.
  subtitleFromChat: "A partir de uma mensagem do Chat.",
  titleFromChatHint: "Começo da mensagem. Ajuste se quiser.",
  titlePlaceholder: "Ex.: Conferir o estoque de xampu e sabonete",
  descriptionPlaceholder: "Ex.: A lâmpada do banheiro queimou",
  self: "Eu (lembrete)",
  selfDetail: "Só você vê",
  selfHint: "Sem escolher um colega, vira um lembrete só seu.",
  change: "Trocar",
  sharedHint: (name) => `Só você e ${name} veem esta tarefa.`,
  datePlaceholder: "Sem prazo",
  timePlaceholder: "Hora",
  dueHint: "Sem hora, o prazo vence no fim do dia.",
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
  // PENDENTE (UX/UI): o aviso do colega que não pode mais receber a tarefa não
  // está nos frames.
  notEligible: "Essa pessoa não pode mais receber a tarefa. Escolha outro colega.",
});

const SELF_INITIALS_FALLBACK = "Eu";

const ERROR_MESSAGES = Object.freeze({
  [TASK_FORM_ERRORS.TITLE_REQUIRED]: "Digite um título para a tarefa.",
  // PENDENTE (UX/UI): as mensagens abaixo não estão nos frames.
  [TASK_FORM_ERRORS.TITLE_INVALID]: `Use um título de até ${TASK_TITLE_MAX_LENGTH} caracteres.`,
  [TASK_FORM_ERRORS.DESCRIPTION_INVALID]: `Use uma descrição de até ${TASK_DESCRIPTION_MAX_LENGTH} caracteres.`,
  [TASK_FORM_ERRORS.DATE_INVALID]: "Data inválida. Use DD/MM/AAAA.",
  [TASK_FORM_ERRORS.TIME_INVALID]: "Hora inválida. Use HH:MM.",
  [TASK_FORM_ERRORS.TIME_WITHOUT_DATE]: "Informe a data do prazo para usar a hora.",
  [TASK_FORM_ERRORS.ASSIGNEE_NOT_ELIGIBLE]: TEXTS.notEligible,
});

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
  const [form, setForm] = useState(() =>
    createInitialTaskForm(undefined, {
      text: Array.isArray(params.text) ? params.text[0] : params.text,
      source: chatSourceOf(params),
    }),
  );
  const [errors, setErrors] = useState({});
  const [hasServerError, setHasServerError] = useState(false);
  const [isForbidden, setIsForbidden] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isPickerOpen, setIsPickerOpen] = useState(false);
  // O estado do React só muda no próximo render: a trava do toque duplo é síncrona.
  const submittingRef = useRef(false);

  const isOffline = !connection.online;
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
      await createTask(buildTaskInput(form), form.idempotencyKey, context);
      showTaskNotice(form.assignee ? TEXTS.sent(form.assignee.name) : TEXTS.created);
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

  if (isLoading || hasError || isForbidden || !can(PERMISSIONS.TASKS_CREATE)) {
    return (
      <View style={styles.screen}>
        <View style={styles.content}>
          <PageHeading onBack={leave} title={TEXTS.title} />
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

  if (isPickerOpen) {
    return (
      <View style={styles.screen}>
        <AssigneePicker
          context={context}
          notice={ERROR_MESSAGES[errors.assignee]}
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

  const dueError = errors.dueDate ?? errors.dueTime;
  const showPastDue = !dueError && isPastDue(form);
  const { assignee } = form;

  return (
    <View style={styles.screen}>
      <KeyboardAwareScrollView
        contentContainerStyle={styles.content}
        keyboardShouldPersistTaps="handled"
        showsVerticalScrollIndicator={false}
      >
        <PageHeading
          onBack={leave}
          subtitle={form.source ? TEXTS.subtitleFromChat : TEXTS.subtitle}
          title={TEXTS.title}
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
        <View style={styles.formCard}>
          <TextField
            autoCapitalize="sentences"
            editable={!isSubmitting}
            error={ERROR_MESSAGES[errors.title]}
            hint={form.source ? TEXTS.titleFromChatHint : undefined}
            label="TÍTULO"
            maxLength={TASK_TITLE_MAX_LENGTH}
            onChangeText={(value) => update("title", singleLineTitle(value))}
            placeholder={TEXTS.titlePlaceholder}
            value={form.title}
          />
          <TextField
            editable={!isSubmitting}
            error={ERROR_MESSAGES[errors.description]}
            label="DESCRIÇÃO"
            maxLength={TASK_DESCRIPTION_MAX_LENGTH}
            multiline
            onChangeText={(value) => update("description", value)}
            placeholder={TEXTS.descriptionPlaceholder}
            value={form.description}
          />
          <TaskSourceLink source={form.source} />
          <View style={styles.field}>
            <Text style={fieldStyles.label}>RESPONSÁVEL</Text>
            <View
              accessibilityLabel={`Responsável: ${assignee ? assignee.name : TEXTS.self}`}
              style={[styles.assignee, errors.assignee && styles.assigneeError]}
            >
              <Avatar
                name={assignee ? assignee.name : selfName}
                size={32}
                uri={assignee?.photoUrl}
              />
              <View accessible style={styles.assigneeTexts}>
                <Text numberOfLines={1} style={styles.assigneeName}>
                  {assignee ? assignee.name : TEXTS.self}
                </Text>
                {assignee && !assignee.jobTitleName ? null : (
                  <Text numberOfLines={1} style={styles.assigneeDetail}>
                    {assignee ? assignee.jobTitleName : TEXTS.selfDetail}
                  </Text>
                )}
              </View>
              <Pressable
                accessibilityHint="Abre a escolha do responsável"
                accessibilityLabel={`${TEXTS.change} o responsável`}
                accessibilityRole="button"
                disabled={isSubmitting}
                hitSlop={10}
                onPress={() => setIsPickerOpen(true)}
              >
                <Text style={styles.change}>{TEXTS.change}</Text>
              </Pressable>
            </View>
            {errors.assignee ? (
              <FieldError message={ERROR_MESSAGES[errors.assignee]} />
            ) : (
              <Text style={fieldStyles.hintText}>
                {assignee ? TEXTS.sharedHint(assignee.name) : TEXTS.selfHint}
              </Text>
            )}
          </View>
          <View style={styles.field}>
            <View style={styles.dueRow}>
              <TextField
                accessibilityLabel="Data do prazo, DD/MM/AAAA"
                editable={!isSubmitting}
                error={ERROR_MESSAGES[errors.dueDate]}
                keyboardType="number-pad"
                label="PRAZO"
                onChangeText={(value) => update("dueDate", maskDate(value))}
                placeholder={TEXTS.datePlaceholder}
                style={styles.dueDate}
                value={form.dueDate}
              />
              {/* Sem rótulo próprio no frame: o espaço mantém a hora alinhada à data. */}
              <TextField
                accessibilityLabel="Hora do prazo, HH:MM"
                // Acinzentada até haver data, como no frame 35.01 (revisão do PR #177).
                disabled={!form.dueDate}
                editable={!isSubmitting}
                error={ERROR_MESSAGES[errors.dueTime]}
                keyboardType="number-pad"
                label=" "
                onChangeText={(value) => update("dueTime", maskTime(value))}
                placeholder={TEXTS.timePlaceholder}
                style={styles.dueTime}
                value={form.dueTime}
              />
            </View>
            {dueError ? null : showPastDue ? (
              <View accessibilityLiveRegion="polite" style={styles.pastDue}>
                <Icon color={colors.status.warningText} name="alert" size={16} />
                <Text style={styles.pastDueText}>{TEXTS.pastDue}</Text>
              </View>
            ) : (
              <Text style={fieldStyles.hintText}>{TEXTS.dueHint}</Text>
            )}
          </View>
        </View>
      </KeyboardAwareScrollView>
      <ActionBar
        action={{
          disabled: isOffline,
          label: assignee ? TEXTS.submitTask : TEXTS.submit,
          loading: isSubmitting,
          loadingLabel: TEXTS.submitting,
          onPress: submit,
        }}
        secondaryAction={{ disabled: isSubmitting, label: TEXTS.cancel, onPress: leave }}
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
  formCard: {
    gap: 16,
    padding: 16,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: colors.border.subtle,
    backgroundColor: colors.surface.default,
  },
  field: { gap: 6 },
  assignee: {
    minHeight: 64,
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    paddingHorizontal: 13,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 8,
    backgroundColor: colors.surface.default,
  },
  assigneeError: { borderColor: colors.wireframe.errorStrong },
  assigneeTexts: { flex: 1, minWidth: 0 },
  change: { ...typography.small, ...fontVariants.inter.semiBold, color: colors.brand.primary },
  assigneeName: { ...typography.p, ...fontVariants.inter.semiBold, color: colors.text.primary },
  assigneeDetail: { ...typography.small, ...fontVariants.inter.regular, color: colors.text.muted },
  dueRow: { flexDirection: "row", alignItems: "flex-start", gap: 10 },
  dueDate: { flex: 186 },
  dueTime: { flex: 128 },
  pastDue: { flexDirection: "row", gap: 6, alignItems: "flex-start" },
  pastDueText: {
    flex: 1,
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.status.warningText,
  },
  serverError: { gap: 4 },
  retry: { alignSelf: "flex-start" },
});
