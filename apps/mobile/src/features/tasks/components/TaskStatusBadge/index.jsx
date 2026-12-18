import { StyleSheet } from "react-native";
import StatusBadge from "@/components/ui/StatusBadge";
import { TASK_BADGES } from "@/features/tasks/my-tasks-model";
import { colors } from "@/theme";

const BADGES = Object.freeze({
  [TASK_BADGES.TODO]: {
    label: "A fazer",
    background: colors.palette.grey[100],
    color: colors.palette.grey[600],
  },
  [TASK_BADGES.IN_PROGRESS]: {
    label: "Em andamento",
    background: colors.surface.tintStrong,
    color: colors.brand.primary,
  },
  [TASK_BADGES.DONE]: {
    label: "Concluída",
    background: colors.tasks.doneBackground,
    color: colors.tasks.doneText,
  },
  [TASK_BADGES.RETURNED]: {
    label: "Devolvida",
    background: colors.tasks.returnedBackground,
    color: colors.tasks.returnedText,
  },
  [TASK_BADGES.OVERDUE]: {
    label: "Atrasada",
    background: colors.tasks.overdueBackground,
    color: colors.tasks.overdue,
  },
});

/** Texto do selo, também usado no nome acessível do item da lista. */
export function taskBadgeLabelOf(badge) {
  return BADGES[badge]?.label ?? null;
}

/**
 * Selo da tarefa (componente "Tarefas / Selo de status", TAR 36.01).
 *
 * @param {string} badge um de `TASK_BADGES`; sem ele, nada aparece.
 */
export default function TaskStatusBadge({ badge, style }) {
  const config = BADGES[badge];
  if (!config) return null;

  return <StatusBadge {...config} style={[styles.badge, style]} textStyle={styles.text} />;
}

const styles = StyleSheet.create({
  badge: {
    minHeight: 0,
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: 999,
    alignSelf: "center",
  },
  text: { fontSize: 11, lineHeight: 16 },
});
