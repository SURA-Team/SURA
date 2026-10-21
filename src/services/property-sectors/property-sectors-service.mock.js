import { ApiRequestError } from "../http/errors";
import { PERMISSIONS } from "../permissions/permissions-service";
import { findPermissionsByRoles } from "../mocks/fixtures/permissions-fixtures";
import { mockLatency } from "../mocks/mock-latency";
import { MOCK_PROPERTIES } from "../mocks/fixtures/properties-fixtures";
import { MOCK_SECTORS } from "../mocks/fixtures/sectors-fixtures";
import { sectorRefsOfType } from "../mocks/property-type-sectors-store";
import {
  buildSectorHistory,
  buildSectorTeam,
} from "../mocks/fixtures/property-sector-fixtures";

// Setor dentro de uma propriedade (frames PROP 05, 05.1 e 05.2). Só mock: o
// contrato de Estrutura Organizacional não tem operação para o detalhe do setor
// na propriedade, os responsáveis específicos, o histórico nem a exportação
// (pendências da seção 5.7 da especificação de UX/UI).

// Quantas pessoas o detalhe mostra; o frame desenha 5, sem "ver todos".
const COLLABORATORS_PREVIEW_SIZE = 5;

// Estado da execução atual, por `<propriedade>:<setor>`.
const states = new Map();

function notFound(message, code) {
  return new ApiRequestError(message, { status: 404, code });
}

function assertPermission(context, permission) {
  if (findPermissionsByRoles(context?.roles).includes(permission)) return;

  throw new ApiRequestError("Você não tem permissão para esta ação.", {
    status: 403,
    code: "FORBIDDEN",
    details: { requiredPermission: permission },
  });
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
  const collaboratorsCount = Math.max(
    1,
    Math.round(property.collaboratorsCount / sectorCount),
  );
  const team = buildSectorTeam(propertyId, sector, Math.min(collaboratorsCount, 12));
  const state = {
    property: { id: property.id, name: property.name },
    sector: {
      id: sector.id,
      name: sector.name,
      status: MOCK_SECTORS.find((item) => item.id === sector.id)?.status ?? "active",
    },
    collaboratorsCount,
    jobTitlesCount: Math.min(team.length, Math.max(1, Math.ceil(collaboratorsCount / 4))),
    team,
    managerIds: team.length > 0 ? [team[0].id] : [],
    history: buildSectorHistory(team),
  };

  states.set(key, state);
  return state;
}

function present(state) {
  const managers = state.managerIds
    .map((id) => state.team.find((person) => person.id === id))
    .filter(Boolean)
    .map((person) => ({ ...person }));

  return {
    property: { ...state.property },
    sector: { ...state.sector },
    collaboratorsCount: state.collaboratorsCount,
    jobTitlesCount: state.jobTitlesCount,
    managers,
    collaborators: state.team
      .slice(0, COLLABORATORS_PREVIEW_SIZE)
      .map((person) => ({ ...person })),
    // O detalhe mostra as entradas mais recentes; o histórico completo é a 05.2.
    recentHistory: state.history.slice(0, 3).map((entry) => ({ ...entry })),
  };
}

export async function getPropertySector(propertyId, sectorId) {
  await mockLatency();

  return present(stateOf(propertyId, sectorId));
}

/** Pessoas que podem ser responsáveis: a equipe do setor na propriedade. */
export async function listPropertySectorManagerCandidates(propertyId, sectorId) {
  await mockLatency();

  return { items: stateOf(propertyId, sectorId).team.map((person) => ({ ...person })) };
}

/** Substitui a lista completa de responsáveis do setor na propriedade. */
export async function replacePropertySectorManagers(
  propertyId,
  sectorId,
  { managerIds = [] } = {},
  context = {},
) {
  await mockLatency();

  const state = stateOf(propertyId, sectorId);

  assertPermission(context, PERMISSIONS.SECTORS_UPDATE);

  const ids = [...new Set(managerIds)];
  if (ids.some((id) => !state.team.some((person) => person.id === id))) {
    throw new ApiRequestError("Um ou mais campos são inválidos.", {
      status: 400,
      code: "VALIDATION_ERROR",
      details: { field: "managerIds" },
    });
  }

  const before = state.managerIds
    .map((id) => state.team.find((person) => person.id === id)?.name)
    .join(", ");
  const after = ids
    .map((id) => state.team.find((person) => person.id === id)?.name)
    .join(", ");

  state.managerIds = ids;
  state.history.unshift({
    occurredAt: new Date().toISOString(),
    changeType: "manager",
    actorName: "Você",
    title: "Você alterou o responsável",
    description: `${before || "—"} → ${after || "—"}`,
  });

  return present(state);
}

/** Inativa o setor na propriedade. */
export async function inactivatePropertySector(propertyId, sectorId, context = {}) {
  await mockLatency();

  const state = stateOf(propertyId, sectorId);

  assertPermission(context, PERMISSIONS.SECTORS_UPDATE);

  if (state.sector.status === "inactive") {
    throw new ApiRequestError("Este setor já está inativo.", {
      status: 409,
      code: "SECTOR_ALREADY_INACTIVE",
    });
  }

  state.sector = { ...state.sector, status: "inactive" };
  state.history.unshift({
    occurredAt: new Date().toISOString(),
    changeType: "general",
    actorName: "Você",
    title: "Você inativou o setor",
    description: state.property.name,
  });

  return present(state);
}

function filterHistory(state, { periodDays, changeType, actorName }, now) {
  const since = periodDays ? now.getTime() - Number(periodDays) * 86400000 : null;

  return state.history.filter(
    (entry) =>
      (!since || Date.parse(entry.occurredAt) >= since) &&
      (!changeType || entry.changeType === changeType) &&
      (!actorName || entry.actorName === actorName),
  );
}

/** Histórico do setor na propriedade, com os filtros do PROP 05.2. */
export async function listPropertySectorHistory(
  propertyId,
  sectorId,
  filters = {},
) {
  await mockLatency();

  const state = stateOf(propertyId, sectorId);
  const items = filterHistory(state, filters, new Date());

  return {
    items: items.map((entry) => ({ ...entry })),
    actors: [...new Set(state.history.map((entry) => entry.actorName))],
  };
}

function csvCell(value) {
  const text = String(value ?? "");
  return /[;"\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
}

/**
 * CSV do histórico filtrado, com `;` e BOM, no padrão do relatório de setores
 * (ADR-018). Devolve o conteúdo; a tela decide como entregá-lo.
 */
export async function exportPropertySectorHistory(
  propertyId,
  sectorId,
  filters = {},
) {
  await mockLatency();

  const state = stateOf(propertyId, sectorId);
  const items = filterHistory(state, filters, new Date());
  const rows = [
    ["Data", "Responsável", "Alteração", "Detalhe"],
    ...items.map((entry) => [
      entry.occurredAt,
      entry.actorName,
      entry.title,
      entry.description,
    ]),
  ];

  return {
    fileName: `historico-${state.sector.id}-${state.property.id}.csv`,
    mimeType: "text/csv;charset=utf-8",
    totalItems: items.length,
    content: `﻿${rows.map((row) => row.map(csvCell).join(";")).join("\r\n")}`,
  };
}

/** CSV com a equipe do setor na propriedade ("Exportar dados do <setor>"). */
export async function exportPropertySectorData(propertyId, sectorId) {
  await mockLatency();

  const state = stateOf(propertyId, sectorId);
  const rows = [
    ["Nome", "Cargo", "Responsável"],
    ...state.team.map((person) => [
      person.name,
      person.jobTitle,
      state.managerIds.includes(person.id) ? "Sim" : "Não",
    ]),
  ];

  return {
    fileName: `setor-${state.sector.id}-${state.property.id}.csv`,
    mimeType: "text/csv;charset=utf-8",
    totalItems: state.team.length,
    content: `﻿${rows.map((row) => row.map(csvCell).join(";")).join("\r\n")}`,
  };
}
