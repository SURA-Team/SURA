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

/** CARG 02.8, com o texto proposto na seção 3.3 das Mensagens. */
export function jobTitleCreatedDialog(name, { onShowJobTitle, onBackToList }) {
  return {
    iconName: "confirmed",
    title: "Cargo cadastrado",
    description: `${name} foi criado e já aparece na lista de cargos.`,
    primaryAction: { label: "Ver cargo", onPress: onShowJobTitle },
    secondaryAction: { label: "Voltar à lista", onPress: onBackToList },
  };
}

/**
 * Cargo criado, perfis não gravados (seção 7.2 da especificação; ADR-030): o
 * cargo fica sem perfil e não recebe convite até concluir em Vínculos →
 * Cargos. PENDENTE: o texto é definido na TASK-UX-016, e a tela de Vínculos é
 * da TASK-ORG-018; por isso o pop-up indica o caminho, sem abrir a tela.
 */
export function jobTitleRolesNotSavedDialog(name, { onShowJobTitle, onBackToList }) {
  return {
    iconName: "alert",
    title: "Cargo cadastrado sem perfis",
    description: `${name} foi criado, mas os perfis não foram gravados. Conclua em Vínculos → Cargos: enquanto o cargo não tiver perfil, ele não recebe convite.`,
    primaryAction: { label: "Ver cargo", onPress: onShowJobTitle },
    secondaryAction: { label: "Voltar à lista", onPress: onBackToList },
  };
}
