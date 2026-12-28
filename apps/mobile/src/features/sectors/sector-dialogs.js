// Pop-ups de Setores com o texto dos frames e do Conteúdo e Mensagens de
// Estrutura Organizacional (seções 3 e 5). Cada um é o objeto de props do
// `AppModal`, sem `visible` nem `onRequestClose`, que ficam com a tela. Só a
// conclusão do cadastro (`sectorCreatedResult`) é um cartão na página.

import { BUTTON_STYLES } from "@/components/ui/Button";
import {
  destructiveAction,
  IMPACT_ICON_STYLES,
  IMPACT_ICONS,
  impactUnavailableDialog,
  invitationsEffectRows,
} from "@/features/impact/impact-messages";
import { HISTORY_KEPT_TEXT, conflictDialog } from "@/features/properties/property-dialogs";
import { getBlockingPropertyTypeNames } from "@/features/sectors/sector-presentation";
import { colors } from "@/theme";

const LINE_BREAK = "\n";

/** SET 07, 07.1 e 07.2: o servidor recusou com `FORBIDDEN`. */
export function sectorForbiddenDialog(action) {
  return {
    iconName: "alert-triangle",
    title: "Sem permissão para esta ação",
    description: `Seu perfil não permite ${action} setores. Fale com o administrador do SURA.`,
    primaryAction: { label: "Entendi" },
  };
}

export const JOB_TITLES_LEAVE_TEXT = "Os cargos saem da lista deste setor e continuam ativos nos demais.";

/**
 * SET 10.01 e 10.02, no lugar do SET 06.42: a caixa de efeitos traz a saída
 * dos cargos da lista, os convites pendentes a cancelar, só com algum, e o
 * histórico mantido (SPEC-010, D16 e D8). "Inativando…" no botão durante o
 * envio (SET 06.43). Não se fecha sozinho: `onConfirm` decide o pop-up
 * seguinte.
 */
export function sectorInactivationConfirmDialog(
  name,
  onConfirm,
  { pendingInvitationsCount } = {},
) {
  return {
    ...IMPACT_ICON_STYLES.WARNING,
    title: `Inativar ${name}?`,
    description: "O setor sai das listas e não recebe novos cargos nem pessoas.",
    sections: [
      {
        rows: [
          { icon: IMPACT_ICONS.JOB_TITLES, text: JOB_TITLES_LEAVE_TEXT },
          ...invitationsEffectRows(pendingInvitationsCount),
          { icon: IMPACT_ICONS.HISTORY, text: HISTORY_KEPT_TEXT },
        ],
      },
    ],
    primaryAction: destructiveAction("Sim, inativar setor", onConfirm),
    secondaryAction: { label: "Manter ativo" },
  };
}

/**
 * SET 10.03, no lugar do SET 06.44: bloqueio só pelo vínculo com tipo de
 * propriedade, com os tipos de `details.propertyTypes` em "O que impede" e sem
 * citar convites, que não impedem. "Abrir Vínculos → Propriedades" leva ao que
 * desfaz o bloqueio (DEC-083 q4), "Ver colaboradores" abre a lista de usuários
 * filtrada pelo setor, e "Entendi" fecha.
 */
export function sectorInactivationBlockedDialog(
  name,
  details = {},
  { onShowCollaborators, onOpenLinks } = {},
) {
  return {
    ...IMPACT_ICON_STYLES.BLOCKED,
    title: "Não é possível inativar",
    description: `O ${name} ainda está nos setores destes tipos de propriedade. Retire-o desses tipos antes de inativar.`,
    blockingTypes: getBlockingPropertyTypeNames(details.propertyTypes),
    primaryAction: { label: "Abrir Vínculos → Propriedades", onPress: onOpenLinks },
    secondaryAction: { label: "Ver colaboradores", onPress: onShowCollaborators },
    tertiaryAction: { label: "Entendi" },
  };
}

/**
 * SET 10.05, no lugar do SET 06.45: o Serviço de Usuários não respondeu na ação
 * ou na consulta prévia. Nada foi alterado e nenhum convite foi cancelado;
 * "Tentar novamente" repete a ação ou a consulta (`onRetry` decide o pop-up
 * seguinte).
 */
export function sectorInactivationUnavailableDialog(onRetry) {
  return impactUnavailableDialog(onRetry);
}

/**
 * SET 06.46: HTTP 412 (ou 428) na inativação. Nada foi inativado, e a tela já
 * recarregou a versão atual: "Ver situação atual" só fecha.
 */
export const SECTOR_INACTIVATION_CONFLICT_DIALOG = Object.freeze({
  iconName: "refresh",
  iconColor: colors.brand.primary,
  title: "Este setor foi alterado",
  description:
    "Outra pessoa mudou o setor enquanto você confirmava. Nada foi inativado. Veja como ele está agora.",
  primaryAction: { label: "Ver situação atual" },
});

/** SET 06.47: o servidor recusou a inativação com `FORBIDDEN`. */
export const SECTOR_INACTIVATION_FORBIDDEN_DIALOG = Object.freeze({
  iconName: "lock",
  iconColor: colors.palette.grey[600],
  title: "Sem permissão para esta ação",
  description: "Você não tem permissão para inativar setores. Fale com o administrador do SURA.",
  primaryAction: { label: "Entendi" },
});

/** `SECTOR_ALREADY_INACTIVE`. Texto provisório, no padrão da propriedade. */
export const SECTOR_ALREADY_INACTIVE_DIALOG = Object.freeze({
  iconName: "alert-triangle",
  title: "Setor já inativo",
  description: "Este setor já está inativo. Atualizamos a tela com a situação atual.",
  primaryAction: { label: "Entendi" },
});

/** SET 04.6: HTTP 412 (ADR-017), com o texto da seção 3.5 das Mensagens. */
export function sectorConflictDialog({ onShowChanges }) {
  return conflictDialog({ onShowChanges, subject: "este setor" });
}

/**
 * "Ver alterações" (seção 4.3 da especificação de UX/UI; SPEC-006, D16): os
 * campos que a outra pessoa mudou, com o valor anterior e o novo
 * (`describeSectorVersionChanges`). Na edição, oferece revisar as próprias
 * mudanças sobre a versão atual ou descartá-las; sem escolhas, só informa.
 *
 * Aprovado pela UX/UI na DEC-029 q6 (item 8 do plano da SPEC-006): cada campo
 * com o valor anterior e o novo e as duas escolhas, como na SPEC-005.
 */
export function sectorChangesDialog(changes, { onReview, onDiscard } = {}) {
  const lines = changes.map((change) => `${change.label}: ${change.before} → ${change.after}`);
  const description =
    lines.length > 0
      ? ["Campos alterados pela outra pessoa:", ...lines].join(LINE_BREAK)
      : "A tela já mostra a versão atual do setor.";

  if (!onReview) {
    return {
      iconName: "alert-triangle",
      title: "O que mudou",
      description,
      primaryAction: { label: "Entendi" },
    };
  }

  return {
    iconName: "alert-triangle",
    title: "Ver alterações",
    description,
    primaryAction: { label: "Revisar sobre a versão atual", onPress: onReview },
    // Abre a confirmação do HIST 12.24 (SPEC-012, história 4): não fecha sozinho.
    secondaryAction: { label: "Descartar minhas alterações", onPress: onDiscard, closeOnPress: false },
  };
}

/**
 * HIST 12.23: "Ver alterações" não conseguiu ler a versão atual (SPEC-012,
 * história 4, cenário 1). Nada se perde: o formulário continua como estava, e
 * "Tentar novamente" lê de novo. Texto igual ao da propriedade
 * (`PropertyChangesView`).
 */
export function sectorLatestUnavailableDialog(onRetry) {
  return {
    iconName: "alert-triangle",
    title: "Não foi possível carregar a versão atual",
    description: "Confira sua internet e tente novamente.",
    primaryAction: { label: "Tentar novamente", onPress: onRetry, closeOnPress: false },
    secondaryAction: { label: "Voltar" },
  };
}

/**
 * HIST 12.24: confirma "Descartar minhas alterações" (SPEC-012, história 4,
 * cenário 3). `onConfirm` deixa o formulário com a versão atual; `onBack` volta
 * a "Ver alterações". Texto provisório, no padrão do da propriedade
 * (`propertyEditDiscardDraftDialog`), até a conferência com o HIST 12.24 (T068).
 */
export function sectorDiscardDraftDialog({ onConfirm, onBack }) {
  return {
    iconName: "alert-triangle",
    title: "Descartar suas alterações?",
    description:
      "O formulário vai mostrar a versão atual do setor. O que você mudou será perdido.",
    primaryAction: {
      label: "Sim, descartar",
      buttonStyle: BUTTON_STYLES.DANGER,
      onPress: onConfirm,
    },
    secondaryAction: { label: "Voltar", onPress: onBack, closeOnPress: false },
  };
}

/**
 * "Antes de confirmar" (SET 04; seção 6.4 da especificação de UX/UI): só na
 * troca de nome (clarificação de 2026-11-27). Não se fecha sozinho: `onConfirm`
 * decide o pop-up seguinte.
 */
export function sectorNameChangeDialog(onConfirm) {
  return {
    iconName: "alert-triangle",
    title: "Antes de confirmar",
    description: "A troca será registrada no histórico e pode alterar fluxos em andamento.",
    primaryAction: { label: "Confirmar mesmo assim", onPress: onConfirm, closeOnPress: false },
    secondaryAction: { label: "Cancelar" },
  };
}

/**
 * SET 06.25: a conclusão do cadastro, num cartão na própria página
 * (`SectorCreatedCard`), e não num pop-up. As ações são as do SET 02.8
 * (clarificação da SPEC-006 de 2026-11-27).
 */
export function sectorCreatedResult(name, { onLinkProperties, onShowSector, onCreateAnother }) {
  return {
    iconName: "check-circle",
    title: `${name} cadastrado!`,
    description:
      "Ele já aparece na lista. Próximo passo: vincular o setor aos tipos de propriedade.",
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
    iconName: "alert-triangle",
    title: "Reativar setor?",
    description:
      "Este setor volta a ficar ativo e pode receber novos vínculos. Os vínculos anteriores com propriedades, usuários e responsáveis não são restaurados.",
    primaryAction: { label: "Reativar", onPress: onConfirm, closeOnPress: false },
    secondaryAction: { label: "Cancelar" },
  };
}

/** `SECTOR_ALREADY_ACTIVE` (seção 5.4 das Mensagens). */
export const SECTOR_ALREADY_ACTIVE_DIALOG = Object.freeze({
  iconName: "alert-triangle",
  title: "Setor já ativo",
  description: "Este setor já está ativo. Atualizamos a tela com a situação atual.",
  primaryAction: { label: "Entendi" },
});

/** Seção 5.3 das Mensagens: a mensagem de sucesso não repete os filtros. */
export const SECTORS_REPORT_DOWNLOADED_DIALOG = Object.freeze({
  iconName: "check-circle",
  title: "Relatório de setores baixado.",
  description: "",
  primaryAction: { label: "Fechar" },
});

/**
 * Seção 5.3 das Mensagens (falha na geração), com "Tentar novamente", que
 * repete a exportação com os mesmos filtros (SPEC-006, D10). O pop-up não
 * fecha sozinho: `onRetry` decide o pop-up seguinte, de sucesso ou de falha.
 */
export function sectorsReportFailedDialog(onRetry) {
  return {
    iconName: "x-circle",
    title: "Não foi possível gerar o relatório",
    description: "Tente novamente em instantes. Se o problema continuar, fale com o suporte.",
    primaryAction: { label: "Tentar novamente", onPress: onRetry, closeOnPress: false },
    secondaryAction: { label: "Fechar" },
  };
}

/**
 * Exportação sem conexão (SPEC-006, D11).
 * Texto aprovado pela UX/UI na DEC-029 q5 (item 7 do plano da SPEC-006).
 * Como na falha, "Tentar novamente" deixa `onRetry` decidir o pop-up seguinte.
 */
export function sectorsReportOfflineDialog(onRetry) {
  return {
    iconName: "wifi-off",
    title: "Sem conexão",
    description: "Verifique a internet e tente novamente.",
    primaryAction: { label: "Tentar novamente", onPress: onRetry, closeOnPress: false },
    secondaryAction: { label: "Fechar" },
  };
}
