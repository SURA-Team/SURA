import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";

// Textos dos frames TAR 37.05 e 37.06 (SPEC-037).
export const TASK_UNAVAILABLE_TEXTS = Object.freeze({
  title: "Esta tarefa não está mais disponível",
  description: "Ela foi passada para outra pessoa ou você não tem mais acesso a ela.",
  action: "Ir para Minhas tarefas",
});

export const TASK_NEEDS_INTERNET_TEXTS = Object.freeze({
  banner: "Sem internet. A tarefa abre quando a internet voltar.",
  title: "Você precisa de internet para abrir esta tarefa",
  description: "Quando a tarefa já foi carregada antes, ela abre com os últimos dados.",
  action: "Tentar novamente",
});

/**
 * Tarefa aberta pelo aviso que a pessoa não pode mais ver (TAR 37.05): passada a
 * outra pessoa, devolvida ou excluída. Quem decide é o servidor (HTTP 403 ou 404).
 */
export function TaskUnavailableCard({ onGoToMyTasks, style }) {
  return (
    <StateCard
      action={{ label: TASK_UNAVAILABLE_TEXTS.action, onPress: onGoToMyTasks }}
      description={TASK_UNAVAILABLE_TEXTS.description}
      icon="eye"
      style={style}
      title={TASK_UNAVAILABLE_TEXTS.title}
      tone={STATE_CARD_TONES.TASK_NEUTRAL}
      variant="frame"
    />
  );
}

/** Tarefa aberta sem internet e sem dados carregados antes (TAR 37.06). */
export function TaskNeedsInternetCard({ isRetrying = false, onRetry, style }) {
  return (
    <StateCard
      action={{
        disabled: isRetrying,
        label: TASK_NEEDS_INTERNET_TEXTS.action,
        onPress: onRetry,
      }}
      description={TASK_NEEDS_INTERNET_TEXTS.description}
      icon="wifi-off"
      style={style}
      title={TASK_NEEDS_INTERNET_TEXTS.title}
      tone={STATE_CARD_TONES.TASK_NEUTRAL}
      variant="frame"
    />
  );
}
