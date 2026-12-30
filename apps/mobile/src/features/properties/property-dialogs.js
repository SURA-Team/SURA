// Pop-ups de Propriedades com o texto dos frames e do Conteúdo e Mensagens de
// Estrutura Organizacional. Cada um é o objeto de props do `AppModal`, sem
// `visible` nem `onRequestClose`, que ficam com a tela.

import { BUTTON_STYLES } from "@/components/ui/Button";
import {
  activePeopleText,
  destructiveAction,
  IMPACT_ICON_STYLES,
  IMPACT_ICONS,
  impactUnavailableDialog,
  invitationsEffectRows,
  toCount,
  wouldCancelInvitationsText,
} from "@/features/impact/impact-messages";
import { colors } from "@/theme";

/** PROP 05.27 e 05.42: o servidor recusou com `FORBIDDEN`. */
export function forbiddenDialog(action) {
  return {
    iconName: "alert-triangle",
    title: "Sem permissão para esta ação",
    description: `Você não tem permissão para ${action} propriedades. Fale com o administrador do SURA.`,
    primaryAction: { label: "Entendi" },
  };
}

/**
 * PROP 10.01 e 10.02, no lugar do PROP 05.20 e do 05.21: a caixa de efeitos traz,
 * só com convites pendentes, a quantidade que a consulta prévia informou, e
 * sempre o histórico mantido (SPEC-010, D16). "Inativando…" no botão durante o
 * envio (PROP 05.22). A confirmação não se fecha sozinha: `onConfirm` decide
 * entre fechar e trocar pelo pop-up da recusa.
 */
export function inactivationConfirmDialog(name, onConfirm, { pendingInvitationsCount } = {}) {
  return {
    ...IMPACT_ICON_STYLES.WARNING,
    title: `Inativar ${name}?`,
    description: "A propriedade sai das listas e não recebe novas pessoas nem setores.",
    sections: [
      {
        rows: [
          ...invitationsEffectRows(pendingInvitationsCount),
          { icon: IMPACT_ICONS.HISTORY, text: HISTORY_KEPT_TEXT },
        ],
      },
    ],
    primaryAction: destructiveAction("Sim, inativar propriedade", onConfirm),
    secondaryAction: { label: "Manter ativa" },
  };
}

export const HISTORY_KEPT_TEXT = "Histórico mantido · dá para reativar depois.";

/**
 * PROP 10.03, no lugar do PROP 05.23 e do 03.2: "O que impede" traz só os
 * usuários ativos (`details.linkedUsersCount`) e, à parte, "Ao inativar,
 * também" traz os convites que seriam cancelados
 * (`details.effects.pendingInvitationsCount`), que não impedem. Com zero
 * convites, a segunda caixa não aparece. "Ver colaboradores" abre os
 * colaboradores vinculados, para transferi-los (SPEC-018; DEC-075 q6, que
 * substitui a DOC-066 a13 só para a propriedade), e "Entendi" fecha (DOC-066,
 * a12; SPEC-005, D9).
 */
export function inactivationBlockedDialog(name, details = {}, { onShowCollaborators } = {}) {
  const invitations = toCount(details.effects?.pendingInvitationsCount);

  return {
    ...IMPACT_ICON_STYLES.BLOCKED,
    title: "Não é possível inativar",
    description: `A ${name} ainda tem pessoas ativas. Transfira ou inative essas pessoas antes.`,
    sections: [
      {
        title: "O que impede",
        rows: [
          {
            icon: IMPACT_ICONS.USERS,
            iconColor: colors.frames.error,
            text: activePeopleText(toCount(details.linkedUsersCount)),
          },
        ],
      },
      {
        title: "Ao inativar, também",
        rows:
          invitations > 0
            ? [{ icon: IMPACT_ICONS.INVITATIONS, text: wouldCancelInvitationsText(invitations) }]
            : [],
      },
    ],
    primaryAction: { label: "Ver colaboradores", onPress: onShowCollaborators },
    secondaryAction: { label: "Entendi" },
  };
}

/**
 * PROP 05.24: inativação concluída (SPEC-005, história 3, cenário 6), quando
 * nenhum convite foi cancelado. Com convites cancelados vale o aviso flutuante
 * do PROP 10.04 (SPEC-010, D19). "Ver propriedades" volta à lista; fechar
 * mantém o detalhe, já com a situação inativa.
 */
export function inactivatedDialog(name, { onShowProperties } = {}) {
  return {
    iconName: "check-circle",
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
  iconName: "alert-triangle",
  title: "A propriedade mudou",
  description:
    "Outra pessoa alterou esta propriedade depois que você abriu a tela. Nada foi inativado.",
  primaryAction: { label: "Carregar a versão mais nova" },
  secondaryAction: { label: "Cancelar" },
});

/**
 * PROP 10.05, no lugar do PROP 05.28: o serviço não respondeu na ação ou na
 * consulta prévia. Nada foi alterado e nenhum convite foi cancelado; "Tentar
 * novamente" repete a ação ou a consulta (`onRetry` decide o pop-up seguinte).
 */
export function inactivationUnavailableDialog(onRetry) {
  return impactUnavailableDialog(onRetry);
}

/**
 * PROP 05.39: HTTP 412 `PRECONDITION_FAILED` na edição (ADR-017). Nada foi
 * salvo, e o formulário continua como estava até a escolha, que lê a versão
 * atual: "Ver alterações" abre a comparação (HIST 12.22), e "Carregar a versão
 * mais nova" recomeça o formulário a partir dela.
 */
export function propertyEditConflictDialog({ onShowChanges, onLoadLatest }) {
  return {
    iconName: "alert-triangle",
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
    iconName: "alert-triangle",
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
    iconName: "alert-triangle",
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
    iconName: "alert-triangle",
    title: "O que mudou",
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
    iconName: "alert-triangle",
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
    iconName: "alert-triangle",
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
    iconName: "check-circle",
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
  iconName: "alert-triangle",
  title: "Propriedade não está inativa",
  description:
    "Esta propriedade já está ativa. Atualizamos a tela com a situação atual.",
  primaryAction: { label: "Entendi" },
});

// O `VALIDATION_ERROR` dos responsáveis na reativação usa as mensagens da lista
// (`getManagersFieldMessage`, em `property-form-model.js`), as mesmas do
// cadastro e da edição.
