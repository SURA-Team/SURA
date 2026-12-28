import { Pressable, StyleSheet, Text, useWindowDimensions, View } from "react-native";
import Avatar from "@/components/ui/Avatar";
import DateField, { CALENDAR_SIDES, pairedFieldStyle } from "@/components/ui/DateField";
import FieldError from "@/components/ui/FieldError";
import Icon from "@/components/ui/Icon";
import TextField, {
  FIELD_APPEARANCES,
  frameFieldStyles,
} from "@/components/ui/TextField";
import TaskSourceLink from "@/features/tasks/components/TaskSourceLink";
import { PERSON_NAME_UNAVAILABLE } from "@/features/tasks/task-detail-model";
import {
  isPastDue,
  isUnassigned,
  maskDate,
  maskTime,
  singleLineTitle,
  TASK_DESCRIPTION_MAX_LENGTH,
  TASK_FORM_ERRORS,
  TASK_TITLE_MAX_LENGTH,
} from "@/features/tasks/task-form-model";
import { colors, fontVariants, typography } from "@/theme";

// Textos dos frames TAR 35.01 a 35.05 e 36.17 a 36.20.
const TEXTS = Object.freeze({
  titlePlaceholder: "Ex.: Conferir o estoque de xampu e sabonete",
  titlePlaceholderFromTeam: "Ex.: Trocar as cortinas do 305",
  descriptionPlaceholder: "Ex.: A lâmpada do banheiro queimou",
  self: "Eu (lembrete)",
  selfDetail: "Só você vê",
  selfHint: "Sem escolher um colega, vira um lembrete só seu.",
  unassigned: "Sem responsável",
  change: "Trocar",
  sharedHint: (name) => `Só você e ${name} veem esta tarefa.`,
  datePlaceholder: "Sem prazo",
  timePlaceholder: "Hora",
  dueHint: "Sem hora, o prazo vence no fim do dia.",
  optional: "Opcional",
});

// "00:00" em letra 16.
const TIME_TEXT_WIDTH = 46;

export const TASK_FORM_ERROR_MESSAGES = Object.freeze({
  [TASK_FORM_ERRORS.TITLE_REQUIRED]: "Digite um título para a tarefa.",
  // PENDENTE (UX/UI): as mensagens abaixo não estão nos frames.
  [TASK_FORM_ERRORS.TITLE_INVALID]: `Use um título de até ${TASK_TITLE_MAX_LENGTH} caracteres.`,
  [TASK_FORM_ERRORS.DESCRIPTION_INVALID]: `Use uma descrição de até ${TASK_DESCRIPTION_MAX_LENGTH} caracteres.`,
  [TASK_FORM_ERRORS.DATE_INVALID]: "Data inválida. Use DD/MM/AAAA.",
  [TASK_FORM_ERRORS.TIME_INVALID]: "Hora inválida. Use HH:MM.",
  [TASK_FORM_ERRORS.TIME_WITHOUT_DATE]: "Informe a data do prazo para usar a hora.",
  [TASK_FORM_ERRORS.ASSIGNEE_NOT_ELIGIBLE]:
    "Essa pessoa não pode mais receber a tarefa. Escolha outro colega.",
});

/** Com `isFrame`, o aviso do lembrete que vira tarefa: 13/19 em #7A4A00 (TAR 36.20). */
function WarningText({ message, icon = "alert-triangle", isFrame = false }) {
  const color = isFrame ? colors.tasks.returnedText : colors.status.warningText;

  return (
    <View accessibilityLiveRegion="polite" style={[styles.warning, isFrame && styles.warningFrame]}>
      <Icon color={color} name={icon} size={16} />
      <Text style={[styles.warningText, isFrame && styles.warningTextFrame]}>{message}</Text>
    </View>
  );
}

/**
 * Campos da tarefa, na criação (SPEC-035) e na edição (SPEC-036, D21): título,
 * descrição, origem, responsável e prazo com hora opcional, com as mensagens de
 * erro de cada campo. As duas têm a mesma aparência (TAR 35.01, 35.03 e 36.17 a
 * 36.20): campos `frame`, "Opcional", ícones do prazo, avatar colorido e campos
 * cinza ao salvar.
 *
 * @param {object} form estado de `task-form-model`.
 * @param {object} errors erro de cada campo, de `TASK_FORM_ERRORS`.
 * @param {(field: string, value: string) => void} onChange
 * @param {() => void} onChangeAssignee abre a escolha do responsável.
 * @param {string} selfName nome de quem está usando, para as iniciais.
 * @param {string} [titleHint] dica abaixo do título.
 * @param {string} [pastDueText] aviso do prazo que já passou; sem ele, não aparece.
 * @param {string} [newDueNotice] quem vai ser avisado do novo prazo, no lugar da dica do
 * prazo (TAR 36.17); com o prazo que já passou, vem abaixo do aviso dele.
 * @param {string} [assigneeWarning] aviso no lugar da dica do responsável (TAR 36.20).
 * @param {boolean} [isFromTeam] criação pelo Painel da equipe (TAR 38.15): o exemplo
 * do título e a altura da descrição desse frame, e sem a dica do prazo sem hora.
 * @param {boolean} [isEditing] edição (TAR 36.17): a descrição mais baixa que a da
 * criação e o texto "Hora" mais claro.
 */
export default function TaskFormFields({
  form,
  errors,
  onChange,
  onChangeAssignee,
  selfName,
  titleHint,
  pastDueText,
  newDueNotice,
  assigneeWarning,
  isSubmitting = false,
  isFromTeam = false,
  isEditing = false,
}) {
  const { assignee } = form;
  const hasNoAssignee = isUnassigned(assignee);
  let assigneeName = TEXTS.self;
  if (hasNoAssignee) assigneeName = TEXTS.unassigned;
  else if (assignee) assigneeName = assignee.name ?? PERSON_NAME_UNAVAILABLE;
  const assigneeDetail = assignee
    ? (assignee.detail ?? assignee.jobTitleName)
    : TEXTS.selfDetail;
  const { fontScale } = useWindowDimensions();
  const dueError = errors.dueDate ?? errors.dueTime;
  let descriptionStyle = styles.descriptionCreating;
  if (isFromTeam) descriptionStyle = styles.descriptionFromTeam;
  else if (isEditing) descriptionStyle = undefined;

  function renderAssigneeHint() {
    if (errors.assignee) {
      return <FieldError message={TASK_FORM_ERROR_MESSAGES[errors.assignee]} />;
    }
    if (assigneeWarning) {
      return <WarningText icon="alert-triangle" isFrame message={assigneeWarning} />;
    }
    if (assignee && !assignee.name) return null;

    return (
      <Text style={frameFieldStyles.hintText}>
        {assignee ? TEXTS.sharedHint(assignee.name) : TEXTS.selfHint}
      </Text>
    );
  }

  function renderDueHint() {
    if (dueError) return null;
    const isPast = Boolean(pastDueText) && isPastDue(form);

    return (
      <>
        {isPast ? <WarningText message={pastDueText} /> : null}
        {newDueNotice ? (
          <Text accessibilityLiveRegion="polite" style={frameFieldStyles.hintText}>
            {newDueNotice}
          </Text>
        ) : isPast || isFromTeam ? null : (
          <Text style={frameFieldStyles.hintText}>{TEXTS.dueHint}</Text>
        )}
      </>
    );
  }

  return (
    <View style={styles.formCard}>
      <TextField
        appearance={FIELD_APPEARANCES.FRAME}
        autoCapitalize="sentences"
        disabled={isSubmitting}
        editable={!isSubmitting}
        error={TASK_FORM_ERROR_MESSAGES[errors.title]}
        highlightOnFocus
        hint={titleHint}
        label="TÍTULO"
        maxLength={TASK_TITLE_MAX_LENGTH}
        onChangeText={(value) => onChange("title", singleLineTitle(value))}
        placeholder={isFromTeam ? TEXTS.titlePlaceholderFromTeam : TEXTS.titlePlaceholder}
        value={form.title}
      />
      <TextField
        appearance={FIELD_APPEARANCES.FRAME}
        disabled={isSubmitting}
        editable={!isSubmitting}
        error={TASK_FORM_ERROR_MESSAGES[errors.description]}
        frameInputStyle={descriptionStyle}
        highlightOnFocus
        label="DESCRIÇÃO"
        labelAside={TEXTS.optional}
        maxLength={TASK_DESCRIPTION_MAX_LENGTH}
        multiline
        onChangeText={(value) => onChange("description", value)}
        placeholder={TEXTS.descriptionPlaceholder}
        value={form.description}
      />
      <TaskSourceLink source={form.source} />
      <View style={styles.field}>
        <Text style={frameFieldStyles.label}>RESPONSÁVEL</Text>
        <View
          accessibilityLabel={`Responsável: ${assigneeName}`}
          style={[
            styles.assignee,
            errors.assignee && styles.assigneeError,
            isSubmitting && styles.assigneeLocked,
          ]}
        >
          {hasNoAssignee ? null : (
            <Avatar
              colored
              name={assignee ? assignee.name : selfName}
              size={32}
              uri={assignee?.photoUrl}
            />
          )}
          <View accessible style={styles.assigneeTexts}>
            <Text numberOfLines={1} style={styles.assigneeName}>
              {assigneeName}
            </Text>
            {assigneeDetail ? (
              <Text
                numberOfLines={1}
                style={[styles.assigneeDetail, isSubmitting && styles.assigneeDetailLocked]}
              >
                {assigneeDetail}
              </Text>
            ) : null}
          </View>
          <Pressable
            accessibilityHint="Abre a escolha do responsável"
            accessibilityLabel={`${TEXTS.change} o responsável`}
            accessibilityRole="button"
            disabled={isSubmitting}
            // O texto tem 20 de altura: com 12 em cada lado, a área de toque dá 44.
            hitSlop={12}
            onPress={onChangeAssignee}
          >
            <Text style={styles.change}>{TEXTS.change}</Text>
          </Pressable>
        </View>
        {renderAssigneeHint()}
      </View>
      <View style={styles.field}>
        <View style={styles.dueRow}>
          <DateField
            accessibilityLabel="Data do prazo, DD/MM/AAAA"
            calendarLabel="Abrir o calendário do prazo"
            calendarSide={CALENDAR_SIDES.LEFT}
            disabled={isSubmitting}
            editable={!isSubmitting}
            error={TASK_FORM_ERROR_MESSAGES[errors.dueDate]}
            highlightOnFocus
            label="PRAZO"
            onChangeText={(value) => onChange("dueDate", maskDate(value))}
            placeholder={TEXTS.datePlaceholder}
            style={styles.dueDate}
            value={form.dueDate}
          />
          {/* Sem rótulo próprio no frame: o espaço mantém a hora alinhada à data. */}
          <TextField
            accessibilityLabel="Hora do prazo, HH:MM"
            appearance={FIELD_APPEARANCES.FRAME}
            // Acinzentada até haver data, como no frame 35.01 (revisão do PR #177).
            disabled={isSubmitting || !form.dueDate}
            editable={!isSubmitting}
            error={TASK_FORM_ERROR_MESSAGES[errors.dueTime]}
            highlightOnFocus
            icon="clock"
            keyboardType="number-pad"
            label=" "
            labelAside={TEXTS.optional}
            onChangeText={(value) => onChange("dueTime", maskTime(value))}
            placeholder={TEXTS.timePlaceholder}
            placeholderTextColor={colors.palette.grey[isEditing ? 500 : 600]}
            style={[pairedFieldStyle(TIME_TEXT_WIDTH, fontScale), styles.dueTime]}
            value={form.dueTime}
          />
        </View>
        {renderDueHint()}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  formCard: {
    gap: 16,
    padding: 16,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: colors.border.subtle,
    backgroundColor: colors.surface.default,
  },
  field: { gap: 6 },
  // A partir de 96 no TAR 35.01 e de duas linhas, em 72, no TAR 38.15. O `auto`
  // desfaz, na web, a altura fixa do campo.
  descriptionCreating: { height: "auto", minHeight: 96 },
  descriptionFromTeam: { height: "auto", minHeight: 72, paddingBottom: 11 },
  assignee: {
    minHeight: 70,
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    paddingHorizontal: 14,
    paddingVertical: 13,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 12,
    backgroundColor: colors.surface.default,
  },
  assigneeError: { borderColor: colors.wireframe.errorStrong },
  assigneeLocked: { backgroundColor: colors.palette.grey[100] },
  assigneeTexts: { flex: 1, minWidth: 0 },
  change: { ...typography.p, ...fontVariants.inter.semiBold, color: colors.brand.primary },
  assigneeName: {
    ...fontVariants.inter.medium,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  assigneeDetail: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  // Ao salvar, o cargo fica cinza 600, como o texto dos campos travados (TAR 36.19).
  assigneeDetailLocked: { color: colors.palette.grey[600] },
  // Data e hora lado a lado; em tela estreita ou com a letra grande do sistema, uma
  // embaixo da outra. A sobra da linha é repartida para dar os 186 e 128 do TAR 35.01.
  dueRow: { flexDirection: "row", flexWrap: "wrap", alignItems: "flex-start", gap: 10 },
  dueDate: { flexGrow: 33 },
  dueTime: { flexGrow: 24 },
  warning: { flexDirection: "row", gap: 6, alignItems: "flex-start" },
  warningFrame: { alignItems: "center" },
  warningText: {
    flex: 1,
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.status.warningText,
  },
  warningTextFrame: { fontSize: 13, lineHeight: 19, color: colors.tasks.returnedText },
});
