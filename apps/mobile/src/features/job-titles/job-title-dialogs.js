// Pop-ups de Cargos com o texto dos frames e do Conteúdo e Mensagens de
// Estrutura Organizacional (seções 3 e 6). Cada um é o objeto de props do
// `AppModal`, sem `visible` nem `onRequestClose`, que ficam com a tela. O cargo
// não tem controle otimista, então não há pop-up de conflito (TASK-DOC-042).

import { APP_MODAL_APPEARANCES } from "@/components/ui/AppModal";
import { BUTTON_STYLES } from "@/components/ui/Button";
import {
  IMPACT_ICONS,
  activePeopleText,
  destructiveAction,
  impactUnavailableDialog,
  invitationsEffectRows,
  toCount,
} from "@/features/impact/impact-messages";
import { HISTORY_KEPT_TEXT } from "@/features/properties/property-dialogs";
import { colors, fontVariants } from "@/theme";

// Ícone de 32 num disco colorido e título em Inter, como nos pop-ups dos
// frames (CARG 07.25 e 07.35 a 07.41). Só os pop-ups de cargo usam.
const DIALOG_TITLE_STYLE = Object.freeze({ ...fontVariants.inter.bold, fontSize: 22, lineHeight: 32 });
const DIALOG_LOOK = Object.freeze({
  iconSize: 32,
  titleStyle: DIALOG_TITLE_STYLE,
  appearance: APP_MODAL_APPEARANCES.FRAME,
});

export const JOB_TITLE_DIALOG_LOOKS = Object.freeze({
  lock: Object.freeze({
    ...DIALOG_LOOK,
    iconName: "lock-dot",
    iconColor: colors.palette.grey[500],
    iconBackground: colors.palette.grey[100],
  }),
  warning: Object.freeze({
    ...DIALOG_LOOK,
    iconName: "alert-triangle",
    iconColor: colors.frames.warningIcon,
    iconBackground: colors.frames.warningSurface,
    // CARG 07.37: durante "Inativando…", o ícone de carregando em disco lilás.
    loadingLook: Object.freeze({
      iconName: "loader",
      iconColor: colors.brand.primary,
      iconBackground: colors.palette.primary[50],
    }),
  }),
  error: Object.freeze({
    ...DIALOG_LOOK,
    iconName: "x-circle",
    iconColor: colors.frames.error,
    iconBackground: colors.frames.errorSurface,
  }),
  refresh: Object.freeze({
    ...DIALOG_LOOK,
    iconName: "refresh",
    iconColor: colors.brand.primary,
    iconBackground: colors.palette.primary[50],
  }),
});

/**
 * Mensagens das confirmações de inativação (seção 6.2 das Mensagens) e de
 * reativação (seção 6.4). O bloco de ações do detalhe as usa como explicação
 * do efeito, para o mesmo efeito ter um só texto (DEC-031 q2 e DEC-029 q2).
 */
export const JOB_TITLE_INACTIVATION_MESSAGE =
  "Este cargo deixa de aparecer nas listas e não pode ser atribuído a novos colaboradores. O histórico é mantido.";
export const JOB_TITLE_ACTIVATION_MESSAGE =
  "Este cargo volta a ficar ativo e pode ser atribuído a novos colaboradores. Os colaboradores que o ocupavam não voltam a ele.";

/**
 * CARG 07.25 e 07.35: sem permissão para cadastrar, editar ou inativar. O
 * cadeado é o dos frames; o texto é o da seção 3.1 das Mensagens.
 */
export function jobTitleForbiddenDialog(action) {
  return {
    ...JOB_TITLE_DIALOG_LOOKS.lock,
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
    ...JOB_TITLE_DIALOG_LOOKS.warning,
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

/** Linha dos cargos logo abaixo na confirmação (CARG 10.01); sem cargos, nenhuma (DEC-083 q3). */
export function subordinatesEffectText(count, parentName) {
  const destination = parentName
    ? `a responder ao ${parentName}`
    : "ao topo da hierarquia";

  return count === 1
    ? `O cargo logo abaixo passa ${destination}.`
    : `Os ${count} cargos logo abaixo passam ${destination}.`;
}

/** Linha dos cargos abaixo na caixa "Não impedem" do bloqueio (CARG 10.03). */
export function subordinatesWouldMoveText(count) {
  return count === 1
    ? "1 cargo abaixo passaria a responder ao cargo de cima"
    : `${count} cargos abaixo passariam a responder ao cargo de cima`;
}

/**
 * CARG 10.01 e 10.02: a confirmação com o que a inativação faz além de
 * inativar. Não se fecha sozinha: `onConfirm` decide o pop-up seguinte. Sem
 * convites nem cargos abaixo, só o histórico (CARG 10.02).
 */
export function jobTitleInactivationConfirmDialog(
  onConfirm,
  { pendingInvitationsCount = 0, subordinatesCount = 0, parentName = null } = {},
) {
  const subordinates = toCount(subordinatesCount);
  const rows = [
    ...invitationsEffectRows(pendingInvitationsCount),
    ...(subordinates > 0
      ? [{ icon: "arrow-down", text: subordinatesEffectText(subordinates, parentName) }]
      : []),
    { icon: IMPACT_ICONS.HISTORY, text: HISTORY_KEPT_TEXT },
  ];

  return {
    ...JOB_TITLE_DIALOG_LOOKS.warning,
    title: "Inativar cargo?",
    description:
      "Este cargo sai das listas e não pode ser dado a novos colaboradores. O histórico fica guardado.",
    sections: [{ rows }],
    primaryAction: destructiveAction("Sim, inativar cargo", onConfirm),
    secondaryAction: { label: "Manter ativo" },
  };
}

/**
 * CARG 10.03: o bloqueio por ocupantes, com "O que impede" e "Não impedem"
 * (convites e cargos abaixo, também com zero). **Ver colaboradores** abre a
 * lista de usuários filtrada pelo cargo.
 */
export function jobTitleInactivationBlockedDialog(details = {}, { onShowUsers } = {}) {
  const users = toCount(details.linkedUsersCount);
  const invitations = toCount(details.effects?.pendingInvitationsCount);
  const subordinates = toCount(details.effects?.subordinatesCount);

  return {
    ...JOB_TITLE_DIALOG_LOOKS.error,
    title: "Não é possível inativar",
    description:
      users === 1
        ? "1 colaborador ativo tem este cargo. Passe essa pessoa para outro cargo antes de inativar."
        : `${users} colaboradores ativos têm este cargo. Passe essas pessoas para outro cargo antes de inativar.`,
    sections: [
      {
        title: "O que impede",
        rows: [
          { icon: IMPACT_ICONS.USERS, iconColor: colors.frames.error, text: activePeopleText(users) },
        ],
      },
      {
        title: "Não impedem",
        rows: [
          {
            icon: IMPACT_ICONS.INVITATIONS,
            text: invitations === 1 ? "1 convite pendente" : `${invitations} convites pendentes`,
          },
          { icon: "arrow-down", text: subordinatesWouldMoveText(subordinates) },
        ],
      },
    ],
    primaryAction: { label: "Ver colaboradores", onPress: onShowUsers },
    secondaryAction: { label: "Entendi" },
  };
}

/**
 * CARG 10.05: serviço indisponível na ação ou falha da consulta prévia. Nada
 * mudou; **Tentar novamente** repete a ação ou a consulta.
 */
export function jobTitleInactivationUnavailableDialog(onRetry) {
  return impactUnavailableDialog(onRetry, { hint: "Tente novamente." });
}

/**
 * `JOB_TITLE_ALREADY_INACTIVE` (CARG 07.41; SPEC-007, D12): outra pessoa
 * inativou o cargo. **Ver situação atual** recarrega o detalhe. Ícone e texto
 * de apoio do frame.
 */
export function jobTitleAlreadyInactiveDialog({ onShowCurrent }) {
  return {
    ...JOB_TITLE_DIALOG_LOOKS.refresh,
    title: "Este cargo já foi inativado",
    description: "Outra pessoa inativou o cargo enquanto você confirmava. Veja como ele está agora.",
    primaryAction: { label: "Ver situação atual", onPress: onShowCurrent },
  };
}

/**
 * Cargo cadastrado (CARG 07.18): cartão na própria página, no lugar do
 * formulário (resposta da UX/UI de 2026-12-10), com o resumo de perfis e
 * situação, sem setor e sem código. O texto é o da seção 3.3 das Mensagens
 * (tabela de divergências da spec).
 */
export function jobTitleCreatedResult(
  name,
  roleNames,
  { onShowJobTitle, onBackToList, onCreateAnother },
) {
  return {
    iconName: "confirmed",
    tone: "success",
    title: "Cargo cadastrado",
    description: `${name} foi criado e já aparece na lista de cargos.`,
    summary: [
      { label: roleNames.length === 1 ? "Perfil" : "Perfis", value: roleNames.join(", ") },
      { label: "Situação", value: "Ativo" },
    ],
    primaryAction: { label: "Ver cargo", onPress: onShowJobTitle },
    secondaryAction: { label: "Voltar à lista", onPress: onBackToList },
    tertiaryAction: { label: "Cadastrar outro cargo", onPress: onCreateAnother },
  };
}

/**
 * Cargo criado, perfis não gravados (CARG 07.23; SPEC-007, D9; ADR-030): o cargo
 * fica sem perfil e não recebe convite até concluir em Vínculos → Cargos.
 * Cartão na própria página, com o texto do frame (resposta da UX/UI de
 * 2026-12-10, que vale no lugar do da seção 6.3 das Mensagens de Vínculos).
 */
export function jobTitleCreatedWithoutRolesResult(name, { onCompleteInLinks, onShowJobTitle }) {
  return {
    iconName: "alert-triangle",
    tone: "warning",
    title: "Cargo criado sem perfis",
    description: `"${name}" foi cadastrado, mas os perfis não foram salvos. Sem perfil, o cargo não pode ser usado em convites.`,
    primaryAction: { label: "Concluir em Vínculos → Cargos", onPress: onCompleteInLinks },
    secondaryAction: { label: "Ver cargo", onPress: onShowJobTitle },
  };
}

/**
 * Confirmação da reativação (seção 6.4 das Mensagens; TASK-ORG-024). Não se
 * fecha sozinha: `onConfirm` decide o pop-up seguinte.
 */
export function jobTitleActivationConfirmDialog(onConfirm) {
  return {
    ...JOB_TITLE_DIALOG_LOOKS.warning,
    title: "Reativar cargo?",
    description: JOB_TITLE_ACTIVATION_MESSAGE,
    primaryAction: { label: "Reativar", onPress: onConfirm, closeOnPress: false },
    secondaryAction: { label: "Cancelar" },
  };
}

/** `JOB_TITLE_ALREADY_ACTIVE` (seção 6.4 das Mensagens). */
export const JOB_TITLE_ALREADY_ACTIVE_DIALOG = Object.freeze({
  ...JOB_TITLE_DIALOG_LOOKS.warning,
  title: "Cargo já ativo",
  description: "Este cargo já está ativo. Atualizamos a tela com a situação atual.",
  primaryAction: { label: "Entendi" },
});
