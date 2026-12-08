// Pop-ups de Propriedades com o texto dos frames e do Conteúdo e Mensagens de
// Estrutura Organizacional. Cada um é o objeto de props do `AppModal`, sem
// `visible` nem `onRequestClose`, que ficam com a tela.

import { BUTTON_STYLES } from "@/components/ui/Button";

/** PROP 07, 07.1 e 07.2: o servidor recusou com `FORBIDDEN`. */
export function forbiddenDialog(action) {
  return {
    iconName: "alert",
    title: "Sem permissão para esta ação",
    description: `Seu perfil não permite ${action} propriedades. Fale com o administrador do SURA.`,
    primaryAction: { label: "Entendi" },
  };
}

/** Itens da caixa do PROP 03.1, mostrados por `InactivationImpacts`. */
export const INACTIVATION_IMPACTS = Object.freeze({
  NO_ACTIVE_COLLABORATORS: "Nenhum colaborador ativo vinculado",
  HISTORY_KEPT: "Histórico mantido · dá para reativar depois",
});

/**
 * PROP 03.1, com o texto do frame da página REVIEW TELAS (DEC-049, q1). A
 * confirmação não se fecha sozinha: `onConfirm` decide entre fechar e trocar
 * pelo pop-up da recusa.
 *
 * "Nenhum colaborador ativo vinculado" só aparece quando a contagem de
 * colaboradores é zero: com colaboradores, ou sem a contagem (Serviço de
 * Usuários fora), o app não sabe se a frase é verdadeira, e quem decide é o
 * servidor, com o bloqueio do PROP 03.2.
 */
export function inactivationConfirmDialog(name, onConfirm, { collaboratorsCount } = {}) {
  return {
    iconName: "alert",
    title: `Inativar ${name}?`,
    description: "Ela deixa de aparecer nas listas e não recebe novos vínculos.",
    impacts: [
      ...(collaboratorsCount === 0 ? [INACTIVATION_IMPACTS.NO_ACTIVE_COLLABORATORS] : []),
      INACTIVATION_IMPACTS.HISTORY_KEPT,
    ],
    primaryAction: {
      label: "Sim, inativar",
      buttonStyle: BUTTON_STYLES.DANGER,
      onPress: onConfirm,
      closeOnPress: false,
    },
    secondaryAction: { label: "Manter ativa" },
  };
}

/**
 * PROP 03.2. "Ver colaboradores" abre a tela de usuários filtrada pela
 * propriedade, e "Entendi" fecha (DOC-066, a12 e a13; SPEC-005, D9).
 */
export function inactivationBlockedDialog(description, { onShowCollaborators } = {}) {
  return {
    iconName: "alert",
    title: "Não é possível inativar",
    description,
    primaryAction: { label: "Ver colaboradores", onPress: onShowCollaborators },
    secondaryAction: { label: "Entendi" },
  };
}

/**
 * PROP 03.3: inativação concluída (SPEC-005, história 3, cenário 6). "Ver
 * propriedades" volta à lista; fechar mantém o detalhe, já com a situação
 * inativa.
 */
export function inactivatedDialog(name, { onShowProperties } = {}) {
  return {
    iconName: "confirmed",
    title: "Propriedade inativada",
    description: `${name} foi inativada e não aparece mais nas listas ativas.`,
    primaryAction: { label: "Ver propriedades", onPress: onShowProperties },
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
 * "Ver alterações" (seção 4.3 da especificação de UX/UI; SPEC-005, D10): os
 * campos que a outra pessoa mudou, com o valor anterior e o novo
 * (`describePropertyChanges`). Na edição, oferece revisar as próprias mudanças
 * sobre a versão atual ou descartá-las. O texto não está nos frames nem no
 * Conteúdo e Mensagens: é provisório.
 */
export function changesDialog(changes, { onReview, onDiscard } = {}) {
  const lines = changes.map((change) =>
    change.summary ?? `${change.label}: ${change.before} → ${change.after}`,
  );
  const description =
    lines.length > 0
      ? ["Campos alterados pela outra pessoa:", ...lines].join("\n")
      : "A tela já mostra a versão atual da propriedade.";

  // Sem rascunho a revisar, como no conflito da inativação, só informa.
  if (!onReview) {
    return {
      iconName: "alert",
      title: "O que mudou",
      description,
      primaryAction: { label: "Entendi" },
    };
  }

  // PENDENTE UX/UI (SPEC-005, FR-021): título e escolhas provisórios, até a
  // UX/UI definir o frame de "Ver alterações".
  return {
    iconName: "alert",
    title: "Ver alterações",
    description,
    primaryAction: { label: "Revisar sobre a versão atual", onPress: onReview },
    secondaryAction: { label: "Descartar minhas alterações", onPress: onDiscard },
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

/**
 * "Descartar alterações?" compartilhado com setores e cargos. Na edição da
 * propriedade vale o `propertyEditDiscardChangesDialog` (PROP 04.8).
 */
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

/**
 * PROP 04.8, com o botão do frame da página REVIEW TELAS (DEC-049, q1), como o
 * `jobTitleDiscardChangesDialog` dos cargos.
 */
export function propertyEditDiscardChangesDialog(onDiscard) {
  const dialog = discardChangesDialog(onDiscard);
  return { ...dialog, primaryAction: { ...dialog.primaryAction, label: "Sim, descartar" } };
}

/** PROP 04.7, com os botões do frame da página REVIEW TELAS (DEC-049, q1). */
export function removePhotoDialog(onRemove) {
  return {
    iconName: "alert",
    title: "Remover foto?",
    description:
      "A foto deixará de aparecer nos detalhes da propriedade. Você poderá enviar outra depois.",
    primaryAction: {
      label: "Sim, remover foto",
      buttonStyle: BUTTON_STYLES.DANGER,
      onPress: onRemove,
    },
    secondaryAction: { label: "Manter foto" },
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
 * Confirmação da reativação (seção 4.6 das Mensagens; TASK-ORG-024). O campo
 * "Responsável" é da tela, que o passa ao `AppModal` como `children`;
 * "Reativar" fica desabilitado até a escolha (`canConfirm`). Não se fecha
 * sozinha: `onConfirm` decide o pop-up seguinte.
 */
export function activationConfirmDialog({ onConfirm, canConfirm }) {
  return {
    iconName: "alert",
    title: "Reativar propriedade?",
    description:
      "Esta propriedade volta a ficar ativa e pode receber novos vínculos. Os responsáveis, usuários e convites anteriores não são restaurados. Escolha quem será o responsável pela propriedade.",
    primaryAction: {
      label: "Reativar",
      onPress: onConfirm,
      closeOnPress: false,
      disabled: !canConfirm,
    },
    secondaryAction: { label: "Cancelar" },
  };
}

/** `PROPERTY_NOT_INACTIVE` (seção 4.6 das Mensagens). */
export const NOT_INACTIVE_DIALOG = Object.freeze({
  iconName: "alert",
  title: "Propriedade não está inativa",
  description:
    "Esta propriedade já está ativa. Atualizamos a tela com a situação atual.",
  primaryAction: { label: "Entendi" },
});

/** `VALIDATION_ERROR` em `managerId`, no campo Responsável (seção 4.6). */
export const INVALID_ACTIVATION_MANAGER_MESSAGE =
  "Escolha um responsável válido para a propriedade.";
