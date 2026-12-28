import { router } from "expo-router";
import { StyleSheet, View } from "react-native";
import PageHeading from "@/components/ui/PageHeading";
import { STATE_CARD_TONES } from "@/components/ui/StateCard";
import TaskStateCard from "@/features/tasks/components/TaskStateCard";
import { TEAM_FAILURE } from "@/features/tasks/team/team-panel-model";
import { colors } from "@/theme";

// Textos do frame TAR 38.06. O de quem não pode ver tarefas, que os frames da equipe não
// desenham, é o de Minhas tarefas (PENDENTE, UX/UI).
const TEXTS = Object.freeze({
  title: "Painel da equipe",
  notManagerTitle: "Você não tem acesso a este painel",
  notManagerDescription:
    "O Painel da equipe é só para quem é gestor de uma equipe. Suas tarefas continuam em Minhas tarefas.",
  goToMyTasks: "Ir para Minhas tarefas",
  forbiddenTitle: "Você não pode ver tarefas",
  forbiddenDescription:
    "Você não tem permissão para ver tarefas. Fale com o administrador da propriedade.",
});

/** Se a falha tira o painel inteiro da tela, mesmo com dados carregados antes. */
export const isAccessFailure = (failure) =>
  failure === TEAM_FAILURE.NOT_MANAGER || failure === TEAM_FAILURE.FORBIDDEN;

/**
 * Painel da equipe sem acesso (cenário 1.6): quem não é gestor de ninguém (TAR 38.06)
 * ou não tem `tasks.tasks.read`.
 *
 * @param {string} failure `TEAM_FAILURE.NOT_MANAGER` ou `TEAM_FAILURE.FORBIDDEN`.
 */
export default function TeamAccessDenied({ failure, onBack }) {
  const isNotManager = failure === TEAM_FAILURE.NOT_MANAGER;

  return (
    <View style={styles.screen}>
      <View style={styles.content}>
        <PageHeading onBack={onBack} title={TEXTS.title} variant="frame" />
        <TaskStateCard
          action={
            isNotManager
              ? { label: TEXTS.goToMyTasks, onPress: () => router.replace("/tasks") }
              : undefined
          }
          description={isNotManager ? TEXTS.notManagerDescription : TEXTS.forbiddenDescription}
          icon="lock"
          iconColor={colors.text.black}
          title={isNotManager ? TEXTS.notManagerTitle : TEXTS.forbiddenTitle}
          tone={STATE_CARD_TONES.TASK_NEUTRAL}
        />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  // O "Voltar" já tem 13 em cima do texto: 11 + 13 dão os 24 do frame.
  content: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 11,
    paddingBottom: 24,
    gap: 16,
  },
});
