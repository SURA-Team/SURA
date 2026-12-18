// Pop-ups de Propriedades com o texto dos frames e do Conteúdo e Mensagens de
// Estrutura Organizacional. Cada um é o objeto de props do `AppModal`, sem
// `visible` nem `onRequestClose`, que ficam com a tela.

import { BUTTON_STYLES } from "@/components/ui/Button";
import { colors } from "@/theme";

/** PROP 05.27 e 05.42: o servidor recusou com `FORBIDDEN`. */
export function forbiddenDialog(action) {
  return {
    iconName: "alert",
    title: "Sem permissão para esta ação",
    description: `Você não tem permissão para ${action} propriedades. Fale com o administrador do SURA.`,
    primaryAction: { label: "Entendi" },
  };
}

/** Itens fixos da caixa do PROP 05.20, mostrados por `InactivationImpacts`. */
export const INACTIVATION_IMPACTS = Object.freeze({
  NO_ACTIVE_COLLABORATORS: "Nenhum colaborador ativo nela",
  HISTORY_KEPT: "Histórico mantido · dá para reativar depois",
});

/**
 * PROP 05.20, com "Inativando…" no botão durante o envio (PROP 05.22). A
 * confirmação não se fecha sozinha: `onConfirm` decide entre fechar e trocar
 * pelo pop-up da recusa. Sem a contagem de convites antes da ação (o contrato
 * ainda não tem a consulta prévia), o PROP 05.21 não é usado (SPEC-005).
 *
 * "Nenhum colaborador ativo nela" só aparece quando a contagem de
 * colaboradores é zero: com colaboradores, ou sem a contagem (Serviço de
 * Usuários fora), o app não sabe se a frase é verdadeira, e quem decide é o
 * servidor, com o bloqueio do PROP 05.23.
 */
export function inactivationConfirmDialog(name, onConfirm, { collaboratorsCount } = {}) {
  return {
    iconName: "alert",
    title: `Inativar ${name}?`,
    description: "Ela sai das listas e não recebe novas pessoas nem setores.",
    impacts: [
      ...(collaboratorsCount === 0 ? [INACTIVATION_IMPACTS.NO_ACTIVE_COLLABORATORS] : []),
      INACTIVATION_IMPACTS.HISTORY_KEPT,
    ],
    primaryAction: {
      label: "Sim, inativar propriedade",
      loadingLabel: "Inativando…",
      buttonStyle: BUTTON_STYLES.DANGER,
      onPress: onConfirm,
      closeOnPress: false,
    },
    secondaryAction: { label: "Manter ativa" },
  };
}

/**
 * PROP 05.23. O texto e a caixa vêm de `describeInactivationBlock`. "Ver
 * colaboradores" abre a tela de usuários filtrada pela propriedade, e
 * "Entendi" fecha (DOC-066, a12 e a13; SPEC-005, D9).
 */
export function inactivationBlockedDialog(
  { description, impacts },
  { onShowCollaborators } = {},
) {
  return {
    iconName: "alert",
    title: "Não é possível inativar",
    description,
    impacts,
    primaryAction: { label: "Ver colaboradores", onPress: onShowCollaborators },
    secondaryAction: { label: "Entendi" },
  };
}

/**
 * PROP 05.24: inativação concluída (SPEC-005, história 3, cenário 6), sem o
 * número de convites cancelados até a SPEC-010 entregá-lo (DEC-061 q1). "Ver
 * propriedades" volta à lista; fechar mantém o detalhe, já com a situação
 * inativa.
 */
export function inactivatedDialog(name, { onShowProperties } = {}) {
  return {
    iconName: "confirmed",
    title: "Propriedade inativada",
    description: `${name} foi inativada e não aparece mais nas listas de propriedades ativas.`,
    primaryAction: { label: "Ver propriedades", onPress: onShowProperties },
  };
}

/**
 * `PROPERTY_ALREADY_INACTIVE` (PROP 05.25): a tela recarrega a situação e
 * mostra este aviso no detalhe, sem pop-up.
 */
export const ALREADY_INACTIVE_NOTICE = "Esta propriedade já estava inativa. Atualizamos a situação.";

/**
 * PROP 05.26: HTTP 412 na inativação. Nada foi inativado, e a tela já
 * recarregou a versão atual: "Carregar a versão mais nova" só fecha.
 */
export const INACTIVATION_CONFLICT_DIALOG = Object.freeze({
  iconName: "alert",
  title: "A propriedade mudou",
  description:
    "Outra pessoa alterou esta propriedade depois que você abriu a tela. Nada foi inativado.",
  primaryAction: { label: "Carregar a versão mais nova" },
  secondaryAction: { label: "Cancelar" },
});

/**
 * PROP 05.28: o serviço não respondeu. Nada foi alterado; "Tentar novamente"
 * repete a inativação (`onRetry` decide o pop-up seguinte).
 */
export function inactivationUnavailableDialog(onRetry) {
  return {
    iconName: "error",
    title: "Não foi possível inativar agora",
    description: "O sistema não respondeu. Nada foi alterado. Tente novamente em alguns instantes.",
    primaryAction: { label: "Tentar novamente", onPress: onRetry, closeOnPress: false },
    secondaryAction: { label: "Cancelar" },
  };
}

/**
 * PROP 05.39: HTTP 412 `PRECONDITION_FAILED` na edição (ADR-017). Nada foi
 * salvo, e o formulário continua como estava até a escolha, que lê a versão
 * atual: "Ver alterações" abre a comparação (HIST 12.22), e "Carregar a versão
 * mais nova" recomeça o formulário a partir dela.
 */
export function propertyEditConflictDialog({ onShowChanges, onLoadLatest }) {
  return {
    iconName: "alert",
    title: "Outra pessoa salvou antes de você",
    description:
      "Outra pessoa mudou esta propriedade enquanto você editava. Suas mudanças ainda não foram salvas.",
    primaryAction: { label: "Ver alterações", onPress: onShowChanges },
    secondaryAction: { label: "Carregar a versão mais nova", onPress: onLoadLatest },
  };
}

/**
 * HIST 12.24: "Descartar minhas alterações" em "Ver alterações". `onDiscard`
 * fecha a edição, e o detalhe mostra a versão atual.
 */
export function propertyEditDiscardDraftDialog(onDiscard) {
  return {
    iconName: "alert",
    title: "Descartar suas alterações?",
    description:
      "A edição será fechada e você verá a versão atual da propriedade. O que você mudou será perdido.",
    primaryAction: {
      label: "Sim, descartar",
      buttonStyle: BUTTON_STYLES.DANGER,
      onPress: onDiscard,
    },
    secondaryAction: { label: "Voltar" },
  };
}

/**
 * Conflito de edição compartilhado com setores e com a reativação da
 * propriedade, que não têm frame na SPEC-005: HTTP 412 `PRECONDITION_FAILED`
 * (ADR-017). Nada foi salvo, e a tela já recarregou a versão atual antes de
 * abrir o pop-up: "Recarregar versão atual" só o fecha. "Ver alterações" troca
 * o pop-up pelo `changesDialog`, por isso não fecha sozinho. A edição e a
 * inativação da propriedade usam os pop-ups dos PROP 05.39 e 05.26.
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
 * "O que mudou" no conflito da reativação: os campos que a outra pessoa mudou,
 * com o valor anterior e o novo (`describePropertyChanges`). Na edição, a
 * mesma lista é a tela "Ver alterações" (HIST 12.22; `PropertyChangesView`).
 */
export function changesDialog(changes) {
  const lines = changes.map((change) =>
    change.summary ?? `${change.label}: ${change.before} → ${change.after}`,
  );
  const description =
    lines.length > 0
      ? ["Campos alterados pela outra pessoa:", ...lines].join("\n")
      : "A tela já mostra a versão atual da propriedade.";

  return {
    iconName: "alert",
    title: "O que mudou",
    description,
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
 * PROP 05.41, com o botão "Sim, descartar" (DEC-049, q1), como o
 * `jobTitleDiscardChangesDialog` dos cargos.
 */
export function propertyEditDiscardChangesDialog(onDiscard) {
  const dialog = discardChangesDialog(onDiscard);
  return { ...dialog, primaryAction: { ...dialog.primaryAction, label: "Sim, descartar" } };
}

/** PROP 05.46. */
export function removePhotoDialog(onRemove) {
  return {
    iconName: "alert",
    title: "Remover foto?",
    description: "A foto sai dos detalhes da propriedade. Você pode enviar outra depois.",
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
    "Esta propriedade já está ativa. Atualizamos a tela com a situação atual.",
  primaryAction: { label: "Entendi" },
});

// O `VALIDATION_ERROR` dos responsáveis na reativação usa as mensagens da lista
// (`getManagersFieldMessage`, em `property-form-model.js`), as mesmas do
// cadastro e da edição.
