// Pop-ups de Cargos com o texto dos frames e do Conteúdo e Mensagens de
// Estrutura Organizacional (seções 3 e 6). Cada um é o objeto de props do
// `AppModal`, sem `visible` nem `onRequestClose`, que ficam com a tela. O cargo
// não tem controle otimista, então não há pop-up de conflito (TASK-DOC-042).

import { BUTTON_STYLES } from "@/components/ui/Button";

/** CARG 07, 07.1 e 07.2: o servidor recusou com `FORBIDDEN`. */
export function jobTitleForbiddenDialog(action) {
  return {
    iconName: "alert",
    title: "Sem permissão para esta ação",
    description: `Seu perfil não permite ${action} cargos. Fale com o administrador do SURA.`,
    primaryAction: { label: "Entendi" },
  };
}

/**
 * CARG 04.3 da página REVIEW TELAS (TASK-ORG-044): sair da edição com
 * alterações não salvas. O frame diz "Sim, descartar", e não o "Descartar" do
 * pop-up compartilhado de propriedades e setores.
 */
export function jobTitleDiscardChangesDialog(onDiscard) {
  return {
    iconName: "alert",
    title: "Descartar alterações?",
    description:
      "Você fez alterações que ainda não foram salvas. Se sair agora, elas serão perdidas.",
    primaryAction: {
      label: "Sim, descartar",
      buttonStyle: BUTTON_STYLES.DANGER,
      onPress: onDiscard,
    },
    secondaryAction: { label: "Continuar editando" },
  };
}

/** CARG 03.1. Não se fecha sozinho: `onConfirm` decide o pop-up seguinte. */
export function jobTitleInactivationConfirmDialog(onConfirm) {
  return {
    iconName: "alert",
    title: "Inativar cargo?",
    description:
      "Este cargo deixa de aparecer nas listas e não pode ser atribuído a novos colaboradores. O histórico é mantido.",
    primaryAction: {
      label: "Inativar",
      buttonStyle: BUTTON_STYLES.DANGER,
      onPress: onConfirm,
      closeOnPress: false,
    },
    secondaryAction: { label: "Cancelar" },
  };
}

/**
 * CARG 03.2. "Ver vínculos" fica de fora até a especificação definir o
 * destino.
 */
export function jobTitleInactivationBlockedDialog(description) {
  return {
    iconName: "alert",
    title: "Não é possível inativar",
    description,
    primaryAction: { label: "Entendi" },
  };
}

/** `JOB_TITLE_ALREADY_INACTIVE`. Texto provisório, no padrão da propriedade. */
export const JOB_TITLE_ALREADY_INACTIVE_DIALOG = Object.freeze({
  iconName: "alert",
  title: "Cargo já inativo",
  description: "Este cargo já está inativo. Atualizamos a tela com a situação atual.",
  primaryAction: { label: "Entendi" },
});

/**
 * CARG 02.8, com o texto proposto na seção 3.3 das Mensagens. "Cadastrar outro
 * cargo" reabre o formulário vazio (SPEC-007, D9).
 */
export function jobTitleCreatedDialog(name, { onShowJobTitle, onBackToList, onCreateAnother }) {
  return {
    iconName: "confirmed",
    title: "Cargo cadastrado",
    description: `${name} foi criado e já aparece na lista de cargos.`,
    primaryAction: { label: "Ver cargo", onPress: onShowJobTitle },
    secondaryAction: { label: "Voltar à lista", onPress: onBackToList },
    tertiaryAction: { label: "Cadastrar outro cargo", onPress: onCreateAnother },
  };
}

/**
 * Cargo criado, perfis não gravados (VINC 07.5; seção 6.3 do Conteúdo e
 * Mensagens — Vínculos; ADR-030): o cargo fica sem perfil e não recebe convite
 * até concluir em Vínculos → Cargos, que "Ir para Vínculos" abre.
 */
export function jobTitleRolesNotSavedDialog({ onGoToLinks, onBackToList }) {
  return {
    iconName: "alert",
    title: "Perfis não gravados",
    description:
      "O cargo foi cadastrado, mas os perfis não foram gravados. Conclua em Vínculos → Cargos.",
    primaryAction: { label: "Ir para Vínculos", onPress: onGoToLinks },
    secondaryAction: { label: "Agora não", onPress: onBackToList },
  };
}

/**
 * Confirmação da reativação (seção 6.4 das Mensagens; TASK-ORG-024). Não se
 * fecha sozinha: `onConfirm` decide o pop-up seguinte.
 */
export function jobTitleActivationConfirmDialog(onConfirm) {
  return {
    iconName: "alert",
    title: "Reativar cargo?",
    description:
      "Este cargo volta a ficar ativo e pode ser atribuído a novos colaboradores. Os colaboradores que o ocupavam não voltam a ele.",
    primaryAction: { label: "Reativar", onPress: onConfirm, closeOnPress: false },
    secondaryAction: { label: "Cancelar" },
  };
}

/** `JOB_TITLE_ALREADY_ACTIVE` (seção 6.4 das Mensagens). */
export const JOB_TITLE_ALREADY_ACTIVE_DIALOG = Object.freeze({
  iconName: "alert",
  title: "Cargo já ativo",
  description: "Este cargo já está ativo. Atualizamos a tela com a situação atual.",
  primaryAction: { label: "Entendi" },
});
