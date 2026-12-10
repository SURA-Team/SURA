// Pop-ups de Propriedades com o texto dos frames e do Conteúdo e Mensagens de
// Estrutura Organizacional. Cada um é o objeto de props do `AppModal`, sem
// `visible` nem `onRequestClose`, que ficam com a tela.

import { BUTTON_STYLES } from "@/components/ui/Button";
import { colors } from "@/theme";

/** PROP 07, 07.1 e 07.2: o servidor recusou com `FORBIDDEN`. */
export function forbiddenDialog(action) {
  return {
    iconName: "alert",
    title: "Sem permissão para esta ação",
    description: `Seu perfil não permite ${action} propriedades. Fale com o administrador do SURA.`,
    primaryAction: { label: "Entendi" },
  };
}

/**
 * PROP 03.1. A confirmação não se fecha sozinha: `onConfirm` decide entre
 * fechar e trocar pelo pop-up da recusa.
 */
export function inactivationConfirmDialog(onConfirm) {
  return {
    iconName: "alert",
    title: "Inativar propriedade?",
    description:
      "Esta propriedade deixa de aparecer nas listas e não recebe novos vínculos. O histórico é mantido.",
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
 * PROP 03.2. "Ver vínculos" fica de fora até a especificação definir o destino
 * (pendência da seção 5.5).
 */
export function inactivationBlockedDialog(description) {
  return {
    iconName: "alert",
    title: "Não é possível inativar",
    description,
    primaryAction: { label: "Entendi" },
  };
}

/** `PROPERTY_ALREADY_INACTIVE` (seção 4.4 das Mensagens). */
export const ALREADY_INACTIVE_DIALOG = Object.freeze({
  iconName: "alert",
  title: "Propriedade já inativa",
  description: "Esta propriedade já está inativa. Atualizamos a tela com a situação atual.",
  primaryAction: { label: "Entendi" },
});

/**
 * PROP 04.6: HTTP 412 `PRECONDITION_FAILED` (ADR-017). Nada foi salvo, e a
 * tela já recarregou a versão atual antes de abrir o pop-up: "Recarregar versão
 * atual" só o fecha. "Ver alterações" troca o pop-up pelo `changesDialog`, por
 * isso não fecha sozinho.
 */
export function conflictDialog({ onShowChanges, subject = "esta propriedade" }) {
  return {
    iconName: "alert",
    title: "Edição em conflito",
    description: `Outra pessoa atualizou ${subject} enquanto você editava. Suas alterações não foram salvas e nada foi sobrescrito.`,
    primaryAction: {
      label: "Ver alterações",
      onPress: onShowChanges,
      closeOnPress: false,
    },
    secondaryAction: { label: "Recarregar versão atual" },
  };
}

/**
 * O que a outra pessoa mudou (seção 4.3 da especificação de UX/UI). O texto não
 * está nos frames nem no Conteúdo e Mensagens: é provisório.
 */
export function changesDialog(changedLabels) {
  return {
    iconName: "alert",
    title: "O que mudou",
    description:
      changedLabels.length > 0
        ? `Campos alterados pela outra pessoa: ${changedLabels.join(", ")}. A tela já mostra a versão atual.`
        : "A tela já mostra a versão atual da propriedade.",
    primaryAction: { label: "Entendi" },
  };
}

/**
 * PROP 06.1: aviso de alcance antes de salvar. Não se fecha sozinho: `onApply`
 * decide entre fechar e trocar pelo pop-up da recusa.
 */
export function typeSectorsReachDialog(typeLabel, onApply) {
  return {
    iconName: "alert",
    title: `Alterar o tipo ${typeLabel}?`,
    description: `Os setores marcados valem para todas as propriedades do tipo ${typeLabel}. Setores desmarcados deixam de ser oferecidos nelas.`,
    primaryAction: { label: "Aplicar a todas", onPress: onApply, closeOnPress: false },
    secondaryAction: { label: "Cancelar" },
  };
}

/** PROP 06.2: `SECTOR_HAS_LINKED_USERS`. */
export function sectorRemovalBlockedDialog(description) {
  return {
    iconName: "alert",
    title: "Não é possível remover",
    description,
    primaryAction: { label: "Entendi" },
  };
}

/** PROP 04.8. */
export function discardChangesDialog(onDiscard) {
  return {
    iconName: "alert",
    title: "Descartar alterações?",
    description:
      "Você fez alterações que ainda não foram salvas. Se sair agora, elas serão perdidas.",
    primaryAction: {
      label: "Descartar",
      buttonStyle: BUTTON_STYLES.DANGER,
      onPress: onDiscard,
    },
    secondaryAction: { label: "Continuar editando" },
  };
}

/** PROP 04.7. */
export function removePhotoDialog(onRemove) {
  return {
    iconName: "alert",
    title: "Remover foto?",
    description:
      "A foto deixará de aparecer nos detalhes da propriedade. Você poderá enviar outra depois.",
    primaryAction: {
      label: "Remover foto",
      buttonStyle: BUTTON_STYLES.DANGER,
      onPress: onRemove,
    },
    secondaryAction: { label: "Cancelar" },
  };
}

/**
 * Cadastro concluído (PROP 02.8 revisado, TASK-ORG-030): vincular os setores,
 * ver a propriedade ou cadastrar outra.
 */
export function createdDialog(name, { onLinkSectors, onShowProperty, onCreateAnother }) {
  return {
    iconName: "confirmed",
    title: `${name} cadastrada!`,
    description:
      "Ela já aparece na lista. Próximo passo: vincular os setores para começar a receber colaboradores.",
    primaryAction: { label: "Vincular setores agora", onPress: onLinkSectors },
    secondaryAction: { label: "Ver propriedade", onPress: onShowProperty },
    tertiaryAction: { label: "Cadastrar outra propriedade", onPress: onCreateAnother },
  };
}

/**
 * Confirmação da reativação (PROP 13.18 a 13.23, SPEC-013 T076; TASK-ORG-024).
 * A lista de responsáveis é da tela, que a passa ao `AppModal` como
 * `children`. "Reativar" fica sempre habilitado: sem ninguém escolhido, a tela
 * mostra o erro do PROP 13.20 sem enviar. Durante o envio, o cartão continua à
 * vista com "Reativando…" (PROP 13.21). Não se fecha sozinha: `onConfirm`
 * decide o pop-up seguinte.
 */
export function activationConfirmDialog({ onConfirm, propertyName }) {
  return {
    iconName: "refresh",
    iconSize: 32,
    iconColor: colors.brand.primary,
    title: propertyName ? `Reativar ${propertyName}?` : "Reativar propriedade?",
    description: "A propriedade volta às listas. Escolha quem será responsável por ela.",
    primaryAction: {
      label: "Reativar",
      loadingLabel: "Reativando…",
      onPress: onConfirm,
      closeOnPress: false,
    },
    secondaryAction: { label: "Cancelar" },
  };
}

/** Reativação sem ninguém escolhido (PROP 13.20). */
export const ACTIVATION_MANAGERS_EMPTY = "Escolha pelo menos um responsável para reativar.";

/** Orientação da lista vazia no pop-up (PROP 13.18). */
export const ACTIVATION_MANAGERS_HINT = "Escolha uma ou mais pessoas; uma delas será a principal.";

/** `PROPERTY_NOT_INACTIVE` (seção 4.6 das Mensagens). */
export const NOT_INACTIVE_DIALOG = Object.freeze({
  iconName: "alert",
  title: "Propriedade não está inativa",
  description:
    "Esta propriedade já está ativa ou em implantação. Atualizamos a tela com a situação atual.",
  primaryAction: { label: "Entendi" },
});

// O `VALIDATION_ERROR` dos responsáveis na reativação usa as mensagens da lista
// (`getManagersFieldMessage`, em `property-form-model.js`), as mesmas do
// cadastro e da edição.
