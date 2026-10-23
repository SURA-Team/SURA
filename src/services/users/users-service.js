import { selectServiceImplementation } from "../service-mode";
import * as apiImplementation from "./users-service.api";
import * as mockImplementation from "./users-service.mock";

// Fachada do Serviço de Usuários. Consulta, inativação e convites escolhem entre
// a API e o mock (TASK-USER-002, TASK-USER-005, TASK-USER-006 e TASK-USER-007).
//
// O segundo argumento das operações é o contexto de quem pergunta
// (`{ roles, userId }`). No backend real ele sai do token; o mock o recebe por
// parâmetro porque não tem sessão para consultar.
function implementation() {
  return selectServiceImplementation(apiImplementation, mockImplementation);
}

/** `{ items, pagination }`, com itens no formato `User`. */
export async function listUsers(params = {}, context = {}) {
  return implementation().listUsers(params, context);
}

/** O usuário no formato `User`, inclusive inativo. */
export async function getUser(id, context = {}) {
  return implementation().getUser(id, context);
}

/** Devolve o usuário inativado, com `inactivationReason`. */
export async function inactivateUser(id, { reason } = {}, context = {}) {
  return implementation().inactivateUser(id, { reason }, context);
}

/** `input` no formato de `InvitationInput`; devolve o convidado. */
export async function inviteUser(input, context = {}) {
  return implementation().inviteUser(input, context);
}

/** Convites pendentes enviados por quem pergunta, do mais recente ao mais antigo. */
export async function listInvitations(params = {}, context = {}) {
  return implementation().listInvitations(params, context);
}

export async function resendInvitation(id, context = {}) {
  return implementation().resendInvitation(id, context);
}

export async function cancelInvitation(id, context = {}) {
  return implementation().cancelInvitation(id, context);
}

/**
 * Escopo do convite e opções do vínculo. Fora do contrato: na API, montadas a
 * partir de Estrutura Organizacional, sem escopo.
 */
export async function getInvitationOptions(context = {}) {
  return implementation().getInvitationOptions(context);
}

/** Propriedades, setores e cargos dos filtros da lista. Fora do contrato. */
export async function getUserFilterOptions() {
  return implementation().getUserFilterOptions();
}

/**
 * `lookupAddressByPostalCode` (ADR-027): o endereço do CEP, sem número nem
 * complemento. Usada no autocadastro e no endereço da propriedade
 * (TASK-ORG-025). `ADDRESS_NOT_FOUND` também cobre o ViaCEP indisponível.
 */
export async function lookupAddressByPostalCode(postalCode) {
  return implementation().lookupAddressByPostalCode(postalCode);
}

// Perfil próprio e autocadastro (`getMyProfile` e `completeMyRegistration`)
// recebem `{ userId, email }` da sessão. O backend ainda não expõe `/users/me`
// nem `/users/me/registration`, então os dois modos usam o mock; quando
// existirem, passar essas operações para `users-service.api.js`.
// `uploadProfilePhoto` faz as vezes do Serviço de Arquivos (ADR-015), que o
// autocadastro ainda não consome.
export {
  completeMyRegistration,
  getMyProfile,
  uploadProfilePhoto,
} from "./users-service.mock";
export { USER_STATUS, USER_STATUS_LABELS } from "./user-status";
