import { router } from "expo-router";
import { useCallback } from "react";
import { ScrollView, StyleSheet } from "react-native";
import PageHeading from "@/components/ui/PageHeading";
import { TaskUnavailableCard } from "@/features/tasks/components/TaskUnavailable";
import { useHardwareBackAction } from "@/hooks/useBackTo";
import { NOTIFICATION_ROUTES } from "@/services/notifications/notification-routes";
import { colors } from "@/theme";

/**
 * Tarefa que não está mais disponível, aberta pelo aviso (TAR 37.05; SPEC-037,
 * cenário 3.2 e D12). "Voltar" e "Ir para Minhas tarefas" levam a Minhas tarefas,
 * como o NOTIF 40.10 leva à central.
 */
export default function TaskUnavailableScreen() {
  const goToMyTasks = useCallback(() => {
    router.replace(NOTIFICATION_ROUTES.MY_TASKS);
  }, []);
  useHardwareBackAction(goToMyTasks);

  return (
    <ScrollView contentContainerStyle={styles.content} style={styles.screen}>
      <PageHeading onBack={goToMyTasks} variant="frame" />
      <TaskUnavailableCard onGoToMyTasks={goToMyTasks} />
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  content: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 16,
    paddingBottom: 24,
    gap: 16,
  },
});
