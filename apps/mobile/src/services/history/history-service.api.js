import { apiRequest } from "../http/client";
import { toQueryString } from "../http/query-string";

// Implementação real do histórico da estrutura, do contrato
// `estrutura-organizacional.openapi.yaml` (SPEC-012). Os papéis do usuário não
// vão para o servidor: ele os deriva do access token.

// O arquivo sai em fluxo e pode trazer até 50.000 itens (pesquisa D9): o prazo é
// maior que o das consultas.
const EXPORT_TIMEOUT_MS = 60000;

/** Os filtros na query, com `action` repetido para mais de um tipo. */
function historyQuery({ page, pageSize, occurredFrom, occurredTo, actions = [] } = {}) {
  const single = toQueryString({ occurredFrom, occurredTo, page, pageSize });
  const repeated = actions.map((action) => `action=${encodeURIComponent(action)}`).join("&");

  if (!repeated) return single;
  return single ? `${single}&${repeated}` : `?${repeated}`;
}

function propertySectorPath(propertyId, sectorId) {
  return `/properties/${encodeURIComponent(propertyId)}/sectors/${encodeURIComponent(sectorId)}`;
}

/** `listPropertyHistory`. */
export async function listPropertyHistory(propertyId, query) {
  return apiRequest(
    `/properties/${encodeURIComponent(propertyId)}/history${historyQuery(query)}`,
    { authenticated: true },
  );
}

/** `listSectorHistory`. */
export async function listSectorHistory(sectorId, query) {
  return apiRequest(`/sectors/${encodeURIComponent(sectorId)}/history${historyQuery(query)}`, {
    authenticated: true,
  });
}

/** `listJobTitleHistory`. */
export async function listJobTitleHistory(jobTitleId, query) {
  return apiRequest(`/job-titles/${encodeURIComponent(jobTitleId)}/history${historyQuery(query)}`, {
    authenticated: true,
  });
}

/** `listPropertySectorHistory`. */
export async function listPropertySectorHistory(propertyId, sectorId, query) {
  return apiRequest(`${propertySectorPath(propertyId, sectorId)}/history${historyQuery(query)}`, {
    authenticated: true,
  });
}

/**
 * `exportPropertySectorHistory`: a resposta de sucesso é o próprio CSV (ADR-018),
 * com os filtros da consulta e sem página. Devolve `{ bytes, contentType,
 * fileName }`.
 */
export async function exportPropertySectorHistory(
  propertyId,
  sectorId,
  { occurredFrom, occurredTo, actions } = {},
) {
  return apiRequest(
    `${propertySectorPath(propertyId, sectorId)}/history/export${historyQuery({
      occurredFrom,
      occurredTo,
      actions,
    })}`,
    {
      authenticated: true,
      responseType: "file",
      accept: "text/csv, application/json",
      timeoutMs: EXPORT_TIMEOUT_MS,
    },
  );
}
