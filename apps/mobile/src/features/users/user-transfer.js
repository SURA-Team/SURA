// Regras de interface da transferência de usuário (FEAT-USER-005 e seção 12 da
// Especificação de UX/UI — Usuários; TASK-USER-018). Quem decide é o servidor;
// aqui só se evita oferecer o que seria recusado e se traduz a resposta. Os
// textos marcados como propostos na especificação estão como lá.

import {
  describeLastManagerBlock,
  describePrimaryManagerBlock,
} from "@/features/users/property-manager-blocks";
import { ROLES } from "@/services/permissions/permissions-service";
import { TRANSFERABLE_USER_STATUSES } from "@/services/users/users-service";

export const TRANSFER_MESSAGES = Object.freeze({
  propertyId: "Selecione a propriedade.",
  sectorId: "Selecione o setor.",
  jobTitleId: "Selecione o cargo.",
  sameDestination: "Escolha uma propriedade ou um setor diferente do atual.",
  unavailableOption: "Esta opção não está mais disponível. Escolha outra.",
  noRoles: "Marque ao menos um perfil.",
  noSuggestedRoles: "Este cargo não tem perfis sugeridos. Marque ao menos um perfil.",
  reviewRoles: "Revise os perfis marcados.",
  rolesLoadFailed: "Não foi possível carregar os perfis do cargo.",
  rolesNote:
    "Os perfis marcados substituem os perfis atuais do colaborador. O perfil de administrador não é alterado.",
});

/**
 * "Transferir usuário" aparece para quem tem `users.users.transfer` e
 * `users.roles.read` — sem a leitura dos perfis não há como enviar `roles` na
 * troca de cargo; a seção 12.3 da especificação deixa isso PENDENTE, e a
 * proposta está no pull request da TASK-USER-018 — e para usuário ativo, em
 * cadastro pendente ou bloqueado. Usuário sem vínculo oficial só é transferido
 * por quem tem o `admin`.
 */
export function canTransferUser(user, { canTransfer, canReadRoles, isAdmin }) {
  if (!canTransfer || !canReadRoles || !user) return false;
  if (!TRANSFERABLE_USER_STATUSES.includes(user.status)) return false;

  return Boolean(user.officialLink?.property) || Boolean(isAdmin);
}

/** Destino inicial: o vínculo atual (seção 12.2). */
export function initialTransferValues(user) {
  const link = user?.officialLink ?? {};

  return {
    propertyId: link.property?.id ?? "",
    sectorId: link.sector?.id ?? "",
    jobTitleId: link.jobTitle?.id ?? "",
  };
}

/** Se o cargo de destino é outro: só então os perfis entram (seção 12.3). */
export function isJobTitleChanged(user, values) {
  return Boolean(values.jobTitleId) && values.jobTitleId !== user?.officialLink?.jobTitle?.id;
}

/**
 * Mesma propriedade e mesmo setor não é transferência: cobre o destino igual
 * e a troca de cargo no mesmo setor, fora do escopo (seção 12.2).
 */
export function isSameDestination(user, values) {
  const link = user?.officialLink;

  return (
    Boolean(link) &&
    values.propertyId === link.property?.id &&
    values.sectorId === link.sector?.id
  );
}

/** Erros dos campos de destino, no formato `{ campo: mensagem }`. */
export function validateTransferDestination(values) {
  return Object.fromEntries(
    ["propertyId", "sectorId", "jobTitleId"]
      .filter((field) => !values[field])
      .map((field) => [field, TRANSFER_MESSAGES[field]]),
  );
}

/** Corpo do `transferUser`; `roles` só na troca de cargo, sem o `admin`. */
export function toTransferInput(user, values, roles) {
  const input = {
    propertyId: values.propertyId,
    sectorId: values.sectorId,
    jobTitleId: values.jobTitleId,
  };

  if (isJobTitleChanged(user, values)) {
    input.roles = roles.filter((code) => code !== ROLES.ADMIN);
  }

  return input;
}

export const TRANSFER_OUTCOME = Object.freeze({
  FIELD: "field",
  ROLES: "roles",
  DIALOG: "dialog",
  CONNECTION: "connection",
});

function dialog(title, description, { action = "stay", iconName = "alert", actionLabel = "Entendi" } = {}) {
  return {
    type: TRANSFER_OUTCOME.DIALOG,
    dialog: { iconName, title, description, actionLabel, action },
  };
}

const UNAVAILABLE_DIALOG = dialog(
  "Transferência indisponível",
  "Não foi possível concluir agora. O vínculo atual foi mantido. Tente novamente em instantes.",
  { iconName: "error" },
);

// `VALIDATION_ERROR` sem campo do formulário, como campo desconhecido: a
// especificação não tem texto próprio, e este é proposto.
const REJECTED_DIALOG = dialog(
  "Não foi possível transferir o colaborador",
  "O servidor recusou os dados enviados. O vínculo atual foi mantido.",
);

/** Pop-up de sem permissão (seção 12.5). */
export const TRANSFER_FORBIDDEN_DIALOG = dialog(
  "Sem permissão para esta ação",
  "Seu perfil não permite esta transferência. Fale com o administrador do SURA.",
  { iconName: "lock" },
).dialog;

/**
 * Como a tela reage a uma recusa do `transferUser` (seção 12.5). Em nenhum
 * caso a transferência aparece como concluída. `dialog.action` diz o que o
 * botão do pop-up faz: `stay` mantém o formulário, `details` volta ao detalhe
 * recarregado, e `list` volta à lista de usuários.
 *
 * @param {{ name?: string }} user o usuário da tela, para os textos.
 * @param {{ propertyName?: string, sectorName?: string }} destination nomes do
 *   destino escolhido, para o texto do destino igual.
 */
export function getTransferOutcome(error, user, destination = {}) {
  const name = user?.name || "O colaborador";

  switch (error?.code) {
    case "VALIDATION_ERROR": {
      const field = error.details?.field;

      if (field === "roles") return { type: TRANSFER_OUTCOME.ROLES, message: TRANSFER_MESSAGES.reviewRoles };
      if (["propertyId", "sectorId", "jobTitleId"].includes(field)) {
        return { type: TRANSFER_OUTCOME.FIELD, field, message: TRANSFER_MESSAGES.unavailableOption };
      }

      return REJECTED_DIALOG;
    }
    case "USER_WITHOUT_ROLES":
      return { type: TRANSFER_OUTCOME.ROLES, message: TRANSFER_MESSAGES.noRoles };
    case "FORBIDDEN":
      return { type: TRANSFER_OUTCOME.DIALOG, dialog: TRANSFER_FORBIDDEN_DIALOG };
    case "TRANSFER_SAME_DESTINATION":
      return dialog(
        "O colaborador já está neste vínculo",
        `${name} já trabalha em ${destination.sectorName ?? "este setor"}, na propriedade ${
          destination.propertyName ?? "escolhida"
        }. Nenhuma alteração foi feita.`,
        { action: "details", actionLabel: "Voltar aos detalhes" },
      );
    case "USER_INVALID_STATE":
      return dialog(
        "Ação indisponível",
        "Esta ação não está disponível para a situação atual do usuário.",
        { action: "details", actionLabel: "Voltar aos detalhes" },
      );
    case "USER_ALREADY_INACTIVE":
      return dialog("Este usuário está inativo", `${name} não tem vínculo para transferir.`, {
        action: "details",
        actionLabel: "Voltar aos detalhes",
      });
    // SPEC-013 (cenários 5.3 e 5.6): a responsabilidade pela origem impede a
    // troca de propriedade. Nada foi alterado, e o formulário continua. A
    // escolha do novo principal espera o frame da UX/UI.
    case "USER_IS_LAST_PROPERTY_MANAGER": {
      const origin = user?.officialLink?.property;
      const isOrigin = Boolean(origin?.name) && (error.details?.propertyIds ?? []).includes(origin.id);

      return dialog(
        "Não é possível transferir",
        describeLastManagerBlock(name, isOrigin ? [origin.name] : [], "transferir"),
      );
    }
    case "USER_IS_PRIMARY_PROPERTY_MANAGER":
      return dialog(
        "Não é possível transferir",
        describePrimaryManagerBlock(name, error.details?.properties, "transferir"),
      );
    case "USER_NOT_FOUND":
      return dialog(
        "Usuário não encontrado ou sem acesso",
        "Ele pode ter sido removido ou estar fora do seu escopo de acesso.",
        { action: "list", actionLabel: "Voltar para usuários" },
      );
    case "SERVICE_UNAVAILABLE":
      return UNAVAILABLE_DIALOG;
    default:
      // Só a falta de resposta (status 0) é falha de conexão; qualquer resposta
      // do servidor, com ou sem código, mantém o vínculo e o formulário.
      return error?.status === 0 || !error?.status
        ? { type: TRANSFER_OUTCOME.CONNECTION }
        : UNAVAILABLE_DIALOG;
  }
}

/**
 * Avisos da transferência concluída (`TransferEnvelope.warnings`, SPEC-013,
 * cenário 5.7), num texto só, para o pop-up de conclusão. Texto proposto.
 * Códigos desconhecidos ficam de fora; sem aviso, devolve "".
 */
export function describeTransferWarnings(warnings, user) {
  const name = user?.name || "O colaborador";

  return (warnings ?? [])
    .filter((warning) => warning?.code === "PROPERTY_MANAGERS_LIMIT_REACHED")
    .map(
      (warning) =>
        `A propriedade ${warning.propertyName ?? "de destino"} já tem 5 responsáveis, e ${name} não passou a responsável por ela.`,
    )
    .join(" ");
}
