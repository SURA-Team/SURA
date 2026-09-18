import { StatusBar } from "expo-status-bar";
import { useState } from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import Svg, { Circle } from "react-native-svg";
import AppHeader from "@/components/layout/AppHeader";
import Icon from "@/components/ui/Icon";
import {
  advanceTask,
  createInitialTasks,
  getNextTaskStatus,
  getTaskMetrics,
  TASK_STATUS,
  TASK_STATUS_LABELS,
} from "@/features/home/task-model";
import { colors, fontVariants, shadows, typography } from "@/theme";

const palette = {
  purple: "#6457ED",
  lavender: "#DEDAFF",
  red: "#FF424B",
  redTint: "#FFE8E9",
  amber: "#E99A00",
  amberTint: "#FFF3C9",
  green: "#20B66A",
  greenTint: "#DDFBE9",
};

const REMINDERS = [
  { title: "Reunião com equipe de design", time: "Hoje, 14:00", color: palette.purple },
  { title: "Enviar relatório mensal", time: "Hoje, 17:00", color: "#3478F6" },
  { title: "Revisar proposta de arte", time: "Amanhã, 09:00", color: "#F77B35" },
  { title: "Feedback do sprint", time: "Sex, 10:00", color: "#14BB88" },
];

const RECENT_ACTIVITY = [
  { id: "dashboard", text: 'Você concluiu a tarefa "Atualizar dashboard".', time: "Há 5 minutos" },
  { id: "feedback", text: 'Nova tarefa "Revisar feedbacks" foi adicionada.', time: "Há 1 hora" },
];

function Card({ title, subtitle, action, children }) {
  return (
    <View style={styles.card}>
      <View style={styles.cardHeading}>
        <View style={styles.headingText}>
          <Text accessibilityRole="header" style={styles.cardTitle}>{title}</Text>
          {subtitle ? <Text style={styles.caption}>{subtitle}</Text> : null}
        </View>
        {action}
      </View>
      {children}
    </View>
  );
}

function StatCard({ label, value, icon, color, tint }) {
  return (
    <View accessible accessibilityLabel={`${label}: ${value}`} style={styles.statCard}>
      <View style={styles.statHeading}>
        <View style={[styles.statIcon, { backgroundColor: tint }]}>
          <Icon name={icon} size={20} color={color} />
        </View>
        <Text style={styles.statLabel}>{label}</Text>
      </View>
      <Text style={styles.statValue}>{value}</Text>
    </View>
  );
}

function WeeklyProgress({ metrics }) {
  const circumference = 2 * Math.PI * 44;

  return (
    <Card title="Progresso Semanal" subtitle="Evolução das tarefas concluídas">
      <View style={styles.progressContent}>
        <View
          accessible
          accessibilityLabel="Progresso semanal"
          accessibilityRole="progressbar"
          accessibilityValue={{ min: 0, max: 100, now: metrics.progress, text: `${metrics.progress}% concluído` }}
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={metrics.progress}
          aria-valuetext={`${metrics.progress}% concluído`}
          style={styles.progressRing}
        >
          <Svg width={108} height={108} viewBox="0 0 108 108" aria-hidden>
            <Circle cx={54} cy={54} r={44} fill="none" stroke={palette.lavender} strokeWidth={13} />
            {metrics.completed > 0 ? (
              <Circle
                cx={54}
                cy={54}
                r={44}
                fill="none"
                stroke={palette.purple}
                strokeWidth={13}
                strokeDasharray={[circumference, circumference]}
                strokeDashoffset={circumference * (1 - metrics.completed / metrics.total)}
                transform="rotate(-90 54 54)"
              />
            ) : null}
          </Svg>
          <View pointerEvents="none" style={styles.progressCenter}>
            <Text style={styles.progressValue}>{metrics.progress}%</Text>
            <Text style={styles.caption}>Concluído</Text>
          </View>
        </View>
        <View style={styles.legend}>
          <View accessible accessibilityLabel={`${metrics.completed} tarefas concluídas`} style={styles.legendRow}>
            <View style={[styles.legendDot, { backgroundColor: palette.purple }]} />
            <Text style={styles.body}>Concluídas</Text>
          </View>
          <View accessible accessibilityLabel={`${metrics.remaining} tarefas restantes`} style={styles.legendRow}>
            <View style={[styles.legendDot, { backgroundColor: palette.lavender }]} />
            <Text style={styles.body}>Restantes</Text>
          </View>
        </View>
      </View>
    </Card>
  );
}

function TaskRow({ task, onPress }) {
  const isCompleted = task.status === TASK_STATUS.COMPLETED;
  const isInProgress = task.status === TASK_STATUS.IN_PROGRESS;
  const isHighPriority = task.priority === "Alta";

  return (
    <Pressable
      accessibilityRole="checkbox"
      accessibilityLabel={`${task.title}, ${TASK_STATUS_LABELS[task.status]}, prioridade ${task.priority}, prazo ${task.deadline}`}
      accessibilityHint={`Toque para mudar para ${TASK_STATUS_LABELS[getNextTaskStatus(task.status)]}`}
      accessibilityState={{ checked: isInProgress ? "mixed" : isCompleted }}
      aria-checked={isInProgress ? "mixed" : isCompleted}
      onPress={onPress}
      style={({ pressed }) => [styles.taskRow, pressed && styles.pressed]}
    >
      <View style={[styles.checkbox, isInProgress && styles.checkboxInProgress, isCompleted && styles.checkboxCompleted]}>
        {isCompleted ? <Icon name="check" size={14} color={colors.text.onBrand} /> : null}
        {isInProgress ? <Icon name="clock-outline" size={17} color={palette.amber} /> : null}
      </View>
      <View style={styles.taskText}>
        <Text style={styles.taskTitle}>{task.title}</Text>
        <Text style={styles.caption}>Prazo: {task.deadline}</Text>
        {isInProgress ? <Text style={styles.taskStatus}>Em andamento</Text> : null}
      </View>
      <View style={[styles.priorityBadge, { borderColor: isHighPriority ? palette.red : palette.amber }]}>
        <Text style={[styles.priorityText, { color: isHighPriority ? colors.status.danger : colors.status.warningText }]}>
          {task.priority}
        </Text>
      </View>
    </Pressable>
  );
}

export default function HomeDashboard({ user, onLogout }) {
  const insets = useSafeAreaInsets();
  const [tasks, setTasks] = useState(createInitialTasks);
  const [showAllTasks, setShowAllTasks] = useState(false);
  const metrics = getTaskMetrics(tasks);
  const visibleTasks = showAllTasks ? tasks : tasks.slice(0, 3);
  const firstName = (user?.name || user?.fullName || "").trim().split(/\s+/)[0];

  return (
    <View style={styles.screen}>
      <StatusBar style="light" />
      <AppHeader user={user} onLogout={onLogout} showDashboardActions />
      <ScrollView
        contentContainerStyle={[styles.scrollContent, { paddingBottom: Math.max(24, insets.bottom + 16) }]}
        showsVerticalScrollIndicator={false}
      >
        <View style={styles.content}>
          <View style={styles.greeting}>
            <Text accessibilityRole="header" style={styles.greetingTitle}>{firstName ? `Olá, ${firstName}!` : "Olá!"}</Text>
            <Text style={styles.body}>Visão geral do seu dia.</Text>
          </View>

          <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.stats}>
            <StatCard label="Pendentes" value={metrics.pending} icon="alert-circle" color={palette.red} tint={palette.redTint} />
            <StatCard label="Andamento" value={metrics.inProgress} icon="clock-outline" color={palette.amber} tint={palette.amberTint} />
            <StatCard label="Concluídas" value={metrics.completed} icon="check-circle" color={palette.green} tint={palette.greenTint} />
          </ScrollView>

          <WeeklyProgress metrics={metrics} />

          <Card title="Lembretes" subtitle="Próximos compromissos">
            <View style={styles.reminders}>
              {REMINDERS.map((reminder) => (
                <View key={reminder.title} style={styles.reminderRow}>
                  <View style={[styles.reminderDot, { backgroundColor: reminder.color }]} />
                  <View style={styles.taskText}>
                    <Text style={styles.taskTitle}>{reminder.title}</Text>
                    <Text style={styles.caption}>{reminder.time}</Text>
                  </View>
                </View>
              ))}
            </View>
          </Card>

          <Card
            title="Tarefas Prioritárias"
            action={
              <Pressable
                accessibilityRole="button"
                accessibilityLabel={showAllTasks ? "Ver menos tarefas" : `Ver todas as ${tasks.length} tarefas`}
                accessibilityState={{ expanded: showAllTasks }}
                aria-expanded={showAllTasks}
                hitSlop={8}
                onPress={() => setShowAllTasks((current) => !current)}
                style={({ pressed }) => [styles.allTasksButton, pressed && styles.pressed]}
              >
                <Text style={styles.allTasksText}>{showAllTasks ? "Ver menos" : "Ver todas"}</Text>
              </Pressable>
            }
          >
            <View style={styles.taskList}>
              {visibleTasks.map((task) => (
                <TaskRow key={task.id} task={task} onPress={() => setTasks((current) => advanceTask(current, task.id))} />
              ))}
            </View>
            <Text style={styles.taskHint}>Toque para alternar: pendente, andamento e concluída.</Text>
          </Card>

          <Card title="Atividade Recente">
            <View style={styles.activityList}>
              {RECENT_ACTIVITY.map((activity) => (
                <View key={activity.id} style={styles.activityRow}>
                  <Icon name="star" size={25} color={palette.purple} />
                  <View style={styles.taskText}>
                    <Text style={styles.taskTitle}>{activity.text}</Text>
                    <Text style={styles.caption}>{activity.time}</Text>
                  </View>
                </View>
              ))}
            </View>
          </Card>
        </View>
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  scrollContent: { flexGrow: 1, paddingTop: 32, paddingHorizontal: 4 },
  content: { width: "100%", maxWidth: 640, alignSelf: "center", gap: 18 },
  greeting: { gap: 4, marginBottom: 6 },
  greetingTitle: { ...typography.h3, ...fontVariants.inter.bold, color: colors.text.input },
  body: { ...typography.p, ...fontVariants.inter.regular, color: colors.text.secondary },
  caption: { ...typography.small, ...fontVariants.inter.regular, color: colors.text.secondary, marginTop: 2 },
  stats: { flexGrow: 1, gap: 12, paddingBottom: 4 },
  statCard: { ...shadows.card, flex: 1, minWidth: 136, borderRadius: 20, borderWidth: 1, borderColor: colors.border.subtle, backgroundColor: colors.surface.default, padding: 12, gap: 12 },
  statHeading: { flexDirection: "row", alignItems: "center", gap: 7 },
  statIcon: { width: 36, height: 36, borderRadius: 10, alignItems: "center", justifyContent: "center" },
  statLabel: { fontSize: 12, lineHeight: 16, ...fontVariants.inter.regular, color: colors.text.input },
  statValue: { ...typography.h1, ...fontVariants.inter.bold, textAlign: "center", color: colors.text.input },
  card: { ...shadows.card, backgroundColor: colors.surface.default, borderWidth: 1, borderColor: colors.border.subtle, borderRadius: 24, padding: 20, gap: 16 },
  cardHeading: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 8 },
  headingText: { flex: 1 },
  cardTitle: { ...typography.h6, ...fontVariants.inter.bold, color: colors.text.input },
  progressContent: { flexDirection: "row", alignItems: "center", flexWrap: "wrap", gap: 24 },
  progressRing: { width: 108, height: 108 },
  progressCenter: { ...StyleSheet.absoluteFillObject, alignItems: "center", justifyContent: "center" },
  progressValue: { ...typography.h4, ...fontVariants.inter.bold, color: colors.text.input },
  legend: { gap: 12 },
  legendRow: { flexDirection: "row", alignItems: "center", gap: 9 },
  legendDot: { width: 12, height: 12, borderRadius: 4 },
  reminders: { gap: 16 },
  reminderRow: { flexDirection: "row", alignItems: "flex-start", gap: 12 },
  reminderDot: { width: 8, height: 8, borderRadius: 4, marginTop: 6 },
  taskText: { flex: 1, minWidth: 0 },
  taskTitle: { ...typography.p, ...fontVariants.inter.regular, color: colors.text.input },
  taskList: { gap: 10 },
  taskRow: { flexDirection: "row", alignItems: "center", gap: 12, paddingHorizontal: 12, paddingVertical: 12, minHeight: 64, borderWidth: 1, borderColor: colors.border.subtle, borderRadius: 16 },
  checkbox: { width: 25, height: 25, borderRadius: 8, borderWidth: 1.5, borderColor: palette.purple, alignItems: "center", justifyContent: "center" },
  checkboxInProgress: { borderColor: palette.amber, backgroundColor: palette.amberTint },
  checkboxCompleted: { backgroundColor: palette.purple },
  taskStatus: { ...typography.small, ...fontVariants.inter.medium, color: colors.status.warningText, marginTop: 2 },
  priorityBadge: { minWidth: 62, paddingHorizontal: 10, paddingVertical: 6, borderWidth: 1, borderRadius: 8, alignItems: "center" },
  priorityText: { ...typography.small, ...fontVariants.inter.medium },
  allTasksButton: { minHeight: 44, justifyContent: "center" },
  allTasksText: { ...typography.small, ...fontVariants.inter.semiBold, color: colors.brand.deep },
  taskHint: { ...typography.small, ...fontVariants.inter.regular, color: colors.text.muted },
  activityList: { gap: 12 },
  activityRow: { flexDirection: "row", alignItems: "center", gap: 14, borderWidth: 1, borderColor: colors.border.subtle, borderRadius: 16, padding: 14 },
  pressed: { opacity: 0.65 },
});
