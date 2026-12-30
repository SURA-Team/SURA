import { selectServiceImplementation } from "../service-mode";
import * as apiImplementation from "./properties-service.api";
import * as mockImplementation from "./properties-service.mock";
import { withPropertyManagers } from "./property-managers";

// Fachada pública do serviço de propriedades (TASK-ORG-012). As telas importam
// sempre este módulo; a escolha entre a API do contrato
// `estrutura-organizacional.openapi.yaml` e o mock acontece aqui.
//
// `context.roles` só é usado pelo mock, que não tem sessão; a API real deriva as
// permissões do access token.
//
// Toda propriedade devolvida passa por `withPropertyManagers` (SPEC-013): as
// telas leem só `managers`, e `managerId` e `managerName` ficam como fallback de
// leitura.
function implementation() {
  return selectServiceImplementation(apiImplementation, mockImplementation);
}

function withManagersAndEtag({ property, etag }) {
  return { property: withPropertyManagers(property), etag };
}

/** `{ items, pagination }`. `filters`: `type`, `region` e `status`. */
export async function listProperties({
  page,
  pageSize,
  search,
  filters,
  sortBy,
  sortOrder,
} = {}) {
  const result = await implementation().listProperties({
    page,
    pageSize,
    search,
    filters,
    sortBy,
    sortOrder,
  });

  return { ...result, items: (result?.items ?? []).map(withPropertyManagers) };
}

/** `{ property, etag }`. */
export async function getProperty(id) {
  return withManagersAndEtag(await implementation().getProperty(id));
}

/**
 * Colaboradores vinculados à propriedade (SPEC-018): `{ items, pagination }`,
 * com `{ id, name?, email?, sector, jobTitle? }`. Sem convites, e sem `name`
 * para quem ainda não concluiu o autocadastro. `pendingInvitationsCount` vem só na
 * primeira página, sem busca, e pode faltar (pesquisa D5).
 */
export async function listPropertyLinkedUsers(id, { page, pageSize, search } = {}, context = {}) {
  return implementation().listPropertyLinkedUsers(id, { page, pageSize, search }, context);
}

/** `{ types, states, regions? }`, cada um com `{ label, value }`. */
export async function getPropertyFormOptions() {
  return implementation().getPropertyFormOptions();
}

/**
 * Endereço do CEP pelo Serviço de Estrutura Organizacional (SPEC-005, D6;
 * ADR-027 e DOC-058): `{ postalCode, street, district, city, stateCode }`.
 * Rejeita com `ADDRESS_NOT_FOUND` quando o endereço não é encontrado.
 */
export async function lookupPropertyAddress(postalCode) {
  return implementation().lookupPropertyAddress(postalCode);
}

/** `{ items }` com `{ id, name, phone?, email? }`. */
export async function listPropertyManagers({ query, limit, propertyId } = {}) {
  return implementation().listPropertyManagers({ query, limit, propertyId });
}

/**
 * `input` no formato de `PropertyInput`, com `managers` (SPEC-013); devolve a
 * propriedade criada.
 */
export async function createProperty(input, context = {}) {
  return withPropertyManagers(await implementation().createProperty(input, context));
}

/** `input` no formato de `PropertyUpdateInput`; devolve `{ property, etag }`. */
export async function updateProperty(id, input, { etag, roles } = {}) {
  return withManagersAndEtag(await implementation().updateProperty(id, input, { etag, roles }));
}

/**
 * Devolve `{ property, etag, effects }`, com os convites cancelados em
 * `effects.cancelledInvitationsCount` (SPEC-010, D19).
 */
export async function inactivateProperty(id, { etag, roles } = {}) {
  const result = await implementation().inactivateProperty(id, { etag, roles });

  return { ...withManagersAndEtag(result), effects: result.effects };
}

/**
 * Consulta prévia da inativação (SPEC-010, FR-017): `{ blocked, code, details }`,
 * com o mesmo `details` da recusa, inclusive sem bloqueio.
 */
export async function getPropertyInactivationImpact(id, context = {}) {
  return implementation().getPropertyInactivationImpact(id, context);
}

/**
 * Reativa a propriedade inativa com os responsáveis escolhidos
 * (`PropertyActivateInput.managers`, TASK-ORG-024 e SPEC-013); devolve
 * `{ property, etag }`.
 */
export async function activateProperty(id, { managers } = {}, { etag, roles } = {}) {
  return withManagersAndEtag(
    await implementation().activateProperty(id, { managers }, { etag, roles }),
  );
}

export { MANAGER_SEARCH_DEFAULT_LIMIT } from "./properties-service.mock";
export {
  PROPERTY_STATUS,
  PROPERTY_STATUS_LABELS,
  PROPERTY_STATUS_VALUES,
  isPropertyStatus,
} from "./property-status";
