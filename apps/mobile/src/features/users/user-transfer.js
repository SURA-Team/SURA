// Regras de interface da transferência de usuário (FEAT-USER-005; TASK-USER-018).
// Desde a SPEC-019 (FR-017, DEC-114 q1), a tela segue os frames USR 19.08 a
// 19.19. Quem decide é o servidor; aqui só se evita oferecer o que seria
// recusado e se traduz a resposta.

import {
  describeLastManagerBlock,
  describePrimaryManagerBlock,
} from "@/features/users/property-manager-blocks";
import { lastManagerPropertyNames, primaryBlocksFrom } from "@/features/users/new-primary-managers";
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
  // USR 19.08 a 19.17 (SPEC-019).
  destinationTitle: "Onde vai trabalhar",
  destinationDescription: "A transferência vale na hora. Ninguém no destino precisa aprovar.",
  lowerJobTitlesHint: "Só aparecem cargos abaixo do seu.",
  loadingOptions: "Carregando os destinos…",
  lockedNote: "Definida pela sua permissão.",
  // Setor travado pelo escopo `sector` (USR 19.20).
  lockedSectorNote: "Definido pela sua permissão.",
  // Cargo sem opção no alcance (USR 19.21).
  noLowerJobTitles: "Não há cargos abaixo do seu neste setor.",
  unavailableValue: "Indisponível",
  noOptions: "Nenhuma opção disponível",
  doneDescription: "A mudança já vale. Onde trabalhava antes fica no histórico.",
});

/** Alertas da tela da transferência (USR 19.11, 19.16, 19.17 e 19.19). */
export const TRANSFER_ALERTS = Object.freeze({
  lockedTitle: "Alguns campos não podem ser mudados",
  optionsUnavailable: Object.freeze({
    title: "Opções indisponíveis",
    description:
      "Não foi possível carregar os destinos agora. Os campos ficam bloqueados até as opções voltarem.",
  }),
  sendFailed: Object.freeze({
    title: "Não foi possível transferir",
    description: "A transferência não foi feita. O que você preencheu continua aqui.",
  }),
  offline: Object.freeze({
    title: "Sem internet. A transferência não foi enviada.",
    description: "O que você preencheu continua aqui.",
  }),
});

/**
 * Se a leitura do usuário falhou porque ele não existe ou está fora do alcance
 * (403 e 404). As demais falhas são de disponibilidade.
 */
export function isUserOutOfReach(error) {
  return error?.status === 403 || error?.status === 404;
}

/**
 * Aviso dos campos travados pelo escopo: `property` (USR 19.11) ou `sector`,
 * que trava também o setor (USR 19.20, DEC-070 q2).
 */
export function describeTransferLock(scope = {}) {
  if (scope.sectorId) return "Você só pode transferir dentro do seu setor.";

  return scope.propertyId ? "Você só pode transferir dentro da sua propriedade." : "";
}

/** "Hoje: <cargo> · <setor> · <propriedade>" (USR 19.08); "" sem vínculo. */
export function describeCurrentLink(current) {
  if (!current?.property) return "";

  return `Hoje: ${[current.jobTitle?.name, current.sector?.name, current.property.name]
    .filter(Boolean)
    .join(" · ")}`;
}

/**
 * Texto da confirmação (USR 19.12). O frame usa "Ela"; sem o gênero no
 * cadastro, o texto repete o nome.
 */
export function describeTransferConfirmation(name, destination, { jobTitleChanged } = {}) {
  const base = `${name} passa a ser ${destination.jobTitleName} em ${destination.sectorName}, na propriedade ${destination.propertyName}, agora. Onde trabalhava antes fica no histórico.`;

  return jobTitleChanged ? `${base} Os perfis marcados substituem os perfis atuais.` : base;
}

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

/**
 * Destino inicial: vazio, com o que o escopo trava já preenchido (USR 19.08 e
 * 19.11; cenário 4 da história 4 da SPEC-019, no lugar da seção 12.2).
 */
export function initialTransferValues(scope = {}) {
  return {
    propertyId: scope.propertyId ?? "",
    sectorId: scope.sectorId ?? "",
    jobTitleId: "",
  };
}

/** Os três campos do destino escolhidos (DEC-114 q6). */
export function isDestinationComplete(values) {
  return Boolean(values.propertyId && values.sectorId && values.jobTitleId);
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

/**
 * Corpo do `transferUser`; `roles` só na troca de cargo, sem o `admin`, e
 * `primaryManagers` só no reenvio depois do 409 do principal (research D12).
 */
export function toTransferInput(user, values, roles, primaryManagers) {
  const input = {
    propertyId: values.propertyId,
    sectorId: values.sectorId,
    jobTitleId: values.jobTitleId,
  };

  if (isJobTitleChanged(user, values)) {
    input.roles = roles.filter((code) => code !== ROLES.ADMIN);
  }
  if (primaryManagers?.length) input.primaryManagers = primaryManagers;

  return input;
}

export const TRANSFER_OUTCOME = Object.freeze({
  FIELD: "field",
  ROLES: "roles",
  DIALOG: "dialog",
  CONNECTION: "connection",
  // 409 `USER_IS_PRIMARY_PROPERTY_MANAGER`: o pop-up de confirmação volta com a
  // escolha do novo principal, com `blocks` (SPEC-013, research D12; PROP 13.27).
  PRIMARY_CHOICE: "primaryChoice",
  // 400 em `primaryManagers`: quem foi escolhido não fica mais; a tela limpa a
  // escolha e mostra `dialog`.
  PRIMARY_RESET: "primaryReset",
  // O servidor respondeu, mas não transferiu: alerta do USR 19.16, com o
  // formulário mantido.
  SEND_FAILED: "sendFailed",
});

function dialog(title, description, { action = "stay", iconName = "alert-triangle", actionLabel = "Entendi" } = {}) {
  return {
    type: TRANSFER_OUTCOME.DIALOG,
    dialog: { iconName, title, description, actionLabel, action },
  };
}

const SEND_FAILED_OUTCOME = Object.freeze({ type: TRANSFER_OUTCOME.SEND_FAILED });

// `VALIDATION_ERROR` sem campo do formulário, como campo desconhecido: a
// especificação não tem texto próprio, e este é proposto.
const REJECTED_DIALOG = dialog(
  "Não foi possível transferir o colaborador",
  "O servidor recusou os dados enviados. O vínculo atual foi mantido.",
);

/**
 * O novo principal escolhido não está mais entre os que ficam (cenário 5.8):
 * alguém mudou os responsáveis durante a escolha. Texto proposto.
 */
const PRIMARY_RESET_OUTCOME = Object.freeze({
  type: TRANSFER_OUTCOME.PRIMARY_RESET,
  dialog: dialog(
    "A lista de responsáveis mudou",
    "Alguém alterou os responsáveis da propriedade durante a escolha. Transfira de novo para ver quem fica e escolher o novo principal. O vínculo atual foi mantido.",
  ).dialog,
});

/**
 * Pop-up de sem permissão (USR 19.18), ao abrir a tela e no envio; "Entendi"
 * volta ao detalhe do usuário (DEC-114 q9).
 */
export const TRANSFER_FORBIDDEN_DIALOG = dialog(
  "Sem permissão para esta ação",
  "Você não tem permissão para transferir usuários. Fale com o administrador do SURA.",
  { iconName: "lock", action: "details" },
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

      if (field === "primaryManagers") return PRIMARY_RESET_OUTCOME;
      if (field === "roles") return { type: TRANSFER_OUTCOME.ROLES, message: TRANSFER_MESSAGES.reviewRoles };
      // USR 19.14: o setor que deixou de estar ativo no destino.
      if (field === "sectorId" && destination.propertyName) {
        return {
          type: TRANSFER_OUTCOME.FIELD,
          field,
          message: `Este setor não está ativo no ${destination.propertyName}.`,
        };
      }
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
    // SPEC-013 (cenário 5.3; PROP 13.28): o único responsável da origem não
    // sai. Nada foi alterado, e o formulário continua. O nome da propriedade vem
    // de `details.properties` (research D11); sem ele, o da origem.
    case "USER_IS_LAST_PROPERTY_MANAGER": {
      const names = lastManagerPropertyNames(error);
      const origin = user?.officialLink?.property;
      const isOrigin = Boolean(origin?.name) && (error.details?.propertyIds ?? []).includes(origin.id);
      const fallback = isOrigin ? [origin.name] : [];

      return dialog(
        "Não é possível transferir",
        describeLastManagerBlock(name, names.length ? names : fallback, "transferir"),
      );
    }
    // SPEC-013 (cenário 5.6; PROP 13.27): o pop-up de confirmação volta com o
    // bloco "Novo principal" de cada propriedade. Sem os responsáveis que ficam
    // na resposta, só a mensagem.
    case "USER_IS_PRIMARY_PROPERTY_MANAGER": {
      const blocks = primaryBlocksFrom(error);

      if (blocks.length) return { type: TRANSFER_OUTCOME.PRIMARY_CHOICE, blocks };
      return dialog(
        "Não é possível transferir",
        describePrimaryManagerBlock(name, error.details?.properties, "transferir"),
      );
    }
    case "USER_NOT_FOUND":
      return dialog(
        "Usuário não encontrado ou sem acesso",
        "Ele pode ter sido removido ou estar fora do seu escopo de acesso.",
        { action: "list", actionLabel: "Voltar para usuários" },
      );
    case "SERVICE_UNAVAILABLE":
      return SEND_FAILED_OUTCOME;
    default:
      // Só a falta de resposta (status 0) é falha de conexão (USR 19.19);
      // qualquer resposta do servidor, com ou sem código, é o USR 19.16, com o
      // vínculo e o formulário mantidos.
      return error?.status === 0 || !error?.status
        ? { type: TRANSFER_OUTCOME.CONNECTION }
        : SEND_FAILED_OUTCOME;
  }
}

// Recusas de `getUserTransferOptions` sobre o próprio usuário: tentar de novo não
// muda a resposta.
const OPENING_REFUSAL_CODES = ["USER_ALREADY_INACTIVE", "USER_INVALID_STATE", "USER_NOT_FOUND"];

/**
 * Pop-up de quem não pode ser transferido, já ao abrir a tela: o mesmo do envio
 * (`getTransferOutcome`). `null` nas demais falhas das opções, que são de
 * disponibilidade (USR 19.17) ou de permissão (USR 19.18).
 */
export function getOpeningRefusalDialog(error, user) {
  return OPENING_REFUSAL_CODES.includes(error?.code) ? getTransferOutcome(error, user).dialog : null;
}

/**
 * Avisos da transferência concluída (`TransferEnvelope.warnings`, SPEC-013,
 * cenário 5.7), num texto só, para o pop-up de conclusão (PROP 13.29, com o nome
 * depois de "propriedade", como nas outras mensagens). Códigos desconhecidos
 * ficam de fora; sem aviso, devolve "".
 */
export function describeTransferWarnings(warnings, user) {
  const name = user?.name || "O colaborador";

  return (warnings ?? [])
    .filter((warning) => warning?.code === "PROPERTY_MANAGERS_LIMIT_REACHED")
    .map(
      (warning) =>
        warning.propertyName
          ? `${name} passou para a propriedade ${warning.propertyName}, mas não virou responsável por ela: a propriedade ${warning.propertyName} já tem 5 responsáveis.`
          : `${name} passou para a propriedade de destino, mas não virou responsável por ela: a propriedade já tem 5 responsáveis.`,
    )
    .join(" ");
}
