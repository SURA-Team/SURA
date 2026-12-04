import { BUTTON_STYLES } from "@/components/ui/Button";

// Pop-ups do menu Vínculos, com os textos do Conteúdo e Mensagens — Vínculos
// (seções 3 e 5.1) e os rótulos dos frames revisados, adotados pela UX/UI na
// DEC-033 q1, de 2026-12-04 (SPEC-008). Cada função devolve as props do
// `AppModal`.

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

/** Descartar alterações (VINC 10.1 a 10.4), com "Sim, descartar" (DEC-033 q1). */
export function discardChangesDialog(onDiscard) {
  return {
    iconName: "alert",
    title: "Descartar alterações?",
    description: "Você tem alterações não salvas. Se sair agora, elas serão perdidas.",
    primaryAction: {
      label: "Sim, descartar",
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

/**
 * Confirma a troca dos perfis de um cargo que tem mais de um pelo perfil
 * escolhido. Texto provisório, sem frame nem Mensagens. Não se fecha sozinho:
 * `onConfirm` fecha e grava.
 */
export function replaceMultipleRolesDialog(count, onConfirm) {
  return {
    iconName: "alert",
    title: "Trocar os perfis do cargo?",
    description: `O cargo tem ${count} perfis. Ao salvar, os demais deixam de valer para os próximos convites e transferências, e ele fica só com o perfil escolhido.`,
    primaryAction: { label: "Trocar perfis", onPress: onConfirm, closeOnPress: false },
    secondaryAction: { label: "Cancelar" },
  };
}

/**
 * Aviso de alcance antes de gravar os setores do tipo (VINC 14), com o texto
 * sem a quantidade de propriedades (FR-017), pela DEC-033 q1. Não se fecha
 * sozinho: `onSave` decide entre fechar e trocar pelo pop-up da recusa.
 * "Voltar" fecha sem gravar e mantém a seleção.
 */
export function typeSectorsReachDialog(typeLabel, onSave) {
  return {
    iconName: "alert",
    title: "Esta troca vale para todo o tipo",
    description: `Os setores marcados passam a valer em todas as propriedades do tipo ${typeLabel}. Setores desmarcados deixam de ser oferecidos nelas.`,
    primaryAction: { label: "Salvar troca", onPress: onSave, closeOnPress: false },
    secondaryAction: { label: "Voltar" },
  };
}

/**
 * Retirada bloqueada por usuários vinculados (VINC 12.1 e 12.2): o texto de
 * `link-blocked-removal.js`, com "Ver colaboradores" e "Entendi" (DOC-066 b8 e
 * DEC-033 q5). Sem `onShowCollaborators`, só "Entendi".
 */
export function blockedRemovalWithCollaboratorsDialog({ title, description, onShowCollaborators }) {
  return {
    iconName: "alert",
    title,
    description,
    ...(onShowCollaborators
      ? {
          primaryAction: { label: "Ver colaboradores", onPress: onShowCollaborators },
          secondaryAction: { label: "Entendi" },
        }
      : { primaryAction: { label: "Entendi" } }),
  };
}
