import { useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { StatusBar } from "expo-status-bar";
import AppModal from "../AppModal";
import DashboardHeader from "../DashboardHeader";
import PriorityTasks from "../PriorityTasks";
import RecentActivity from "../RecentActivity";
import ReminderList from "../ReminderList";
import TaskSummary from "../TaskSummary";
import WeeklyProgress from "../WeeklyProgress";
import { dashboardUser, recentActivities, initialTasks, reminders } from "./data";

export default function DashboardScreen({ onExit }) {
  const [tasks, setTasks] = useState(initialTasks);
  const [expanded, setExpanded] = useState(false);
  const [modalConfig, setModalConfig] = useState(null);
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

  function handleMenu() {
    setModalConfig({
      title: `Olá, ${dashboardUser.name}!`,
      description: "Seu espaço na Rede Andrade.",
      primaryAction: { label: "Voltar ao painel" },
      secondaryAction: { label: "Sair", onPress: onExit },
    });
  }

  return (
    <View style={styles.screen}>
      <StatusBar style="light" />
      <DashboardHeader onMenu={handleMenu} />
      <SafeAreaView edges={["bottom", "left", "right"]} style={styles.body}>
        <ScrollView showsVerticalScrollIndicator={false} contentContainerStyle={styles.content}>
          <View style={styles.greeting}>
            <Text accessibilityRole="header" style={styles.title}>Olá, {dashboardUser.name}!</Text>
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
      <AppModal visible={Boolean(modalConfig)} {...(modalConfig ?? {})} onRequestClose={() => setModalConfig(null)} />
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
