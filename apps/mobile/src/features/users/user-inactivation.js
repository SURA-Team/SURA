// Regras de interface da inativação de usuário (FEAT-USER-006 e seção 11 da
// Especificação de UX/UI — Usuários; SPEC-015, história 4). Quem decide é o
// servidor; aqui só se evita oferecer o que seria recusado e se traduz a
// resposta. Os textos da confirmação, do concluído e da indisponibilidade não
// têm gênero (DEC-105 q4).

import {
  describeLastManagerBlock,
  describePrimaryManagerBlock,
} from "@/features/users/property-manager-blocks";
import { lastManagerPropertyNames, primaryBlocksFrom } from "@/features/users/new-primary-managers";
import { isNetworkFailure } from "@/services/http/network-failure";
import { USER_STATUS } from "@/services/users/users-service";

export const REASON_REQUIRED_MESSAGE = "Informe o motivo da inativação.";

/** Faixa do USR 15.55. */
export const OFFLINE_MESSAGE = "Sem internet. A inativação não foi enviada. O motivo continua aqui.";

/**
 * "Inativar usuário" só aparece para usuário ativo e para quem tem
 * `users.users.inactivate`.
 */
export function canInactivateUser(user, canInactivate) {
  return Boolean(canInactivate) && user?.status === USER_STATUS.ACTIVE;
}

/** Motivo obrigatório, em texto livre: erro do campo ou vazio. */
export function validateInactivationReason(reason) {
  return String(reason ?? "").trim() ? "" : REASON_REQUIRED_MESSAGE;
}

/** "O acesso de Marina Souza", ou "O acesso do usuário" sem o nome. */
function accessOf(user) {
  return user?.name ? `O acesso de ${user.name}` : "O acesso do usuário";
}

/** Pop-up de confirmação (USR 15.47). */
export function getConfirmationTexts(user) {
  return {
    title: user?.name ? `Inativar ${user.name}?` : "Inativar usuário?",
    description:
      "O acesso será bloqueado e o usuário sairá das listas. O histórico é mantido e dá para reativar depois.",
  };
}

/** Pop-up de concluído (USR 15.49), só depois da resposta de sucesso. */
export function getDoneTexts(user) {
  return {
    title: "Usuário inativado",
    description: `${accessOf(user)} foi bloqueado. O histórico continua disponível e dá para reativar quando quiser.`,
  };
}

export const INACTIVATION_OUTCOME = Object.freeze({
  FIELD: "field",
  DIALOG: "dialog",
  // Sem conexão: a tela mostra a faixa, e não um pop-up (USR 15.55).
  OFFLINE: "offline",
  // 404: o usuário não existe mais ou saiu do escopo de quem inativa.
  NOT_FOUND: "notFound",
  // 409 `USER_IS_PRIMARY_PROPERTY_MANAGER`: a tela mostra a escolha do novo
  // principal, com `blocks` (SPEC-013, research D12; PROP 13.25).
  PRIMARY_CHOICE: "primaryChoice",
  // 400 em `primaryManagers`: quem foi escolhido não fica mais; a tela limpa a
  // escolha e mostra `dialog`.
  PRIMARY_RESET: "primaryReset",
});

/** O que o botão do pop-up de uma recusa faz. */
export const DIALOG_ACTION = Object.freeze({
  // Fecha e mantém o formulário.
  STAY: "stay",
  // Volta ao detalhe do usuário.
  DETAILS: "details",
  // Repete o envio, sem pedir a confirmação de novo (SPEC-015, research D12).
  RETRY: "retry",
});

function dialog(
  title,
  description,
  { action = DIALOG_ACTION.STAY, iconName = "alert-triangle", actionLabel = "Entendi" } = {},
) {
  return {
    type: INACTIVATION_OUTCOME.DIALOG,
    dialog: { iconName, title, description, actionLabel, action },
  };
}

/** Bloqueio com "Entendi", no padrão do USR 15.50 (DEC-072 q2). */
function block(description) {
  return dialog("Não é possível inativar", description, { iconName: "x-circle" });
}

/**
 * O novo principal escolhido não está mais entre os que ficam (cenário 5.8):
 * alguém mudou os responsáveis durante a escolha. Texto proposto.
 */
const PRIMARY_RESET_OUTCOME = Object.freeze({
  type: INACTIVATION_OUTCOME.PRIMARY_RESET,
  dialog: dialog(
    "A lista de responsáveis mudou",
    "Alguém alterou os responsáveis da propriedade durante a escolha. Envie de novo para ver quem fica e escolher o novo principal.",
  ).dialog,
});

/** Pop-up do USR 15.54: quem não tem `users.users.inactivate`. */
export const FORBIDDEN_DIALOG = dialog(
  "Sem permissão para esta ação",
  "Você não tem permissão para inativar usuários. Fale com o administrador do SURA.",
  { action: DIALOG_ACTION.DETAILS, iconName: "lock" },
).dialog;

/**
 * Como a tela reage a uma recusa do `inactivateUser`. Em nenhum caso a
 * inativação aparece como concluída.
 *
 * @param {{ name?: string }} user o usuário da tela, para os textos.
 * @param {string[]} [propertyNames] nomes das propriedades de
 *   `details.propertyIds`, quando quem chama conseguir resolvê-los; valem só
 *   sem `details.properties` (research D11 da SPEC-013).
 * @param {boolean} [canInactivate] se quem inativa tem a permissão. O servidor
 *   responde o mesmo `FORBIDDEN` à falta dela e à trava de cargo (ADR-019 e
 *   ADR-030): com a permissão, a recusa é da trava (SPEC-015, research D10).
 */
export function getInactivationOutcome(
  error,
  user,
  { propertyNames = [], canInactivate = false } = {},
) {
  if (isNetworkFailure(error)) return { type: INACTIVATION_OUTCOME.OFFLINE };

  const name = user?.name || "O usuário";

  switch (error?.code) {
    case "VALIDATION_ERROR":
      if (error.details?.field === "primaryManagers") return PRIMARY_RESET_OUTCOME;
      return { type: INACTIVATION_OUTCOME.FIELD, message: REASON_REQUIRED_MESSAGE };
    // Bloqueio com o nome da propriedade (cenário 4.6; USR 15.50 e PROP 13.26).
    case "USER_IS_LAST_PROPERTY_MANAGER": {
      const names = lastManagerPropertyNames(error);

      return block(describeLastManagerBlock(name, names.length ? names : propertyNames, "inativar"));
    }
    // A tela mostra um bloco "Novo principal" por propriedade, e nada foi
    // alterado (cenário 4.11; USR 15.57 e PROP 13.25). Sem os responsáveis que
    // ficam na resposta, só a mensagem.
    case "USER_IS_PRIMARY_PROPERTY_MANAGER": {
      const blocks = primaryBlocksFrom(error);

      if (blocks.length) return { type: INACTIVATION_OUTCOME.PRIMARY_CHOICE, blocks };
      return block(describePrimaryManagerBlock(name, error.details?.properties, "inativar"));
    }
    // USR 15.52.
    case "USER_ALREADY_INACTIVE":
      return dialog(
        "Este usuário já está inativo",
        `${accessOf(user)} já está bloqueado. Nenhuma ação é necessária.`,
        { action: DIALOG_ACTION.DETAILS, actionLabel: "Voltar aos detalhes", iconName: "info" },
      );
    // USR 15.59 e 15.54.
    case "FORBIDDEN":
      return canInactivate
        ? block("Você só pode inativar quem tem cargo abaixo do seu.")
        : { type: INACTIVATION_OUTCOME.DIALOG, dialog: FORBIDDEN_DIALOG };
    // USR 15.58.
    case "USER_ADMIN_MINIMUM":
      return block("Não é possível inativar o único administrador.");
    case "USER_NOT_FOUND":
      return { type: INACTIVATION_OUTCOME.NOT_FOUND };
    default:
      // `SERVICE_UNAVAILABLE` ou qualquer outra resposta (USR 15.51): a
      // inativação não foi concluída, e a repetição é segura (ADR-025).
      return dialog(
        "A inativação não foi concluída",
        `O sistema não respondeu. ${accessOf(user)} continua ativo. Você pode tentar novamente sem problema.`,
        { action: DIALOG_ACTION.RETRY, actionLabel: "Tentar novamente" },
      );
  }
}
