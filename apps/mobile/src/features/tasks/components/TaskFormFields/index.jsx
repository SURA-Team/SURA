import { Pressable, StyleSheet, Text, View } from "react-native";
import Avatar from "@/components/ui/Avatar";
import FieldError from "@/components/ui/FieldError";
import Icon from "@/components/ui/Icon";
import TextField, {
  FIELD_APPEARANCES,
  fieldStyles,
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
 * erro de cada campo.
 *
 * @param {object} form estado de `task-form-model`.
 * @param {object} errors erro de cada campo, de `TASK_FORM_ERRORS`.
 * @param {(field: string, value: string) => void} onChange
 * @param {() => void} onChangeAssignee abre a escolha do responsável.
 * @param {string} selfName nome de quem está usando, para as iniciais.
 * @param {string} [titleHint] dica abaixo do título.
 * @param {string} [pastDueText] aviso do prazo que já passou; sem ele, não aparece.
 * @param {string} [assigneeWarning] aviso no lugar da dica do responsável (TAR 36.20).
 * @param {boolean} [isFromTeam] criação pelo Painel da equipe (TAR 38.15): a aparência
 * da edição, com o exemplo do título, as alturas e a cor da hora desse frame, e sem a
 * dica do prazo sem hora.
 * @param {boolean} [isEditing] segue os frames da edição (TAR 36.17 a 36.20):
 * os campos na aparência `frame`, "Opcional", os ícones do prazo, a caixa do
 * responsável, o avatar colorido e os campos cinza ao salvar. A criação fica como
 * a SPEC-035 a entregou.
 */
export default function TaskFormFields({
  form,
  errors,
  onChange,
  onChangeAssignee,
  selfName,
  titleHint,
  pastDueText,
  assigneeWarning,
  isSubmitting = false,
  isFromTeam = false,
  isEditing = isFromTeam,
}) {
  const { assignee } = form;
  const hasNoAssignee = isUnassigned(assignee);
  let assigneeName = TEXTS.self;
  if (hasNoAssignee) assigneeName = TEXTS.unassigned;
  else if (assignee) assigneeName = assignee.name ?? PERSON_NAME_UNAVAILABLE;
  const assigneeDetail = assignee
    ? (assignee.detail ?? assignee.jobTitleName)
    : TEXTS.selfDetail;
  const isLocked = isEditing && isSubmitting;
  const dueError = errors.dueDate ?? errors.dueTime;
  // Edição (TAR 36.17 a 36.19): campos, rótulos e dicas da aparência `frame`. O
  // "Opcional" vai no `labelAside`, que recebe o estilo do frame.
  const appearance = isEditing ? FIELD_APPEARANCES.FRAME : FIELD_APPEARANCES.DEFAULT;
  const optionalAside = isEditing ? TEXTS.optional : undefined;
  const hintStyle = [fieldStyles.hintText, isEditing && frameFieldStyles.hintText];

  function renderAssigneeHint() {
    if (errors.assignee) {
      return <FieldError message={TASK_FORM_ERROR_MESSAGES[errors.assignee]} />;
    }
    if (assigneeWarning) {
      return <WarningText icon="alert-triangle" isFrame={isEditing} message={assigneeWarning} />;
    }
    if (assignee && !assignee.name) return null;

    return (
      <Text style={hintStyle}>{assignee ? TEXTS.sharedHint(assignee.name) : TEXTS.selfHint}</Text>
    );
  }

  return (
    <View style={styles.formCard}>
      <TextField
        appearance={appearance}
        autoCapitalize="sentences"
        disabled={isLocked}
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
        appearance={appearance}
        disabled={isLocked}
        editable={!isSubmitting}
        error={TASK_FORM_ERROR_MESSAGES[errors.description]}
        frameInputStyle={isFromTeam ? styles.descriptionFromTeam : undefined}
        highlightOnFocus
        label="DESCRIÇÃO"
        labelAside={optionalAside}
        maxLength={TASK_DESCRIPTION_MAX_LENGTH}
        multiline
        onChangeText={(value) => onChange("description", value)}
        placeholder={TEXTS.descriptionPlaceholder}
        value={form.description}
      />
      <TaskSourceLink source={form.source} />
      <View style={styles.field}>
        <Text style={[fieldStyles.label, isEditing && frameFieldStyles.label]}>RESPONSÁVEL</Text>
        <View
          accessibilityLabel={`Responsável: ${assigneeName}`}
          style={[
            styles.assignee,
            isEditing && styles.assigneeFrame,
            isFromTeam && styles.assigneeFromTeam,
            errors.assignee && styles.assigneeError,
            isLocked && styles.assigneeLocked,
          ]}
        >
          {hasNoAssignee ? null : (
            <Avatar
              colored={isEditing}
              name={assignee ? assignee.name : selfName}
              size={32}
              uri={assignee?.photoUrl}
            />
          )}
          <View accessible style={styles.assigneeTexts}>
            <Text numberOfLines={1} style={[styles.assigneeName, isEditing && styles.assigneeNameFrame]}>
              {assigneeName}
            </Text>
            {assigneeDetail ? (
              <Text
                numberOfLines={1}
                style={[
                  styles.assigneeDetail,
                  isEditing && styles.assigneeDetailFrame,
                  isLocked && styles.assigneeDetailLocked,
                ]}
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
            hitSlop={10}
            onPress={onChangeAssignee}
          >
            <Text style={[styles.change, isEditing && styles.changeFrame]}>{TEXTS.change}</Text>
          </Pressable>
        </View>
        {renderAssigneeHint()}
      </View>
      <View style={styles.field}>
        <View style={styles.dueRow}>
          <TextField
            accessibilityLabel="Data do prazo, DD/MM/AAAA"
            appearance={appearance}
            disabled={isLocked}
            editable={!isSubmitting}
            error={TASK_FORM_ERROR_MESSAGES[errors.dueDate]}
            highlightOnFocus
            icon={isEditing ? "calendar" : undefined}
            keyboardType="number-pad"
            label="PRAZO"
            onChangeText={(value) => onChange("dueDate", maskDate(value))}
            placeholder={TEXTS.datePlaceholder}
            style={styles.dueDate}
            value={form.dueDate}
          />
          {/* Sem rótulo próprio no frame: o espaço mantém a hora alinhada à data. */}
          <TextField
            accessibilityLabel="Hora do prazo, HH:MM"
            appearance={appearance}
            // Acinzentada até haver data, como no frame 35.01 (revisão do PR #177).
            disabled={isLocked || !form.dueDate}
            editable={!isSubmitting}
            error={TASK_FORM_ERROR_MESSAGES[errors.dueTime]}
            highlightOnFocus
            icon={isEditing ? "clock" : undefined}
            keyboardType="number-pad"
            label=" "
            labelAside={optionalAside}
            onChangeText={(value) => onChange("dueTime", maskTime(value))}
            placeholder={TEXTS.timePlaceholder}
            placeholderTextColor={colors.palette.grey[isFromTeam ? 600 : 500]}
            style={styles.dueTime}
            value={form.dueTime}
          />
        </View>
        {dueError ? null : pastDueText && isPastDue(form) ? (
          <WarningText message={pastDueText} />
        ) : isFromTeam ? null : (
          <Text style={hintStyle}>{TEXTS.dueHint}</Text>
        )}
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
  // Duas linhas em 72, no TAR 38.15. O `auto` desfaz, na web, a altura fixa do campo.
  descriptionFromTeam: { height: "auto", minHeight: 72, paddingBottom: 11 },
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
  // Caixa do responsável da edição (TAR 36.17 a 36.20).
  assigneeFrame: { gap: 8, paddingHorizontal: 14, borderRadius: 12 },
  assigneeFromTeam: { minHeight: 70 },
  assigneeError: { borderColor: colors.wireframe.errorStrong },
  assigneeLocked: { backgroundColor: colors.palette.grey[100] },
  assigneeTexts: { flex: 1, minWidth: 0 },
  change: { ...typography.small, ...fontVariants.inter.semiBold, color: colors.brand.primary },
  assigneeName: { ...typography.p, ...fontVariants.inter.semiBold, color: colors.text.primary },
  assigneeDetail: { ...typography.small, ...fontVariants.inter.regular, color: colors.text.muted },
  assigneeNameFrame: {
    ...fontVariants.inter.medium,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  assigneeDetailFrame: { fontSize: 13, lineHeight: 19, color: colors.palette.grey[500] },
  // Ao salvar, o cargo fica cinza 600, como o texto dos campos travados (TAR 36.19).
  assigneeDetailLocked: { color: colors.palette.grey[600] },
  changeFrame: { fontSize: 14, lineHeight: 20 },
  dueRow: { flexDirection: "row", alignItems: "flex-start", gap: 10 },
  dueDate: { flex: 186 },
  dueTime: { flex: 128 },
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
