// Regras de interface da inativação de usuário (FEAT-USER-006 e seção 11 da
// Especificação de UX/UI — Usuários). Quem decide é o servidor; aqui só se
// evita oferecer o que seria recusado e se traduz a resposta.

import {
  describeLastManagerBlock,
  describePrimaryManagerBlock,
} from "@/features/users/property-manager-blocks";
import { lastManagerPropertyNames, primaryBlocksFrom } from "@/features/users/new-primary-managers";
import { USER_STATUS } from "@/services/users/users-service";

export const REASON_REQUIRED_MESSAGE = "Informe o motivo da inativação.";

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

export const INACTIVATION_OUTCOME = Object.freeze({
  FIELD: "field",
  DIALOG: "dialog",
  // 409 `USER_IS_PRIMARY_PROPERTY_MANAGER`: a tela mostra a escolha do novo
  // principal, com `blocks` (SPEC-013, research D12; PROP 13.25).
  PRIMARY_CHOICE: "primaryChoice",
  // 400 em `primaryManagers`: quem foi escolhido não fica mais; a tela limpa a
  // escolha e mostra `dialog`.
  PRIMARY_RESET: "primaryReset",
});

function dialog(title, description, { action = "stay", iconName = "alert", actionLabel = "Entendi" } = {}) {
  return {
    type: INACTIVATION_OUTCOME.DIALOG,
    dialog: { iconName, title, description, actionLabel, action },
  };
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

/** Pop-up do USR 07: quem chega à tela sem `users.users.inactivate`. */
export const FORBIDDEN_DIALOG = dialog(
  "Sem permissão para esta ação",
  "Seu perfil não permite inativar usuários. Fale com o administrador do SURA.",
  { action: "details", iconName: "lock" },
).dialog;

/**
 * Como a tela reage a uma recusa do `inactivateUser`.
 *
 * Em nenhum caso a inativação aparece como concluída. `dialog.action` diz o
 * que o botão do pop-up faz: `stay` mantém o formulário para repetir, e
 * `details` volta ao detalhe do usuário.
 *
 * @param {{ name?: string }} user o usuário da tela, para os textos.
 * @param {string[]} [propertyNames] nomes das propriedades de
 *   `details.propertyIds`, quando quem chama conseguir resolvê-los; valem só
 *   sem `details.properties` (research D11).
 */
export function getInactivationOutcome(error, user, propertyNames = []) {
  const name = user?.name || "O usuário";

  switch (error?.code) {
    case "VALIDATION_ERROR":
      if (error.details?.field === "primaryManagers") return PRIMARY_RESET_OUTCOME;
      return { type: INACTIVATION_OUTCOME.FIELD, message: REASON_REQUIRED_MESSAGE };
    // SPEC-013 (cenário 5.1; PROP 13.26): bloqueio, com o nome da propriedade.
    case "USER_IS_LAST_PROPERTY_MANAGER": {
      const names = lastManagerPropertyNames(error);

      return dialog(
        "Não é possível inativar",
        describeLastManagerBlock(name, names.length ? names : propertyNames, "inativar"),
      );
    }
    // SPEC-013 (cenário 5.6; PROP 13.25): a tela mostra um bloco "Novo
    // principal" por propriedade, e nada foi alterado. Sem os responsáveis que
    // ficam na resposta, só a mensagem.
    case "USER_IS_PRIMARY_PROPERTY_MANAGER": {
      const blocks = primaryBlocksFrom(error);

      if (blocks.length) return { type: INACTIVATION_OUTCOME.PRIMARY_CHOICE, blocks };
      return dialog(
        "Não é possível inativar",
        describePrimaryManagerBlock(name, error.details?.properties, "inativar"),
      );
    }
    case "USER_ALREADY_INACTIVE":
      return dialog(
        "Este usuário já está inativo",
        `O acesso de ${name} já está bloqueado. Nenhuma ação é necessária.`,
        { action: "details", actionLabel: "Voltar aos detalhes" },
      );
    case "FORBIDDEN":
      return { type: INACTIVATION_OUTCOME.DIALOG, dialog: FORBIDDEN_DIALOG };
    case "USER_ADMIN_MINIMUM":
      return dialog(
        "Não é possível inativar",
        "A rede precisa de pelo menos dois administradores ativos. Atribua o perfil de administrador a outra pessoa antes de inativar.",
      );
    default:
      // `SERVICE_UNAVAILABLE`, falha de conexão ou qualquer outra resposta: a
      // inativação não foi concluída e o usuário continua ativo.
      return dialog(
        "Inativação indisponível",
        "Não foi possível concluir agora. Tente novamente em instantes.",
        { iconName: "error" },
      );
  }
}
