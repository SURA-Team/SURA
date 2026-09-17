import { useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { StatusBar } from "expo-status-bar";
import AppHeader from "@/components/layout/AppHeader";
import PriorityTasks from "../PriorityTasks";
import RecentActivity from "../RecentActivity";
import ReminderList from "../ReminderList";
import TaskSummary from "../TaskSummary";
import WeeklyProgress from "../WeeklyProgress";
import { recentActivities, initialTasks, reminders } from "./data";

export default function DashboardScreen({ onExit, user }) {
  const [tasks, setTasks] = useState(initialTasks);
  const [expanded, setExpanded] = useState(false);
  const userName = user?.name || user?.fullName || user?.email || "Usuário";
  const counts = {
    pending: tasks.filter((task) => !task.completed).length,
    inProgress: 0,
    completed: tasks.filter((task) => task.completed).length,
  };
  const visibleTasks = expanded ? tasks : tasks.slice(0, 3);

  function handleToggleTask(id) {
    setTasks((current) => current.map((task) => (
      task.id === id
        ? { ...task, completed: !task.completed }
        : task
    )));
  }

  return (
    <View style={styles.screen}>
      <StatusBar style="light" />
      <AppHeader onLogout={onExit} user={user} />
      <SafeAreaView edges={["bottom", "left", "right"]} style={styles.body}>
        <ScrollView showsVerticalScrollIndicator={false} contentContainerStyle={styles.content}>
          <View style={styles.greeting}>
            <Text accessibilityRole="header" style={styles.title}>Olá, {userName}!</Text>
            <Text style={styles.subtitle}>Visão geral do seu dia.</Text>
          </View>
          <TaskSummary counts={counts} />
          <View style={styles.sections}>
            <WeeklyProgress completed={counts.completed} total={counts.pending + counts.completed} />
            <ReminderList reminders={reminders} />
            <PriorityTasks tasks={visibleTasks} onToggle={handleToggleTask} expanded={expanded} onToggleExpanded={() => setExpanded((current) => !current)} />
            <RecentActivity activities={recentActivities} />
          </View>
        </ScrollView>
      </SafeAreaView>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: "#FCFAF5" },
  body: { flex: 1 },
  content: { width: "100%", maxWidth: 720, alignSelf: "center", paddingTop: 30, paddingBottom: 32, gap: 18 },
  greeting: { paddingHorizontal: 14, gap: 5, marginBottom: 8 },
  title: { fontFamily: "Inter_700Bold", fontSize: 24, color: "#192031" },
  subtitle: { fontFamily: "Inter_400Regular", fontSize: 14, color: "#7D8296" },
  sections: { paddingHorizontal: 14, gap: 16 },
});
