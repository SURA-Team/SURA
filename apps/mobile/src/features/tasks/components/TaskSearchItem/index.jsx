import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import StatusBadge from "@/components/ui/StatusBadge";
import TaskStatusBadge, { taskBadgeLabelOf } from "@/features/tasks/components/TaskStatusBadge";
import {
  boxLabelOf,
  highlightPartsOf,
  searchBadgesOf,
  searchCompletedLabelOf,
  searchDueLabelOf,
  searchPersonLineOf,
} from "@/features/tasks/search/task-search-presentation";
import { TASK_STATUS } from "@/services/tasks/tasks-service";
import { colors, fontVariants } from "@/theme";

/**
 * Resultado da busca de tarefas (TAR 39.04, 39.09 e 39.10): o título, com o termo
 * buscado em negrito; os selos do status, do atraso e do bloco; o prazo ou a
 * conclusão; e a pessoa. O toque abre o detalhe da tarefa, que mostra as ações
 * que cabem a quem buscou (cenário 1.6).
 *
 * @param {object} item `TaskSearchItem` do contrato.
 * @param {string} [query] o texto buscado, para o destaque.
 * @param {string} [selfId] quem busca, para o "De você" das tarefas da equipe.
 */
export default function TaskSearchItem({ item, query = "", selfId, onPress }) {
  const isDone = item.status === TASK_STATUS.DONE;
  const isOverdue = item.overdue && !isDone;
  const badges = searchBadgesOf(item);
  const boxLabel = boxLabelOf(item);
  const dateLabel = isDone ? searchCompletedLabelOf(item) : searchDueLabelOf(item);
  const personLine = searchPersonLineOf(item, selfId);
  const accessibilityLabel = [
    item.title,
    ...badges.map(taskBadgeLabelOf),
    boxLabel,
    dateLabel,
    personLine,
  ]
    .filter(Boolean)
    .join(", ");

  return (
    <Pressable
      accessibilityHint="Abre a tarefa"
      accessibilityLabel={accessibilityLabel}
      accessibilityRole="button"
      onPress={() => onPress?.(item)}
      style={({ pressed }) => [styles.row, pressed && styles.pressed]}
    >
      <View style={styles.texts}>
        <Text numberOfLines={2} style={[styles.title, isDone && styles.titleDone]}>
          {highlightPartsOf(item.title, query).map((part, index) =>
            part.bold ? (
              <Text key={`${index}-${part.text}`} style={styles.highlight}>
                {part.text}
              </Text>
            ) : (
              part.text
            ),
          )}
        </Text>
        <View style={styles.chips}>
          {badges.map((badge) => (
            <TaskStatusBadge badge={badge} key={badge} />
          ))}
          {boxLabel ? (
            <StatusBadge
              background={colors.palette.grey[100]}
              color={colors.palette.grey[600]}
              label={boxLabel}
              style={styles.box}
              textStyle={styles.boxText}
            />
          ) : null}
          <View style={styles.date}>
            <Icon
              color={isOverdue ? colors.tasks.overdue : colors.palette.grey[500]}
              name={isDone ? "check-circle" : "clock-outline"}
              size={16}
            />
            <Text style={[styles.detail, isOverdue && styles.detailOverdue]}>{dateLabel}</Text>
          </View>
        </View>
        {personLine ? (
          <Text numberOfLines={1} style={styles.detail}>
            {personLine}
          </Text>
        ) : null}
      </View>
      <Icon color={colors.palette.grey[400]} name="chevron-right" size={16} />
    </Pressable>
  );
}

/** Linhas em esqueleto no formato do resultado (TAR 39.03). */
export function TaskSearchSkeleton({ rows = 4 }) {
  return (
    <View importantForAccessibility="no-hide-descendants" style={styles.skeletonCard}>
      {Array.from({ length: rows }, (_, index) => (
        <View key={`skeleton-${index}`} style={[styles.skeletonRow, index > 0 && styles.divider]}>
          <View style={[styles.bar, styles.barTitle]} />
          <View style={[styles.bar, styles.barDetail]} />
          <View style={[styles.bar, styles.barShort]} />
        </View>
      ))}
    </View>
  );
}

// Medidas do TAR 39.04: título 16/23, linha de selos a 6, prazo e pessoa 13/19.
const styles = StyleSheet.create({
  row: { paddingVertical: 12, flexDirection: "row", alignItems: "center", gap: 12 },
  pressed: { opacity: 0.72 },
  texts: { flex: 1, minWidth: 0, gap: 6 },
  title: {
    ...fontVariants.inter.medium,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  titleDone: { color: colors.palette.grey[500] },
  highlight: { ...fontVariants.inter.bold, color: colors.palette.grey[900] },
  chips: { flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: 6 },
  box: {
    minHeight: 0,
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: 999,
    alignSelf: "center",
  },
  boxText: { fontSize: 11, lineHeight: 16 },
  date: { flexDirection: "row", alignItems: "center", gap: 4 },
  detail: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  detailOverdue: { ...fontVariants.inter.medium, color: colors.tasks.overdue },
  skeletonCard: {
    paddingHorizontal: 16,
    paddingVertical: 4,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  skeletonRow: { paddingVertical: 14, gap: 8 },
  divider: { borderTopWidth: 1, borderTopColor: colors.palette.grey[200] },
  bar: { height: 10, borderRadius: 5, backgroundColor: colors.palette.grey[200] },
  barTitle: { width: 220, maxWidth: "100%", height: 12, borderRadius: 6 },
  barDetail: { width: 150, maxWidth: "100%", backgroundColor: colors.tasks.skeletonSoft },
  barShort: { width: 110, maxWidth: "100%", backgroundColor: colors.tasks.skeletonSoft },
});
