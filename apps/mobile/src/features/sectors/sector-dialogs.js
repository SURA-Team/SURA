// Pop-ups de Setores com o texto dos frames e do Conteúdo e Mensagens de
// Estrutura Organizacional (seções 3 e 5). Cada um é o objeto de props do
// `AppModal`, sem `visible` nem `onRequestClose`, que ficam com a tela.

import { BUTTON_STYLES } from "@/components/ui/Button";
import { conflictDialog } from "@/features/properties/property-dialogs";
import {
  describeLeavingJobTitles,
  describePendingInvitationsEffect,
  getBlockingPropertyTypeLabels,
} from "@/features/sectors/sector-presentation";
import { colors } from "@/theme";

const LINE_BREAK = "\n";

/** SET 07, 07.1 e 07.2: o servidor recusou com `FORBIDDEN`. */
export function sectorForbiddenDialog(action) {
  return {
    iconName: "alert",
    title: "Sem permissão para esta ação",
    description: `Seu perfil não permite ${action} setores. Fale com o administrador do SURA.`,
    primaryAction: { label: "Entendi" },
  };
}

// Linhas fixas da caixa de efeitos do SET 06.42, com o ícone de cada uma
// (`SectorInactivationEffects`).
export const SECTOR_INACTIVATION_EFFECTS = Object.freeze({
  INVITATIONS_CANCELLED: Object.freeze({
    icon: "user-plus",
    text: "Convites pendentes para este setor são cancelados, e quem enviou cada um é avisado.",
  }),
  HISTORY_KEPT: Object.freeze({
    icon: "clock-outline",
    text: "Histórico mantido · dá para reativar depois.",
  }),
});

/**
 * SET 06.42, com "Inativando…" no botão durante o envio (SET 06.43). A linha
 * dos cargos só aparece com algum cargo na lista já carregada (D15). Não se
 * fecha sozinho: `onConfirm` decide o pop-up seguinte.
 */
export function sectorInactivationConfirmDialog(name, onConfirm, { jobTitlesCount } = {}) {
  const jobTitlesLine = describeLeavingJobTitles(jobTitlesCount);

  return {
    iconName: "alert",
    title: `Inativar ${name}?`,
    description: "O setor sai das listas e não recebe novos cargos nem pessoas.",
    effects: [
      ...(jobTitlesLine ? [{ icon: "menu", text: jobTitlesLine }] : []),
      SECTOR_INACTIVATION_EFFECTS.INVITATIONS_CANCELLED,
      SECTOR_INACTIVATION_EFFECTS.HISTORY_KEPT,
    ],
    primaryAction: {
      label: "Sim, inativar setor",
      loadingLabel: "Inativando…",
      buttonStyle: BUTTON_STYLES.DANGER,
      onPress: onConfirm,
      closeOnPress: false,
    },
    secondaryAction: { label: "Manter ativo" },
  };
}

/**
 * SET 06.44: bloqueio pelo vínculo com tipo de propriedade, com os tipos de
 * `details.propertyTypes` em "Vinculado a" e, com algum convite pendente, o
 * complemento dos convites (D15). "Ver colaboradores" abre a lista de usuários
 * filtrada pelo setor.
 */
export function sectorInactivationBlockedDialog(name, details = {}, { onShowCollaborators } = {}) {
  return {
    iconName: "x-circle",
    iconColor: colors.status.danger,
    title: `Não é possível inativar ${name}`,
    description:
      "O setor ainda está vinculado a tipos de propriedade. Retire-o desses tipos em Vínculos antes de inativar.",
    blockingTypes: getBlockingPropertyTypeLabels(details.propertyTypes),
    note: describePendingInvitationsEffect(details.effects?.pendingInvitationsCount),
    primaryAction: { label: "Ver colaboradores", onPress: onShowCollaborators },
    secondaryAction: { label: "Entendi" },
  };
}

/**
 * SET 06.45: o Serviço de Usuários não respondeu (503). Nada foi alterado;
 * "Tentar novamente" repete a inativação (`onRetry` decide o pop-up seguinte).
 */
export function sectorInactivationUnavailableDialog(onRetry) {
  return {
    iconName: "alert",
    title: "Não foi possível inativar agora",
    description: "O sistema não respondeu. Nada foi alterado e o setor continua ativo.",
    primaryAction: {
      label: "Tentar novamente",
      loadingLabel: "Inativando…",
      onPress: onRetry,
      closeOnPress: false,
    },
    secondaryAction: { label: "Fechar" },
  };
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
      iconName: "alert",
      title: "O que mudou",
      description,
      primaryAction: { label: "Entendi" },
    };
  }

  return {
    iconName: "alert",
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
    iconName: "alert",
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
    iconName: "alert",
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
    iconName: "alert",
    title: "Antes de confirmar",
    description: "A troca será registrada no histórico e pode alterar fluxos em andamento.",
    primaryAction: { label: "Confirmar mesmo assim", onPress: onConfirm, closeOnPress: false },
    secondaryAction: { label: "Cancelar" },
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

/** Seção 5.3 das Mensagens: a mensagem de sucesso não repete os filtros. */
export const SECTORS_REPORT_DOWNLOADED_DIALOG = Object.freeze({
  iconName: "confirmed",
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
    iconName: "error",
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
    iconName: "offline",
    title: "Sem conexão",
    description: "Verifique a internet e tente novamente.",
    primaryAction: { label: "Tentar novamente", onPress: onRetry, closeOnPress: false },
    secondaryAction: { label: "Fechar" },
  };
}
