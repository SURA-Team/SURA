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

/**
 * `{ items, pagination }`, com itens no formato `User`. `params`: `page`,
 * `pageSize`, `search`, `filters` e a ordem, `sortBy` (`name` ou `createdAt`) e
 * `sortOrder` (`asc` ou `desc`).
 */
export async function listUsers(params = {}, context = {}) {
  return implementation().listUsers(params, context);
}

/** O usuário no formato `User`, inclusive inativo. */
export async function getUser(id, context = {}) {
  return implementation().getUser(id, context);
}

/**
 * Devolve o usuário inativado, com `inactivationReason`. `primaryManagers` é
 * opcional (SPEC-013): o novo principal de cada propriedade em que o usuário é
 * o principal, `{ propertyId, userId }`.
 */
export async function inactivateUser(id, { reason, primaryManagers } = {}, context = {}) {
  return implementation().inactivateUser(id, { reason, primaryManagers }, context);
}

/**
 * `transferUser` (TASK-USER-018): `{ propertyId, sectorId, jobTitleId, roles?,
 * primaryManagers?, expectedLink? }`. `roles` só vai quando o cargo muda;
 * `primaryManagers`, opcional, é o novo principal da origem (SPEC-013);
 * `expectedLink`, opcional, é o vínculo mostrado a quem transfere, e outro
 * vínculo volta `USER_LINK_CHANGED` (SPEC-018). Devolve `{ user, warnings }`:
 * o usuário com o novo vínculo e os avisos sobre os responsáveis da propriedade,
 * como `PROPERTY_MANAGERS_LIMIT_REACHED`.
 */
export async function transferUser(id, input, context = {}) {
  return implementation().transferUser(id, input, context);
}

/**
 * Destinos da transferência de `userId` (`getUserTransferOptions`, SPEC-019):
 * `{ scope, properties, current }`, com o vínculo atual em `current`.
 */
export async function getTransferOptions(userId, context = {}) {
  return implementation().getTransferOptions(userId, context);
}

/**
 * `reactivateUser` (SPEC-016, ADR-056): `input` é `{ officialLink }`, o vínculo
 * novo. Repetir com a mesma `idempotencyKey` não reativa de novo. Devolve
 * `{ id, name, status, officialLink, reactivatedAt }`, sem dados pessoais; sem o
 * autocadastro concluído, o `status` é `registration_pending` e não há `name`.
 */
export async function reactivateUser(id, input, idempotencyKey, context = {}) {
  return implementation().reactivateUser(id, input, idempotencyKey, context);
}

/**
 * Vínculos da reativação, `{ properties }`, com a fonte de
 * `getUserFilterOptions` (SPEC-016, research D10).
 */
export async function getReactivationOptions(context = {}) {
  return implementation().getReactivationOptions(context);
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
 * Opções do vínculo no convite (`getInvitationOptions`, SPEC-019):
 * `{ scope, properties }`, com o que o escopo da permissão trava em `scope`.
 */
export async function getInvitationOptions(context = {}) {
  return implementation().getInvitationOptions(context);
}

/**
 * Propriedades, setores e cargos dos filtros da lista (`getUserFilterOptions`,
 * SPEC-019), em listas planas e na árvore, já no escopo da permissão de leitura.
 */
export async function getUserFilterOptions(context = {}) {
  return implementation().getUserFilterOptions(context);
}

// Perfil próprio e autocadastro (TASK-USER-022). `context` é `{ userId, email }`
// da sessão, usado só pelo mock: na API o servidor obtém o usuário do token.

/**
 * `getMyProfile`: o próprio usuário, com CPF e endereço. A primeira consulta de
 * um convidado depois da troca da senha temporária o passa a
 * `registration_pending` (ADR-026).
 */
export async function getMyProfile(context = {}) {
  return implementation().getMyProfile(context);
}

/**
 * `updateMyProfile`: só os campos enviados mudam. Um `photoFileId` novo é
 * vinculado ao perfil antes de gravar (SPEC-017, D5).
 */
export async function updateMyProfile(input, context = {}) {
  return implementation().updateMyProfile(input, context);
}

/** `completeMyRegistration`: `input` no formato de `RegistrationInput`. */
export async function completeMyRegistration(input, context = {}) {
  return implementation().completeMyRegistration(input, context);
}

/**
 * `lookupAddressByPostalCode`: endereço do CEP, pelo ViaCEP (ADR-027). Usada no
 * autocadastro e no endereço da propriedade (TASK-ORG-025).
 */
export async function lookupAddressByPostalCode(postalCode) {
  return implementation().lookupAddressByPostalCode(postalCode);
}

/**
 * Envio da foto de perfil ao Serviço de Arquivos (ADR-015), antes do
 * autocadastro, que leva só o `fileId`. Devolve `{ fileId, verification }`;
 * na API, a verificação do ADR-023 é assíncrona e sempre começa `pending`.
 */
export async function uploadProfilePhoto(file) {
  return implementation().uploadProfilePhoto(file);
}

export { TRANSFERABLE_USER_STATUSES, USER_STATUS, USER_STATUS_LABELS } from "./user-status";
