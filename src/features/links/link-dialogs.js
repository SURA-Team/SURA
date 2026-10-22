import { BUTTON_STYLES } from "@/components/ui/Button";

// Pop-ups do menu Vínculos, com os textos do Conteúdo e Mensagens — Vínculos
// (seções 3 e 5.1). Cada função devolve as props do `AppModal`.

/**
 * Alterações salvas (VINC 09.1 a 09.4). Em Cargos, `description` diz qual das
 * duas gravações foi salva (seção 3.2).
 */
export function savedDialog(description = "As alterações foram salvas e registradas.") {
  return {
    iconName: "confirmed",
    title: "Alterações salvas",
    description,
    primaryAction: { label: "Fechar" },
  };
}

/** Descartar alterações (VINC 10.1 a 10.4). */
export function discardChangesDialog(onDiscard) {
  return {
    iconName: "alert",
    title: "Descartar alterações?",
    description: "Você tem alterações não salvas. Se sair agora, elas serão perdidas.",
    primaryAction: {
      label: "Descartar",
      buttonStyle: BUTTON_STYLES.DANGER,
      onPress: onDiscard,
    },
    secondaryAction: { label: "Continuar editando" },
  };
}

/**
 * Falta de permissão na gravação (seção 3.1), sem o nome técnico da permissão
 * (ADR-019). `subject`: "os setores do tipo", "os cargos do setor"…
 */
export function forbiddenDialog(subject) {
  return {
    iconName: "alert",
    title: "Sem permissão para esta ação",
    description: `Seu perfil não permite alterar ${subject}. Fale com o administrador do SURA.`,
    primaryAction: { label: "Entendi" },
  };
}

/** Retirada bloqueada de cargo do setor (VINC 12.2): `{ title, description }`. */
export function blockedRemovalDialog({ title, description }) {
  return {
    iconName: "alert",
    title,
    description,
    primaryAction: { label: "Entendi" },
  };
}
