import { BUTTON_STYLES } from "@/components/ui/Button";
import EmptyState from "@/components/ui/EmptyState";
import { LOAD_FAILURE } from "@/features/chat/conversation-presentation";

/** Sem conexão (CHAT 22.21): o pedido não chegou ao servidor. */
export function ChatOfflineState({
  onRetry,
  description = "Verifique sua internet. As conversas aparecem assim que a conexão voltar.",
}) {
  return (
    <EmptyState
      action={{ buttonStyle: BUTTON_STYLES.OUTLINE, label: "Tentar novamente", onPress: onRetry }}
      alert
      description={description}
      iconName="offline"
      title="Sem conexão"
    />
  );
}

/** Erro (CHAT 22.22): mensagem de falha com "Tentar novamente". */
export function ChatErrorState({ title, onRetry }) {
  return (
    <EmptyState
      action={{ buttonStyle: BUTTON_STYLES.OUTLINE, label: "Tentar novamente", onPress: onRetry }}
      alert
      description="Algo deu errado do nosso lado. Tente novamente em alguns instantes."
      iconName="alert-circle"
      title={title}
    />
  );
}

/**
 * Conversa inexistente ou de que o colaborador não participa mais: o contrato
 * responde `CONVERSATION_NOT_FOUND` nos dois casos, e a tela não os distingue.
 */
export function ConversationNotFoundState({ onBack }) {
  return (
    <EmptyState
      action={{ buttonStyle: BUTTON_STYLES.OUTLINE, label: "Voltar às conversas", onPress: onBack }}
      alert
      description="Ela pode ter sido encerrada ou você não participa mais dela."
      iconName="search"
      title="Conversa não encontrada"
    />
  );
}

/** O estado de falha certo para `loadFailureOf(error)`. */
export function ChatLoadFailure({ failure, errorTitle, offlineDescription, onRetry, onBack }) {
  if (failure === LOAD_FAILURE.OFFLINE) {
    return <ChatOfflineState description={offlineDescription} onRetry={onRetry} />;
  }
  if (failure === LOAD_FAILURE.NOT_FOUND) return <ConversationNotFoundState onBack={onBack} />;

  return <ChatErrorState onRetry={onRetry} title={errorTitle} />;
}
