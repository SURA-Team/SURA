import { Pressable, StyleSheet, Text, View } from "react-native";
import DashboardCard from "../DashboardCard";
import Icon from "@/components/ui/Icon";

export default function PriorityTasks({ tasks, onToggle, expanded, onToggleExpanded }) {
  return (
    <DashboardCard title="Tarefas Prioritárias"
      actionLabel={expanded ? "Ver menos" : "Ver todas"} onAction={onToggleExpanded}>
      <View style={styles.list}>
        {tasks.map((task) => (
          <View key={task.id} style={styles.row}>
            <Pressable accessibilityRole="checkbox" aria-checked={task.completed}
              accessibilityLabel={task.title} onPress={() => onToggle(task.id)} style={styles.task}>
              <View style={[styles.checkbox, task.completed && styles.checked]}>
                {task.completed ? <Icon name="check" size={18} color="#FFFFFF" /> : null}
              </View>
              <View style={styles.text}>
                <Text numberOfLines={1} style={styles.title}>{task.title}</Text>
                <Text style={styles.deadline}>Prazo: {task.deadline}</Text>
              </View>
            </Pressable>
            <View style={[styles.priority, task.priority === "Média" && styles.medium]}>
              <Text style={[styles.priorityText, task.priority === "Média" && styles.mediumText]}>{task.priority}</Text>
            </View>
          </View>
        ))}
      </View>
    </DashboardCard>
  );
}

const styles = StyleSheet.create({
  list: { gap: 12 },
  row: { flexDirection: "row", alignItems: "center", gap: 12, paddingHorizontal: 12,
    paddingVertical: 8, minHeight: 56, borderWidth: 1, borderColor: "#E4E6EE", borderRadius: 13 },
  task: { flex: 1, flexDirection: "row", alignItems: "center", gap: 12, minHeight: 40 },
  checkbox: { width: 24, height: 24, borderWidth: 1.5, borderColor: "#6D5AF5", borderRadius: 8, alignItems: "center", justifyContent: "center" },
  checked: { backgroundColor: "#6755E7", borderColor: "#6755E7" },
  text: { flex: 1, gap: 3 },
  title: { fontFamily: "Inter_400Regular", fontSize: 14, color: "#192031" },
  deadline: { fontFamily: "Inter_400Regular", fontSize: 10, color: "#7D8296" },
  priority: { width: 68, paddingVertical: 6, borderWidth: 1, borderColor: "#FF4B55", borderRadius: 8, alignItems: "center" },
  priorityText: { fontFamily: "Inter_400Regular", fontSize: 14, color: "#FF3945" },
  medium: { borderColor: "#FFAB19" },
  mediumText: { color: "#F59B00" },
});
