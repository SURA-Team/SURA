// Regras de interface da inativação de usuário (FEAT-USER-006 e seção 11 da
// Especificação de UX/UI — Usuários). Quem decide é o servidor; aqui só se
// evita oferecer o que seria recusado e se traduz a resposta.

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
});

/**
 * Como a tela reage a uma recusa do `inactivateUser`.
 *
 * Em nenhum caso a inativação aparece como concluída. `dialog.action` diz o
 * que o botão do pop-up faz: `stay` mantém o formulário para repetir, e
 * `details` volta ao detalhe do usuário.
 *
 * @param {{ name?: string }} user o usuário da tela, para os textos.
 * @param {{ name: string }[]} [propertyNames] nomes das propriedades de
 *   `details.propertyIds`, quando quem chama conseguir resolvê-los.
 */
export function getInactivationOutcome(error, user, propertyNames = []) {
  const name = user?.name || "O usuário";

  switch (error?.code) {
    case "VALIDATION_ERROR":
      return { type: INACTIVATION_OUTCOME.FIELD, message: REASON_REQUIRED_MESSAGE };
    case "USER_IS_LAST_PROPERTY_MANAGER": {
      const properties = propertyNames.length
        ? ` ${propertyNames.join(", ")}`
        : "";

      return {
        type: INACTIVATION_OUTCOME.DIALOG,
        dialog: {
          iconName: "alert",
          title: "Não é possível inativar",
          description: `${name} é a última pessoa responsável ativa pela propriedade${properties}. Defina outro responsável antes de inativar.`,
          actionLabel: "Entendi",
          action: "stay",
        },
      };
    }
    case "USER_ALREADY_INACTIVE":
      return {
        type: INACTIVATION_OUTCOME.DIALOG,
        dialog: {
          iconName: "alert",
          title: "Este usuário já está inativo",
          description: `O acesso de ${name} já está bloqueado. Nenhuma ação é necessária.`,
          actionLabel: "Voltar aos detalhes",
          action: "details",
        },
      };
    case "FORBIDDEN":
      return {
        type: INACTIVATION_OUTCOME.DIALOG,
        dialog: {
          iconName: "lock",
          title: "Sem permissão para esta ação",
          description:
            "Seu perfil não permite inativar usuários. Fale com o administrador do SURA.",
          actionLabel: "Entendi",
          action: "details",
        },
      };
    case "USER_ADMIN_MINIMUM":
      return {
        type: INACTIVATION_OUTCOME.DIALOG,
        dialog: {
          iconName: "alert",
          title: "Não é possível inativar",
          description:
            "A rede precisa de pelo menos dois administradores ativos. Atribua o perfil de administrador a outra pessoa antes de inativar.",
          actionLabel: "Entendi",
          action: "stay",
        },
      };
    default:
      // `SERVICE_UNAVAILABLE`, falha de conexão ou qualquer outra resposta: a
      // inativação não foi concluída e o usuário continua ativo.
      return {
        type: INACTIVATION_OUTCOME.DIALOG,
        dialog: {
          iconName: "error",
          title: "Inativação indisponível",
          description: "Não foi possível concluir agora. Tente novamente em instantes.",
          actionLabel: "Entendi",
          action: "stay",
        },
      };
  }
}
