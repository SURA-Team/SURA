// Regras de interface da reativação de usuário (SPEC-016; ADR-056). Quem decide
// é o servidor; aqui só se guarda o que foi escolhido e se traduz a resposta. Os
// nomes seguem a forma da DEC-078 q1, e os textos não têm gênero, que o cadastro
// não guarda, como os da inativação (DEC-105 q4).

import * as Crypto from "expo-crypto";
import {
  changeInvitationField,
  clearChangedFieldErrors,
  getInvitationChoices,
  getInvitationErrorFeedback,
} from "@/features/users/invitation-form-model";
import { isNetworkFailure } from "@/services/http/network-failure";

export const EMPTY_REACTIVATION_FORM = Object.freeze({
  propertyId: "",
  sectorId: "",
  jobTitleId: "",
  // Nasce na confirmação e cai na primeira edição (research D10).
  idempotencyKey: null,
});

const LINK_FIELDS = Object.freeze(["propertyId", "sectorId", "jobTitleId"]);

// Mensagens do USR 16.10.
const REQUIRED_MESSAGES = Object.freeze({
  propertyId: "Escolha a propriedade.",
  sectorId: "Escolha o setor.",
  jobTitleId: "Escolha o cargo.",
});

/** Aviso do cartão com campos por preencher (USR 16.10). */
export const REQUIRED_NOTICE = "Escolha onde a pessoa vai trabalhar para reativar.";

/** Faixa do USR 16.16. */
export const OFFLINE_MESSAGE = "Você precisa de internet para reativar. Nada foi enviado.";

/** Opções do vínculo, como no convite. */
export const getReactivationChoices = getInvitationChoices;

/** Tira os erros que a edição resolveu, como no convite. */
export const clearReactivationErrors = clearChangedFieldErrors;

/**
 * Troca um campo do vínculo: a propriedade limpa setor e cargo, e o setor, o
 * cargo. A edição descarta a chave; escolher de novo o mesmo valor não é edição
 * e devolve o mesmo formulário.
 */
export function changeReactivationField(form, field, value) {
  if (form[field] === value) return form;

  return { ...changeInvitationField(form, field, value), idempotencyKey: null };
}

/** Chave do envio: a que já existe ou, na primeira confirmação, uma nova. */
export function confirmReactivation(form, newKey = () => Crypto.randomUUID()) {
  return form.idempotencyKey ? form : { ...form, idempotencyKey: newKey() };
}

/** Se há algo escolhido: sair pede o USR 16.14. */
export function isReactivationDirty(form) {
  return LINK_FIELDS.some((field) => Boolean(form[field]));
}

/** Mensagem de cada campo por preencher; objeto vazio quando está completo. */
export function validateReactivation(form) {
  return Object.fromEntries(
    LINK_FIELDS.filter((field) => !form[field]).map((field) => [field, REQUIRED_MESSAGES[field]]),
  );
}

/** Corpo do `reactivateUser` (`ReactivationInput`). */
export function toReactivationInput({ propertyId, sectorId, jobTitleId }) {
  return { officialLink: { propertyId, sectorId, jobTitleId } };
}

function accessOf(user) {
  return user?.name ? `acesso de ${user.name}` : "acesso do usuário";
}

/** Pop-up de confirmação (USR 16.07). */
export function getConfirmationTexts(user, { property, sector, jobTitle } = {}) {
  return {
    title: user?.name ? `Reativar ${user.name}?` : "Reativar usuário?",
    description: `O usuário volta a ter acesso como ${jobTitle?.name} no setor ${sector?.name}, na propriedade ${property?.name}. Uma nova senha temporária será enviada por e-mail.`,
  };
}

/** Aviso flutuante do USR 16.09, só depois da resposta de sucesso. */
export function getReactivatedNotice(user) {
  return `O ${accessOf(user)} foi reativado. A senha temporária foi enviada por e-mail.`;
}

/** Como a tela reage a uma recusa (research D11). */
export const REACTIVATION_OUTCOME = Object.freeze({
  // Junto ao campo, com `field` e `message` (USR 16.10 e 16.11).
  FIELD: "field",
  // 409 `USER_INVALID_STATE` (USR 16.12): volta ao detalhe. Quem não tem nome pode
  // ter voltado com o cadastro pendente, e não ativo.
  ALREADY_ACTIVE: "alreadyActive",
  // 403 (USR 16.15): a tela também busca as permissões de novo.
  FORBIDDEN: "forbidden",
  // 404: o estado de usuário não encontrado do detalhe (USR 15.42).
  NOT_FOUND: "notFound",
  // 503 e as demais respostas (USR 16.13): "Tentar novamente" repete o envio.
  UNAVAILABLE: "unavailable",
  // Sem conexão (USR 16.16): a faixa, com os campos preservados.
  OFFLINE: "offline",
});

/** Pop-up do USR 16.15: quem não tem `users.users.reactivate`. */
export const FORBIDDEN_DIALOG = Object.freeze({
  iconName: "lock",
  title: "Ação não disponível",
  description: "Você não tem permissão para reativar usuários. Fale com o administrador do SURA.",
  actionLabel: "Entendi",
});

/** Campo recusado do vínculo. O servidor responde só com o último nome: `sectorId`. */
function linkFieldOf(error) {
  const field = error.details?.field;

  return LINK_FIELDS.includes(field) ? field : null;
}

/**
 * Resultado de uma recusa do `reactivateUser`. Em nenhum caso a reativação
 * aparece como concluída. `renewKey` pede uma chave nova na próxima tentativa: só
 * em `IDEMPOTENCY_KEY_REUSED`, porque nos demais casos a mesma chave é o que
 * impede reativar duas vezes.
 *
 * @param {{ name?: string }} user o usuário da tela, para os textos.
 * @param {{ propertyName?: string, sectorName?: string }} [names] o que estava
 *   escolhido no envio.
 */
export function getReactivationOutcome(error, user, names = {}) {
  if (isNetworkFailure(error)) {
    return { type: REACTIVATION_OUTCOME.OFFLINE, message: OFFLINE_MESSAGE };
  }

  const linkField = error?.code === "VALIDATION_ERROR" ? linkFieldOf(error) : null;

  // Os textos do campo recusado e do cargo sem perfil são os do convite
  // (DEC-108 q2).
  if (linkField || error?.code === "JOB_TITLE_WITHOUT_ROLES") {
    const { field, message, showJobTitleRolesLink } = getInvitationErrorFeedback(error, names);

    return { type: REACTIVATION_OUTCOME.FIELD, field, message, showJobTitleRolesLink };
  }

  switch (error?.code) {
    case "USER_INVALID_STATE":
      return {
        type: REACTIVATION_OUTCOME.ALREADY_ACTIVE,
        dialog: {
          iconName: "info",
          // Sem nome, o autocadastro não foi concluído: "já está ativo" seria falso
          // para quem voltou com o cadastro pendente. O texto é o da transferência
          // (ADR-056, item 2; pedido à UX/UI).
          ...(user?.name
            ? {
                title: "Este usuário já está ativo",
                description: `O ${accessOf(user)} já está ativo. Nada foi alterado.`,
              }
            : {
                title: "Ação indisponível",
                description: "Esta ação não está disponível para a situação atual do usuário.",
              }),
          actionLabel: "Voltar aos detalhes",
        },
      };
    case "FORBIDDEN":
      return { type: REACTIVATION_OUTCOME.FORBIDDEN, dialog: FORBIDDEN_DIALOG };
    case "USER_NOT_FOUND":
      return { type: REACTIVATION_OUTCOME.NOT_FOUND };
    default:
      return {
        type: REACTIVATION_OUTCOME.UNAVAILABLE,
        dialog: {
          iconName: "alert-triangle",
          title: "Não foi possível concluir agora",
          description: `A reativação não foi concluída e o ${accessOf(user)} continua inativo. Você pode tentar novamente sem problema.`,
          actionLabel: "Tentar novamente",
        },
        ...(error?.code === "IDEMPOTENCY_KEY_REUSED" ? { renewKey: true } : {}),
      };
  }
}
