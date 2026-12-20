import { uploadImage } from "../files/files-service.api";
import { apiRequest } from "../http/client";
import { toQueryString } from "../http/query-string";
import { INVITATIONS_PAGE_SIZE, USERS_PAGE_SIZE } from "../mocks/fixtures/users-fixtures";
import { toFilterOptions, toInvitationOptions, toTransferOptions } from "./structure-options";

// Implementação real do contrato `usuarios.openapi.yaml`: consulta, inativação e
// convites (TASK-USER-002, TASK-USER-005, TASK-USER-006 e TASK-USER-007). Os
// papéis e o identificador de quem pergunta não vão para o servidor: ele os
// deriva do access token. Por isso `context` é ignorado aqui e só existe na
// assinatura para o mock.

/**
 * `listUsers`: sem `filters.status`, o servidor não devolve os inativos.
 * `status` é um valor só, e `pendingInvitation` reúne os convites enviados e os
 * expirados (DEC-012). Sem `sortBy` e `sortOrder`, vale o padrão do contrato:
 * nome, de A a Z.
 */
export async function listUsers({
  page = 1,
  pageSize = USERS_PAGE_SIZE,
  search = "",
  filters = {},
  sortBy,
  sortOrder,
} = {}) {
  return apiRequest(
    `/users${toQueryString({
      page,
      pageSize,
      search: search.trim(),
      status: filters.status,
      role: filters.role,
      propertyId: filters.propertyId,
      sectorId: filters.sectorId,
      jobTitleId: filters.jobTitleId,
      createdFrom: filters.createdFrom,
      createdTo: filters.createdTo,
      sortBy,
      sortOrder,
    })}`,
    { authenticated: true },
  );
}

/** `getUser`: o usuário, inclusive inativo. */
export async function getUser(id) {
  return apiRequest(`/users/${encodeURIComponent(id)}`, { authenticated: true });
}

/**
 * `inactivateUser`: motivo obrigatório; só responde depois da revogação das
 * sessões. `primaryManagers`, opcional, leva o novo principal de cada
 * propriedade em que o usuário é o principal (SPEC-013); vai só quando vem.
 */
export async function inactivateUser(id, { reason, primaryManagers } = {}) {
  return apiRequest(`/users/${encodeURIComponent(id)}/inactivate`, {
    method: "POST",
    authenticated: true,
    body: { reason, ...(primaryManagers ? { primaryManagers } : {}) },
  });
}

/** `inviteUser`: `input` no formato de `InvitationInput`. */
export async function inviteUser(input) {
  return apiRequest("/users/invitations", {
    method: "POST",
    authenticated: true,
    body: input,
  });
}

/** `listInvitations`: convites pendentes enviados por quem pergunta. */
export async function listInvitations({
  page = 1,
  pageSize = INVITATIONS_PAGE_SIZE,
  status,
} = {}) {
  return apiRequest(`/users/invitations${toQueryString({ page, pageSize, status })}`, {
    authenticated: true,
  });
}

/** `resendInvitation`: sem corpo. */
export async function resendInvitation(id) {
  return apiRequest(`/users/${encodeURIComponent(id)}/invitation/resend`, {
    method: "POST",
    authenticated: true,
  });
}

/** `cancelInvitation`: sem corpo. */
export async function cancelInvitation(id) {
  return apiRequest(`/users/${encodeURIComponent(id)}/invitation/cancel`, {
    method: "POST",
    authenticated: true,
  });
}

/** `getMyProfile`: o próprio usuário; o servidor o obtém do token (TASK-USER-021). */
export async function getMyProfile() {
  return apiRequest("/users/me", { authenticated: true });
}

/** `updateMyProfile`: só os campos enviados mudam (SPEC-017, D5). */
export async function updateMyProfile(input) {
  return apiRequest("/users/me", {
    method: "PATCH",
    authenticated: true,
    body: input,
  });
}

/** `completeMyRegistration`: `input` no formato de `RegistrationInput`. */
export async function completeMyRegistration(input) {
  return apiRequest("/users/me/registration", {
    method: "POST",
    authenticated: true,
    body: input,
  });
}

/** `lookupAddressByPostalCode`: CEP com ou sem hífen (TASK-USER-016). */
export async function lookupAddressByPostalCode(postalCode) {
  return apiRequest(`/users/address-lookup${toQueryString({ postalCode })}`, {
    authenticated: true,
  });
}

/**
 * Foto de perfil: envio pelo `uploadImage` do Serviço de Arquivos (criação do
 * registro, envio do binário e `completeFileUpload`, SPEC-001) com
 * `purpose: "profilePhoto"`, que a deixa fora das pastas e da busca. A
 * verificação do ADR-023 é assíncrona, então o resultado começa `pending`; uma
 * recusa posterior não impede o autocadastro (FEAT-USER-013).
 */
export async function uploadProfilePhoto({ uri, fileName, mimeType } = {}) {
  const { fileId } = await uploadImage({
    uri,
    name: fileName ?? undefined,
    contentType: mimeType ?? undefined,
    purpose: "profilePhoto",
  });

  return { fileId, verification: "pending" };
}

/**
 * `getUserFilterOptions`: `GET /users/filter-options` (SPEC-019, T037). Uma só
 * chamada, com as propriedades ativas do escopo de leitura e todos os cargos dos
 * setores; o adaptador devolve as listas planas do painel e a árvore.
 */
export async function getUserFilterOptions() {
  const data = await apiRequest("/users/filter-options", { authenticated: true });

  return toFilterOptions(data);
}

/**
 * `getInvitationOptions`: `GET /users/invitation-options` (SPEC-019, T029). Uma
 * só chamada, com as opções no escopo de `users.invitations.create` e o que esse
 * escopo trava em `scope`.
 */
export async function getInvitationOptions() {
  const data = await apiRequest("/users/invitation-options", { authenticated: true });

  return toInvitationOptions(data);
}

/**
 * `transferUser`: `POST /users/{id}/transfer` com `TransferInput`. `roles` só
 * vai quando o cargo muda (TASK-USER-018), e `primaryManagers`, só quando vem
 * (SPEC-013), como `expectedLink` (SPEC-018). A resposta é o
 * `TransferEnvelope`: devolve `{ user, warnings }`,
 * com os avisos sobre os responsáveis da propriedade, que ficam no nível de topo
 * do envelope, ao lado de `data`.
 */
export async function transferUser(
  id,
  { propertyId, sectorId, jobTitleId, roles, primaryManagers, expectedLink } = {},
) {
  const { data, warnings } = await apiRequest(`/users/${encodeURIComponent(id)}/transfer`, {
    method: "POST",
    authenticated: true,
    body: {
      propertyId,
      sectorId,
      jobTitleId,
      ...(roles ? { roles } : {}),
      ...(primaryManagers ? { primaryManagers } : {}),
      ...(expectedLink ? { expectedLink } : {}),
    },
    withWarnings: true,
  });

  return { user: data, warnings: warnings ?? [] };
}

/**
 * `getUserTransferOptions`: `GET /users/{id}/transfer-options` (SPEC-019, T044).
 * Uma só chamada, com o escopo, os destinos no alcance e o vínculo atual, pelo
 * adaptador comum (`scope`, `properties` e `current`).
 */
export async function getTransferOptions(userId) {
  const data = await apiRequest(`/users/${encodeURIComponent(userId)}/transfer-options`, {
    authenticated: true,
  });

  return toTransferOptions(data);
}

/**
 * `reactivateUser`: `POST /users/{id}/reactivate` com `ReactivationInput` e a
 * chave da confirmação em `Idempotency-Key` (ADR-056).
 */
export async function reactivateUser(id, { officialLink } = {}, idempotencyKey) {
  return apiRequest(`/users/${encodeURIComponent(id)}/reactivate`, {
    method: "POST",
    authenticated: true,
    headers: { "Idempotency-Key": idempotencyKey },
    body: { officialLink },
  });
}

/**
 * Vínculos da reativação: a árvore de `getUserFilterOptions`, inteira para quem
 * tem `users.users.read` sem escopo, exigida de quem reativa (ADR-056). A da
 * transferência recusa o usuário inativo (SPEC-016, research D10).
 */
export async function getReactivationOptions() {
  const { tree } = await getUserFilterOptions();

  return { properties: tree };
}
