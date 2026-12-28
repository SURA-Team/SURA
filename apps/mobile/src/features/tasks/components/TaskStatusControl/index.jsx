import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import SegmentedControl, { SEGMENTED_CONTROL_APPEARANCES } from "@/components/ui/SegmentedControl";
import { taskActionsOf } from "@/features/tasks/task-actions-model";
import { taskButtonStyles } from "@/features/tasks/task-button-styles";
import { TASK_STATUS } from "@/services/tasks/tasks-service";
import { colors, fontVariants } from "@/theme";

const PROGRESS_OPTIONS = Object.freeze([
  { value: TASK_STATUS.TODO, label: "A fazer" },
  { value: TASK_STATUS.IN_PROGRESS, label: "Em andamento" },
]);

// No detalhe, o seletor fica no corpo da tela, e concluir e reabrir, na barra
// fixa (TAR 36.11 a 36.14). São duas peças com o mesmo `change`, o retorno de
// `useTaskStatusChange`, para uma mudança travar a outra.

/**
 * Cartão "STATUS" com o seletor "A fazer" e "Em andamento", só para o
 * responsável da tarefa não concluída (FR-006; TAR 36.11 e 36.14). Para os
 * demais, nada aparece.
 *
 * @param {object} task `Task` do contrato.
 * @param {string} userId quem está vendo.
 * @param {{ pendingStatus: string | null, changeStatus: Function }} change
 * @param {boolean} [isOffline] seletor esmaecido e sem ação (TAR 36.16).
 * @param {boolean} [isBusy] sem ação enquanto a tela atualiza a tarefa.
 */
export default function TaskStatusControl({
  task,
  userId,
  change,
  isOffline = false,
  isBusy = false,
}) {
  if (!taskActionsOf(task, userId).canChangeProgress) return null;

  const { pendingStatus, changeStatus } = change;
  // A opção tocada já aparece escolhida; se o servidor recusar, volta.
  const isProgressPending = PROGRESS_OPTIONS.some((option) => option.value === pendingStatus);

  return (
    <View style={styles.card}>
      <Text accessibilityRole="header" style={styles.label}>
        STATUS
      </Text>
      <SegmentedControl
        accessibilityLabel="Status da tarefa"
        appearance={SEGMENTED_CONTROL_APPEARANCES.SOFT}
        disabled={isOffline || isBusy || pendingStatus !== null}
        onChange={changeStatus}
        options={PROGRESS_OPTIONS}
        style={isOffline && styles.offline}
        value={isProgressPending ? pendingStatus : task.status}
      />
    </View>
  );
}

/**
 * Botão da barra fixa: "Concluir tarefa" ou "Concluir lembrete" na aberta, e
 * "Reabrir" na concluída, para o responsável e para quem criou (FR-005; TAR
 * 36.11 a 36.14). Na devolvida, concluir é a ação secundária (TAR 36.24).
 *
 * @param {object} props os mesmos de `TaskStatusControl`.
 */
export function TaskStatusAction({
  task,
  userId,
  change,
  isOffline = false,
  isBusy = false,
}) {
  const { canComplete, canReopen } = taskActionsOf(task, userId);
  if (!canComplete && !canReopen) return null;

  const { pendingStatus, changeStatus } = change;
  const target = canReopen ? TASK_STATUS.TODO : TASK_STATUS.DONE;
  const completeLabel = task.reminder ? "Concluir lembrete" : "Concluir tarefa";
  const buttonStyle =
    canReopen || task.returned ? BUTTON_STYLES.OUTLINE : BUTTON_STYLES.PRIMARY;

  return (
    <Button
      buttonStyle={buttonStyle}
      disabled={isOffline || isBusy || pendingStatus !== null}
      label={canReopen ? "Reabrir" : completeLabel}
      loading={pendingStatus === target}
      onPress={() => changeStatus(target)}
      size={BUTTON_SIZES.LARGE}
      {...taskButtonStyles({ buttonStyle, disabled: isOffline })}
    />
  );
}

const styles = StyleSheet.create({
  card: {
    padding: 16,
    gap: 10,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  label: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  offline: { opacity: 0.5 },
});
