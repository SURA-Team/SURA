// Pop-ups de Setores com o texto dos frames e do Conteúdo e Mensagens de
// Estrutura Organizacional (seções 3 e 5). Cada um é o objeto de props do
// `AppModal`, sem `visible` nem `onRequestClose`, que ficam com a tela.

import { BUTTON_STYLES } from "@/components/ui/Button";
import { conflictDialog } from "@/features/properties/property-dialogs";

/** SET 07, 07.1 e 07.2: o servidor recusou com `FORBIDDEN`. */
export function sectorForbiddenDialog(action) {
  return {
    iconName: "alert",
    title: "Sem permissão para esta ação",
    description: `Seu perfil não permite ${action} setores. Fale com o administrador do SURA.`,
    primaryAction: { label: "Entendi" },
  };
}

/** SET 03.1. Não se fecha sozinho: `onConfirm` decide o pop-up seguinte. */
export function sectorInactivationConfirmDialog(onConfirm) {
  return {
    iconName: "alert",
    title: "Inativar setor?",
    description:
      "Este setor deixa de aparecer nas listas e não recebe novos vínculos. O histórico é mantido.",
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
 * SET 03.2, com o texto da seção 5.2 das Mensagens. "Ver vínculos" fica de fora
 * até a especificação definir o destino.
 */
export const SECTOR_INACTIVATION_BLOCKED_DIALOG = Object.freeze({
  iconName: "alert",
  title: "Não é possível inativar",
  description:
    "Este setor ainda tem colaboradores, convites pendentes, responsabilidades ativas ou tipos de propriedade vinculados. Resolva esses vínculos antes de inativá-lo.",
  primaryAction: { label: "Entendi" },
});

/** `SECTOR_ALREADY_INACTIVE`. Texto provisório, no padrão da propriedade. */
export const SECTOR_ALREADY_INACTIVE_DIALOG = Object.freeze({
  iconName: "alert",
  title: "Setor já inativo",
  description: "Este setor já está inativo. Atualizamos a tela com a situação atual.",
  primaryAction: { label: "Entendi" },
});

/** SET 04.6: HTTP 412 (ADR-017), com o texto da seção 3.5 das Mensagens. */
export function sectorConflictDialog({ onShowChanges }) {
  return conflictDialog({ onShowChanges, subject: "este setor" });
}

/**
 * O que a outra pessoa mudou. PENDENTE na especificação (seção 4.3): como "Ver
 * alterações" apresenta a mudança. O texto é provisório.
 */
export function sectorChangesDialog(changedLabels) {
  return {
    iconName: "alert",
    title: "O que mudou",
    description:
      changedLabels.length > 0
        ? `Campos alterados pela outra pessoa: ${changedLabels.join(", ")}. A tela já mostra a versão atual.`
        : "A tela já mostra a versão atual do setor.",
    primaryAction: { label: "Entendi" },
  };
}

/** SET 02.8 (seção 3.3 das Mensagens). */
export function sectorCreatedDialog(name, { onLinkProperties, onShowSector, onCreateAnother }) {
  // Ações do frame SET 02.8 (clarificação da SPEC-006 de 2026-11-27); título e
  // texto das Mensagens.
  return {
    iconName: "confirmed",
    title: "Setor cadastrado",
    description: `${name} foi criado e já aparece na lista de setores.`,
    primaryAction: { label: "Vincular a propriedades", onPress: onLinkProperties },
    secondaryAction: { label: "Ver setor", onPress: onShowSector },
    tertiaryAction: { label: "Cadastrar outro setor", onPress: onCreateAnother },
  };
}

/**
 * Confirmação da reativação (seção 5.4 das Mensagens; TASK-ORG-024). Não se
 * fecha sozinha: `onConfirm` decide o pop-up seguinte.
 */
export function sectorActivationConfirmDialog(onConfirm) {
  return {
    iconName: "alert",
    title: "Reativar setor?",
    description:
      "Este setor volta a ficar ativo e pode receber novos vínculos. Os vínculos anteriores com propriedades, usuários e responsáveis não são restaurados.",
    primaryAction: { label: "Reativar", onPress: onConfirm, closeOnPress: false },
    secondaryAction: { label: "Cancelar" },
  };
}

/** `SECTOR_ALREADY_ACTIVE` (seção 5.4 das Mensagens). */
export const SECTOR_ALREADY_ACTIVE_DIALOG = Object.freeze({
  iconName: "alert",
  title: "Setor já ativo",
  description: "Este setor já está ativo. Atualizamos a tela com a situação atual.",
  primaryAction: { label: "Entendi" },
});
