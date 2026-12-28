import { ApiRequestError } from "../http/errors";
import { PERMISSIONS } from "../permissions/permissions-service";
import { findPermissionsByRoles } from "../mocks/fixtures/permissions-fixtures";
import { mockLatency } from "../mocks/mock-latency";
import { MOCK_PROPERTIES } from "../mocks/fixtures/properties-fixtures";
import { findSectorRecord } from "../mocks/sectors-store";
import { sectorRefsOfType } from "../mocks/property-type-sectors-store";
import { readPropertyManagers } from "../properties/property-managers";
import { buildSectorTeam } from "../mocks/fixtures/property-sector-fixtures";
import { recordPropertySectorManagers } from "../mocks/history-store";

// Setor dentro de uma propriedade no modo mock (SPEC-009, pesquisa D9), no
// formato do contrato `estrutura-organizacional.openapi.yaml`:
// `getPropertySector`, `getPropertySectorManagers`,
// `replacePropertySectorManagers` (lista `{userId, primary}` com `If-Match`) e
// `listPropertyLinkedUsers` com `sectorId`. Sem "Inativar" nem "Exportar
// dados" (DOC-068, q11 e q15). O histórico é do `history-service` (SPEC-012):
// aqui a troca dos responsáveis só grava o item dela.

const MAX_MANAGERS = 5;
const DEFAULT_PAGE_SIZE = 20;

// Estado da execução atual, por `<propriedade>:<setor>`.
const states = new Map();

function notFound(message, code) {
  return new ApiRequestError(message, { status: 404, code });
}

function invalid(field) {
  return new ApiRequestError("Um ou mais campos são inválidos.", {
    status: 400,
    code: "VALIDATION_ERROR",
    details: { field },
  });
}

function assertPermission(context, permission) {
  if (findPermissionsByRoles(context?.roles).includes(permission)) return;

  throw new ApiRequestError("Você não tem permissão para esta ação.", {
    status: 403,
    code: "FORBIDDEN",
    details: { requiredPermission: permission },
  });
}

function normalizeSearchValue(value = "") {
  return String(value)
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .trim()
    .toLowerCase();
}

function slug(text) {
  return normalizeSearchValue(text).replace(/[^a-z0-9]+/g, "-");
}

function stateOf(propertyId, sectorId) {
  const key = `${propertyId}:${sectorId}`;
  if (states.has(key)) return states.get(key);

  const property = MOCK_PROPERTIES.find((item) => item.id === propertyId);
  if (!property) throw notFound("Propriedade não encontrada.", "PROPERTY_NOT_FOUND");

  // Os setores da propriedade são os vigentes do seu tipo (ADR-017).
  const sectors = sectorRefsOfType(property.type);
  const sector = sectors.find((item) => item.id === sectorId);
  if (!sector) throw notFound("Setor não encontrado.", "SECTOR_NOT_FOUND");

  const sectorCount = Math.max(1, sectors.length);
  const teamSize = Math.min(12, Math.max(1, Math.round(property.teamSize / sectorCount)));
  const team = buildSectorTeam(propertyId, sector, teamSize).map((person) => ({
    id: person.id,
    name: person.name,
    jobTitle: { id: `jt-${slug(person.jobTitle)}`, name: person.jobTitle },
  }));
  const record = findSectorRecord(sector.id);
  const state = {
    property,
    sector: {
      id: sector.id,
      code: record?.code ?? `SET-${sector.id}`,
      name: sector.name,
      type: record?.type ?? "operational",
    },
    team,
    // A propriedade inativa não tem responsáveis de setor (RN-ORG-21).
    managers:
      team.length > 0 && property.status !== "inactive" ? [{ id: team[0].id, primary: true }] : [],
    version: 1,
  };

  states.set(key, state);
  return state;
}

function personOf(state, id) {
  return state.team.find((person) => person.id === id);
}

/** Responsáveis como referências do histórico, com o principal primeiro. */
function managerReferences(state, managers) {
  return [...managers]
    .sort((a, b) => Number(b.primary) - Number(a.primary))
    .map(({ id }) => ({ id, name: personOf(state, id)?.name ?? null }));
}

function presentManagers(state) {
  return state.managers.map(({ id, primary }) => {
    const name = personOf(state, id)?.name;
    return { id, ...(name ? { name } : {}), primary };
  });
}

/** Sem principal do setor, vale o principal da propriedade (RN-ORG-46 e RN-ORG-48). */
function presentReference(state) {
  const primary = state.managers.find((manager) => manager.primary);
  if (primary) {
    const name = personOf(state, primary.id)?.name;
    return { source: "sector", manager: { id: primary.id, ...(name ? { name } : {}) } };
  }

  const propertyPrimary = readPropertyManagers(state.property).find((manager) => manager.primary);
  return propertyPrimary
    ? {
        source: "property",
        manager: {
          id: propertyPrimary.id,
          ...(propertyPrimary.name ? { name: propertyPrimary.name } : {}),
        },
      }
    : { source: "property" };
}

function jobTitlesOf(state) {
  const byId = new Map(state.team.map((person) => [person.jobTitle.id, person.jobTitle]));
  return [...byId.values()].map((jobTitle) => ({ ...jobTitle }));
}

function etagOf(state) {
  return `"v${state.version}"`;
}

function presentManagersPayload(state) {
  return {
    propertyId: state.property.id,
    sectorId: state.sector.id,
    managers: presentManagers(state),
    reference: presentReference(state),
    etag: etagOf(state),
  };
}

/** `getPropertySector`, com o `ETag` da lista de responsáveis. */
export async function getPropertySector(propertyId, sectorId) {
  await mockLatency();

  const state = stateOf(propertyId, sectorId);

  return {
    propertyId: state.property.id,
    sector: { ...state.sector },
    link: {
      status: state.team.length > 0 ? "withCollaborators" : "withoutCollaborators",
      propertyType: state.property.type,
    },
    managers: presentManagers(state),
    reference: presentReference(state),
    collaboratorsCount: state.team.length,
    jobTitles: jobTitlesOf(state),
    etag: etagOf(state),
  };
}

/** `getPropertySectorManagers`. */
export async function getPropertySectorManagers(propertyId, sectorId) {
  await mockLatency();

  return presentManagersPayload(stateOf(propertyId, sectorId));
}

function assertManagersInput(state, managers) {
  if (!Array.isArray(managers) || managers.length > MAX_MANAGERS) throw invalid("managers");

  const seen = new Set();
  managers.forEach((manager, index) => {
    if (!manager?.userId || seen.has(manager.userId)) throw invalid(`managers[${index}].userId`);
    seen.add(manager.userId);
  });

  if (managers.length >= 2 && managers.filter((manager) => manager.primary).length !== 1) {
    throw invalid("managers");
  }

  // Só colaboradores do setor naquela propriedade (DOC-068, q8).
  managers.forEach((manager, index) => {
    if (!personOf(state, manager.userId)) throw invalid(`managers[${index}].userId`);
  });
}

/**
 * `replacePropertySectorManagers`: a lista completa `{userId, primary}`, com o
 * `ETag` lido em `If-Match` (ADR-017). Um único item vira o principal.
 */
export async function replacePropertySectorManagers(
  propertyId,
  sectorId,
  { managers = [] } = {},
  { etag, roles } = {},
) {
  await mockLatency();

  const state = stateOf(propertyId, sectorId);

  assertPermission({ roles }, PERMISSIONS.PROPERTY_SECTOR_MANAGERS_UPDATE);

  if (!etag) {
    throw new ApiRequestError("Envie a versão lida para salvar.", {
      status: 428,
      code: "PRECONDITION_REQUIRED",
    });
  }
  if (state.property.status === "inactive") {
    throw new ApiRequestError("Esta propriedade já está inativa.", {
      status: 409,
      code: "PROPERTY_ALREADY_INACTIVE",
    });
  }

  assertManagersInput(state, managers);

  if (etag !== etagOf(state)) {
    throw new ApiRequestError("Outra pessoa alterou esta lista.", {
      status: 412,
      code: "PRECONDITION_FAILED",
    });
  }

  const next = managers.map(({ userId, primary }) => ({
    id: userId,
    primary: managers.length === 1 ? true : Boolean(primary),
  }));
  const before = state.managers.map((manager) => personOf(state, manager.id)?.name).join(", ");
  const after = next.map((manager) => personOf(state, manager.id)?.name).join(", ");
  const changed =
    before !== after ||
    state.managers.find((manager) => manager.primary)?.id !==
      next.find((manager) => manager.primary)?.id;

  // A troca que não muda nada não gera nova versão (pesquisa D10).
  if (changed) {
    recordPropertySectorManagers(
      state.property,
      state.sector,
      managerReferences(state, state.managers),
      managerReferences(state, next),
    );
    state.managers = next;
    state.version += 1;
  }

  return presentManagersPayload(state);
}

/**
 * `listPropertyLinkedUsers` com `sectorId`: os colaboradores do setor na
 * propriedade, com `search` no nome, sem diferenciar maiúsculas e acentos.
 */
export async function listPropertySectorCollaborators(
  propertyId,
  sectorId,
  { page = 1, pageSize = DEFAULT_PAGE_SIZE, search = "" } = {},
) {
  await mockLatency();

  const state = stateOf(propertyId, sectorId);
  const term = normalizeSearchValue(search);
  const matching = state.team.filter(
    (person) => !term || normalizeSearchValue(person.name).includes(term),
  );
  const totalPages = Math.max(1, Math.ceil(matching.length / pageSize));
  const start = (page - 1) * pageSize;

  return {
    items: matching.slice(start, start + pageSize).map((person) => ({
      id: person.id,
      name: person.name,
      sector: { id: state.sector.id, name: state.sector.name },
      jobTitle: { ...person.jobTitle },
    })),
    pagination: { page, pageSize, totalItems: matching.length, totalPages },
  };
}
