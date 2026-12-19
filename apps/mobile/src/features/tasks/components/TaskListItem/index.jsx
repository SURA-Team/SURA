import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import TaskStatusBadge, { taskBadgeLabelOf } from "@/features/tasks/components/TaskStatusBadge";
import {
  completedLabelOf,
  dueLabelOf,
  listBadgeOf,
  personLineOf,
} from "@/features/tasks/my-tasks-model";
import { TASK_STATUS } from "@/services/tasks/tasks-service";
import { colors, fontVariants } from "@/theme";

// Leitura da marca de novo (TAR 37.09), que não tem texto na tela.
const NEW_LABEL = "nova";

/**
 * Item de Minhas tarefas (componente "Tarefas / Item de tarefa", TAR 36.01 a
 * 36.04, 36.09 e 36.10): o círculo, o título, o prazo ou a conclusão, o selo e a
 * pessoa da aba, sem foto (D17). O toque no item abre a tarefa.
 *
 * O círculo conclui a tarefa aberta (história 2) e fica fora da área que abre a
 * tarefa. O da concluída só mostra a situação: reabrir é pelo detalhe.
 *
 * @param {object} item `TaskListItem` do contrato.
 * @param {string} box aba em que o item está, um de `TASK_BOXES`.
 * @param {boolean} [isOffline] esmaece o círculo, sem ação sem conexão.
 * @param {(item: object) => void} [onComplete] conclui pelo círculo; sem ela, o
 * círculo só mostra a situação.
 * @param {boolean} [isCompleting] a conclusão foi pedida e ainda não respondeu.
 * @param {boolean} [isJustCompleted] concluída agora, ainda no lugar (TAR 36.10).
 * @param {boolean} [hasCircle] `false` na lista da pessoa da equipe, que é só para
 * ver (TAR 38.11).
 * @param {string | null} [personLine] a linha da pessoa; sem ela, a da aba.
 * @param {boolean} [isNew] tem aviso não lido: a marca de novo depois do título
 * (TAR 37.09; SPEC-037, D13).
 */
export default function TaskListItem({
  item,
  box,
  isOffline = false,
  onPress,
  onComplete,
  isCompleting = false,
  isJustCompleted = false,
  hasCircle = true,
  personLine = personLineOf(item, box),
  isNew = false,
}) {
  const isDone = item.status === TASK_STATUS.DONE;
  const isOverdue = item.overdue && !isDone;
  const isCircleDisabled = isOffline || isCompleting;
  const doneLabel = isJustCompleted ? "Concluída agora" : completedLabelOf(item);
  const dateLabel = isDone ? doneLabel : dueLabelOf(item);
  const badge = listBadgeOf(item);
  const accessibilityLabel = [
    item.title,
    isNew ? NEW_LABEL : null,
    dateLabel,
    taskBadgeLabelOf(badge),
    personLine,
  ]
    .filter(Boolean)
    .join(", ");

  function renderCircle() {
    if (onComplete && !isDone) {
      return (
        <Pressable
          accessibilityLabel={`Concluir ${item.title}`}
          accessibilityRole="button"
          accessibilityState={{ busy: isCompleting, disabled: isCircleDisabled }}
          disabled={isCircleDisabled}
          // Com os 28 do círculo, a área de toque tem os 44 do componente.
          hitSlop={8}
          onPress={() => onComplete(item)}
          style={({ pressed }) => [
            styles.circleSlot,
            isCircleDisabled && styles.circleDisabled,
            pressed && styles.pressed,
          ]}
          testID="task-circle"
        >
          <View style={[styles.circle, isOverdue && styles.circleOverdue]} />
        </Pressable>
      );
    }

    return (
      <View
        importantForAccessibility="no-hide-descendants"
        style={[styles.circleSlot, isCircleDisabled && styles.circleDisabled]}
        testID="task-circle"
      >
        {isDone ? (
          // O desenho do ícone ocupa 20 de 24: com 26, o círculo fica com os 22 do frame.
          <Icon color={colors.tasks.done} name="check-circle-fill" size={26} />
        ) : (
          <View style={[styles.circle, isOverdue && styles.circleOverdue]} />
        )}
      </View>
    );
  }

  return (
    <View style={styles.row}>
      {hasCircle ? renderCircle() : null}
      <Pressable
        accessibilityHint="Abre a tarefa"
        accessibilityLabel={accessibilityLabel}
        accessibilityRole="button"
        onPress={() => onPress?.(item)}
        style={({ pressed }) => [styles.content, pressed && styles.pressed]}
      >
        <View style={styles.texts}>
          <View style={styles.titleRow}>
            <Text numberOfLines={1} style={[styles.title, isDone && styles.titleDone]}>
              {item.title}
            </Text>
            {isNew ? <View style={styles.newMark} testID="task-new-mark" /> : null}
          </View>
          <View style={styles.dateRow}>
            <View style={styles.date}>
              <Icon
                color={isOverdue ? colors.tasks.overdue : colors.palette.grey[500]}
                name={isDone ? "check-circle" : "clock-outline"}
                size={16}
              />
              <Text style={[styles.detail, isOverdue && styles.detailOverdue]}>{dateLabel}</Text>
            </View>
            <TaskStatusBadge badge={badge} />
          </View>
          {personLine ? (
            <Text numberOfLines={1} style={styles.detail}>
              {personLine}
            </Text>
          ) : null}
        </View>
        <Icon color={colors.palette.grey[400]} name="chevron-right" size={16} />
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: "row", alignItems: "center", gap: 12 },
  circleSlot: { width: 28, height: 28, alignItems: "center", justifyContent: "center" },
  circleDisabled: { opacity: 0.35 },
  circle: {
    width: 22,
    height: 22,
    borderWidth: 2,
    borderRadius: 11,
    borderColor: colors.palette.grey[400],
  },
  circleOverdue: { borderColor: colors.tasks.overdue },
  content: {
    flex: 1,
    minWidth: 0,
    paddingVertical: 12,
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
  },
  texts: { flex: 1, minWidth: 0, gap: 4 },
  // O título ocupa a linha, e a marca de novo fica no fim, a 8 dele (TAR 37.09).
  titleRow: { flexDirection: "row", alignItems: "center", gap: 8 },
  newMark: {
    width: 8,
    height: 8,
    borderRadius: 4,
    backgroundColor: colors.palette.primary[600],
  },
  title: {
    flex: 1,
    minWidth: 0,
    ...fontVariants.inter.medium,
    fontSize: 16,
    lineHeight: 22,
    color: colors.palette.grey[900],
  },
  titleDone: { color: colors.palette.grey[500], textDecorationLine: "line-through" },
  // Ícone, texto e selo a 6 um do outro (TAR 36.01).
  dateRow: { flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: 6 },
  date: { flexDirection: "row", alignItems: "center", gap: 6 },
  detail: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 18,
    color: colors.palette.grey[500],
  },
  detailOverdue: { ...fontVariants.inter.medium, color: colors.tasks.overdue },
  pressed: { opacity: 0.72 },
});
