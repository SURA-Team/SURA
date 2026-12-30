import { apiRequest } from "../http/client";
import { toQueryString } from "../http/query-string";

// Implementação real do contrato `estrutura-organizacional.openapi.yaml`,
// operações de propriedades (TASK-ORG-012). Os papéis do usuário não vão para o
// servidor: ele os deriva do access token. Por isso `context` é ignorado aqui e
// só existe na assinatura para o mock.
//
// As respostas vão como vieram: a fachada (`properties-service.js`) lê
// `managers`, com `managerId` e `managerName` como fallback (SPEC-013).

/**
 * `listProperties`: sem `status`, o servidor não devolve as inativas. `sortBy`
 * é `name` ou `createdAt`; só com `sortOrder`, ordena pelo nome. Sem os dois,
 * vale o padrão do contrato, que também é o nome em ordem crescente.
 */
export async function listProperties({
  page = 1,
  pageSize,
  search = "",
  filters = {},
  sortBy,
  sortOrder,
} = {}) {
  return apiRequest(
    `/properties${toQueryString({
      page,
      pageSize,
      sortBy: sortBy ?? (sortOrder ? "name" : undefined),
      sortOrder,
      search: search.trim(),
      type: filters.type,
      region: filters.region,
      status: filters.status,
    })}`,
    { authenticated: true },
  );
}

/** `getProperty`, com o `ETag` para a edição e a inativação (ADR-017). */
export async function getProperty(id) {
  const { data, etag } = await apiRequest(
    `/properties/${encodeURIComponent(id)}`,
    { authenticated: true, withEtag: true },
  );

  return { property: data, etag };
}

/**
 * `listPropertyLinkedUsers` (SPEC-018): a propriedade inteira, sem `sectorId`.
 * `search` procura no nome, sem diferenciar maiúsculas e acentos.
 */
export async function listPropertyLinkedUsers(id, { page = 1, pageSize, search = "" } = {}) {
  return apiRequest(
    `/properties/${encodeURIComponent(id)}/linked-users${toQueryString({
      page,
      pageSize,
      search: search.trim(),
    })}`,
    { authenticated: true },
  );
}

export async function getPropertyFormOptions() {
  return apiRequest("/properties/form-options", { authenticated: true });
}

/**
 * `lookupPropertyAddressByPostalCode`: CEP com ou sem hífen (SPEC-005, D6). O
 * servidor consulta o ViaCEP; o aplicativo nunca o chama direto (ADR-027).
 */
export async function lookupPropertyAddress(postalCode) {
  return apiRequest(`/properties/address-lookup${toQueryString({ postalCode })}`, {
    authenticated: true,
  });
}

/**
 * `listPropertyManagers`: devolve `{ items }`. `propertyId` vai na edição e na
 * reativação, e não no cadastro (SPEC-020, D7).
 */
export async function listPropertyManagers({ query = "", limit, propertyId } = {}) {
  return apiRequest(
    `/properties/managers${toQueryString({ query: query.trim(), limit, propertyId })}`,
    { authenticated: true },
  );
}

/**
 * `createProperty`: `input` já no formato de `PropertyInput`, com os
 * responsáveis em `managers` (SPEC-013).
 */
export async function createProperty(input) {
  return apiRequest("/properties", {
    method: "POST",
    authenticated: true,
    body: input,
  });
}

/** `updateProperty`: `input` no formato de `PropertyUpdateInput`, sem `type`. */
export async function updateProperty(id, input, { etag } = {}) {
  const { data, etag: nextEtag } = await apiRequest(
    `/properties/${encodeURIComponent(id)}`,
    {
      method: "PUT",
      authenticated: true,
      body: input,
      headers: etag ? { "If-Match": etag } : undefined,
      withEtag: true,
    },
  );

  return { property: data, etag: nextEtag };
}

/**
 * `inactivateProperty`: sem corpo, com `If-Match`. `effects` traz os convites
 * cancelados (SPEC-010, D19).
 */
export async function inactivateProperty(id, { etag } = {}) {
  const { data, etag: nextEtag, effects } = await apiRequest(
    `/properties/${encodeURIComponent(id)}/inactivate`,
    {
      method: "POST",
      authenticated: true,
      headers: etag ? { "If-Match": etag } : undefined,
      withEtag: true,
      withEffects: true,
    },
  );

  return { property: data, etag: nextEtag, effects };
}

/** `getPropertyInactivationImpact`: `{ blocked, code, details }` (SPEC-010, FR-017). */
export async function getPropertyInactivationImpact(id) {
  return apiRequest(`/properties/${encodeURIComponent(id)}/inactivation-impact`, {
    authenticated: true,
  });
}

/**
 * `activateProperty`: `PropertyActivateInput` (`managers`, de 1 a 5, com um
 * principal; SPEC-013), com `If-Match`. `managerId` deixou de ser aceito.
 */
export async function activateProperty(id, { managers } = {}, { etag } = {}) {
  const { data, etag: nextEtag } = await apiRequest(
    `/properties/${encodeURIComponent(id)}/activate`,
    {
      method: "POST",
      authenticated: true,
      body: { managers },
      headers: etag ? { "If-Match": etag } : undefined,
      withEtag: true,
    },
  );

  return { property: data, etag: nextEtag };
}
