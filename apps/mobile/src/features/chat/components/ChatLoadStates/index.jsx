import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import { LOAD_FAILURE } from "@/features/chat/conversation-presentation";

/**
 * Sem conexão e sem nada já carregado na tela: com a lista já na tela, a faixa
 * do CHAT 22.21 fica no lugar deste cartão (DEC-017 q4).
 */
export function ChatOfflineState({
  onRetry,
  description = "Verifique sua internet. As conversas aparecem assim que a conexão voltar.",
}) {
  return (
    <StateCard
      action={{ label: "Tentar novamente", onPress: onRetry }}
      description={description}
      icon="wifi-off"
      title="Sem conexão"
      tone={STATE_CARD_TONES.WARNING}
    />
  );
}

/**
 * Erro (CHAT 22.22): mensagem de falha com "Tentar novamente". `description`
 * troca o texto quando o frame da tela tem outro (CHAT 26.11).
 */
export function ChatErrorState({
  title,
  onRetry,
  description = "Verifique sua conexão e tente novamente.",
}) {
  return (
    <StateCard
      action={{ label: "Tentar novamente", onPress: onRetry }}
      description={description}
      icon="alert-circle"
      title={title}
      tone={STATE_CARD_TONES.WARNING}
    />
  );
}

/**
 * Conversa inexistente ou de que o colaborador não participa mais: o contrato
 * responde `CONVERSATION_NOT_FOUND` nos dois casos, e a tela não os distingue.
 */
export function ConversationNotFoundState({ onBack }) {
  return (
    <StateCard
      action={{ label: "Voltar às conversas", onPress: onBack }}
      description="Ela pode ter sido encerrada ou você não participa mais dela."
      icon="search"
      title="Conversa não encontrada"
    />
  );
}

/** O estado de falha certo para `loadFailureOf(error)`. */
export function ChatLoadFailure({
  failure,
  errorTitle,
  errorDescription,
  offlineDescription,
  onRetry,
  onBack,
}) {
  if (failure === LOAD_FAILURE.OFFLINE) {
    return <ChatOfflineState description={offlineDescription} onRetry={onRetry} />;
  }
  if (failure === LOAD_FAILURE.NOT_FOUND) return <ConversationNotFoundState onBack={onBack} />;

  return <ChatErrorState description={errorDescription} onRetry={onRetry} title={errorTitle} />;
}
