import { router, useLocalSearchParams } from "expo-router";
import { useCallback } from "react";
import { ScrollView, StyleSheet } from "react-native";
import PageHeading from "@/components/ui/PageHeading";
import useOpenNotificationItem from "@/features/notifications/useOpenNotificationItem";
import { TaskUnavailableCard } from "@/features/tasks/components/TaskUnavailable";
import { useHardwareBackAction } from "@/hooks/useBackTo";
import { NOTIFICATION_ROUTES } from "@/services/notifications/notification-routes";
import { NOTIFICATION_MODULES } from "@/services/notifications/notification-types";
import { colors } from "@/theme";

/**
 * Tarefa que não está mais disponível, aberta pelo aviso (TAR 37.05; SPEC-037,
 * cenário 3.2 e D12). "Voltar" e "Ir para Minhas tarefas" levam a Minhas tarefas,
 * como o NOTIF 40.10 leva à central.
 *
 * Os avisos da tarefa ficam lidos aqui: ela não abre mais no detalhe, e sem isso o
 * contador de Minhas tarefas ficaria com um item que a lista não mostra.
 */
export default function TaskUnavailableScreen() {
  const { taskId } = useLocalSearchParams();
  useOpenNotificationItem(NOTIFICATION_MODULES.TASKS, taskId ? [taskId] : []);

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
