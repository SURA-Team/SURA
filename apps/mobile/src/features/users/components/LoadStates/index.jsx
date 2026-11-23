import { router } from "expo-router";
import { BUTTON_STYLES } from "@/components/ui/Button";
import EmptyState from "@/components/ui/EmptyState";

/** Falha ao carregar, com "Tentar novamente". */
export function LoadErrorState({ title, onRetry }) {
  return (
    <EmptyState
      action={{ buttonStyle: BUTTON_STYLES.OUTLINE, label: "Tentar novamente", onPress: onRetry }}
      alert
      description="Verifique sua conexão e tente novamente."
      iconName="offline"
      title={title}
    />
  );
}

/**
 * Usuário inexistente ou fora do escopo: a tela não distingue os dois casos
 * (ADR-007 e ADR-019).
 */
export function UserUnavailableState({ onBack }) {
  return (
    <EmptyState
      action={{ buttonStyle: BUTTON_STYLES.OUTLINE, label: "Voltar para usuários", onPress: onBack }}
      alert
      description="Ele pode ter sido removido ou estar fora do seu escopo de acesso."
      iconName="search"
      title="Usuário não encontrado ou sem acesso"
    />
  );
}

/** Sem a permissão da área. */
export function NoAccessState({ title, description }) {
  return (
    <EmptyState
      action={{ label: "Voltar ao início", onPress: () => router.replace("/home") }}
      description={description}
      iconName="lock"
      title={title}
    />
  );
}
