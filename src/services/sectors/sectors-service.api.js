import { apiRequest } from "../http/client";
import { toQueryString } from "../http/query-string";

// Implementação real do contrato `estrutura-organizacional.openapi.yaml`,
// operações de setores e de setores do tipo de propriedade (TASK-ORG-006). Os
// papéis do usuário não vão para o servidor: ele os deriva do access token. Por
// isso `context` é ignorado aqui e só existe na assinatura para o mock.

function sectorFilterParams({ search = "", filters = {} } = {}) {
  return {
    status: filters.status,
    search: search.trim(),
    presence: filters.presence,
    type: filters.type,
  };
}

/** `listSectors`: sem `status`, o servidor não devolve os inativos. */
export async function listSectors({
  page = 1,
  pageSize,
  search = "",
  filters = {},
  sortOrder,
} = {}) {
  return apiRequest(
    `/sectors${toQueryString({
      page,
      pageSize,
      sortOrder,
      ...sectorFilterParams({ search, filters }),
    })}`,
    { authenticated: true },
  );
}

/** `getSectorPresenceRanking`: `{ metric, items, max }`. */
export async function getSectorPresenceRanking({ metric, limit } = {}) {
  return apiRequest(
    `/sectors/presence-ranking${toQueryString({
      metric,
      limit: Number.isFinite(limit) ? limit : undefined,
    })}`,
    { authenticated: true },
  );
}

/**
 * `exportSectorsReport`: a resposta de sucesso é o próprio CSV (ADR-018). A
 * requisição leva o cabeçalho `Authorization`, como as demais; devolve
 * `{ bytes, contentType, fileName }`.
 */
export async function exportSectorsReport({ search = "", filters = {} } = {}) {
  return apiRequest(
    `/sectors/report${toQueryString(sectorFilterParams({ search, filters }))}`,
    {
      authenticated: true,
      responseType: "file",
      accept: "text/csv, application/json",
    },
  );
}

/** `getPropertyTypeSectors`, com o `ETag` dos setores do tipo (ADR-017). */
export async function getPropertyTypeSectors(type) {
  const { data, etag } = await apiRequest(
    `/property-types/${encodeURIComponent(type)}/sectors`,
    { authenticated: true, withEtag: true },
  );

  return { type: data?.type ?? type, sectors: data?.sectors ?? [], etag };
}

/**
 * `replacePropertyTypeSectors`: envia sempre a lista completa pretendida, e não
 * a diferença, com `If-Match` (ADR-017).
 */
export async function replacePropertyTypeSectors(type, { sectorIds }, { etag } = {}) {
  const { data, etag: nextEtag } = await apiRequest(
    `/property-types/${encodeURIComponent(type)}/sectors`,
    {
      method: "PUT",
      authenticated: true,
      body: { sectorIds },
      headers: etag ? { "If-Match": etag } : undefined,
      withEtag: true,
    },
  );

  return { type: data?.type ?? type, sectors: data?.sectors ?? [], etag: nextEtag };
}
