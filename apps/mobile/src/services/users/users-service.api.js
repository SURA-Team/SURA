import { uploadImage } from "../files/files-service.api";
import { apiRequest } from "../http/client";
import { toQueryString } from "../http/query-string";
import { listJobTitles } from "../job-titles/job-titles-service.api";
import { INVITATIONS_PAGE_SIZE, USERS_PAGE_SIZE } from "../mocks/fixtures/users-fixtures";
import { listProperties } from "../properties/properties-service.api";
import {
  getPropertyTypeSectors,
  getSectorJobTitles,
  listSectors,
} from "../sectors/sectors-service.api";

// Implementação real do contrato `usuarios.openapi.yaml`: consulta, inativação e
// convites (TASK-USER-002, TASK-USER-005, TASK-USER-006 e TASK-USER-007). Os
// papéis e o identificador de quem pergunta não vão para o servidor: ele os
// deriva do access token. Por isso `context` é ignorado aqui e só existe na
// assinatura para o mock.

// Maior página aceita pelos serviços (`PageSize` dos contratos).
const MAX_PAGE_SIZE = 100;

const collator = new Intl.Collator("pt-BR");
const byName = (a, b) => collator.compare(a.name, b.name);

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

/** Todos os itens de uma listagem paginada, uma página de 100 por vez. */
async function listAll(list, params = {}) {
  const items = [];
  let page = 1;
  let totalPages = 1;

  do {
    const response = await list({ ...params, page, pageSize: MAX_PAGE_SIZE });
    items.push(...response.items);
    totalPages = response.pagination.totalPages;
    page += 1;
  } while (page <= totalPages);

  return items;
}

const toOption = ({ id, name }) => ({ id, name });

/**
 * Opções dos filtros da lista. **Não existe no contrato de Usuários:** monta as
 * propriedades, os setores e os cargos ativos a partir das listagens de
 * Estrutura Organizacional, que exigem permissões de leitura próprias.
 *
 * Uma listagem recusada com `FORBIDDEN` deixa a chave ausente, e a tela não
 * mostra aquele filtro (SPEC-015, research D7). Com outra falha, o filtro fica
 * sem opções e `isIncomplete` vem verdadeiro, para a tela pedir de novo ao
 * reabrir o painel; sem nenhuma listagem respondida, o erro chega à tela.
 */
export async function getUserFilterOptions() {
  const keys = ["properties", "sectors", "jobTitles"];
  const results = await Promise.allSettled([
    listAll(listProperties),
    listAll(listSectors),
    listAll(listJobTitles),
  ]);
  const isForbidden = (result) =>
    result.status === "rejected" && result.reason?.code === "FORBIDDEN";
  const failure = results.find((result) => result.status === "rejected" && !isForbidden(result));
  if (failure && results.every((result) => result.status === "rejected")) throw failure.reason;

  const options = Object.fromEntries(
    results
      .map((result, index) => [keys[index], result])
      .filter(([, result]) => !isForbidden(result))
      .map(([key, result]) => [
        key,
        result.status === "fulfilled" ? result.value.map(toOption).sort(byName) : [],
      ]),
  );

  return failure ? { ...options, isIncomplete: true } : options;
}

/**
 * Opções do vínculo no convite. **Não existe no contrato:** a operação que
 * informa o escopo do convite está pendente na Especificação de UX/UI —
 * Usuários (seção 5.1). Sem ela, `scope` vem vazio e nada é travado; o servidor
 * continua recusando o que estiver fora do escopo com `FORBIDDEN`.
 *
 * Monta, em Estrutura Organizacional, as propriedades não inativas, os setores
 * do tipo de cada uma (ADR-017) e os cargos ativos de cada setor.
 */
export async function getInvitationOptions() {
  const properties = await listAll(listProperties);

  const types = [...new Set(properties.map((property) => property.type))];
  const sectorsByType = new Map(
    await Promise.all(
      types.map(async (type) => [type, (await getPropertyTypeSectors(type)).sectors]),
    ),
  );

  const sectorIds = [
    ...new Set([...sectorsByType.values()].flat().map((sector) => sector.id)),
  ];
  const jobTitlesBySector = new Map(
    await Promise.all(
      sectorIds.map(async (id) => {
        const { jobTitles } = await getSectorJobTitles(id);

        return [
          id,
          jobTitles
            .filter((jobTitle) => jobTitle.status !== "inactive")
            .map(toOption)
            .sort(byName),
        ];
      }),
    ),
  );

  return {
    scope: {},
    properties: properties.sort(byName).map((property) => ({
      id: property.id,
      name: property.name,
      sectors: (sectorsByType.get(property.type) ?? []).map((sector) => ({
        id: sector.id,
        name: sector.name,
        jobTitles: jobTitlesBySector.get(sector.id) ?? [],
      })),
    })),
  };
}

/**
 * `transferUser`: `POST /users/{id}/transfer` com `TransferInput`. `roles` só
 * vai quando o cargo muda (TASK-USER-018), e `primaryManagers`, só quando vem
 * (SPEC-013). A resposta é o `TransferEnvelope`: devolve `{ user, warnings }`,
 * com os avisos sobre os responsáveis da propriedade, que ficam no nível de topo
 * do envelope, ao lado de `data`.
 */
export async function transferUser(
  id,
  { propertyId, sectorId, jobTitleId, roles, primaryManagers } = {},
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
    },
    withWarnings: true,
  });

  return { user: data, warnings: warnings ?? [] };
}

/**
 * Destinos da transferência. **Não existe no contrato:** as mesmas opções do
 * convite, montadas em Estrutura Organizacional, sem escopo; o servidor recusa
 * com `FORBIDDEN` o destino fora do alcance (seção 12.2 da especificação).
 */
export async function getTransferOptions() {
  const { properties } = await getInvitationOptions();

  return { properties };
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
 * Vínculos da reativação. **Não existe no contrato:** as mesmas opções da
 * transferência (SPEC-016, research D10).
 */
export async function getReactivationOptions() {
  return getTransferOptions();
}
