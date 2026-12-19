import { apiRequest } from "../http/client";
import { toQueryString } from "../http/query-string";

// Implementação real do contrato `estrutura-organizacional.openapi.yaml`,
// operações de setores e de setores do tipo de propriedade (TASK-ORG-006). Os
// papéis do usuário não vão para o servidor: ele os deriva do access token. Por
// isso `context` é ignorado aqui e só existe na assinatura para o mock.

/**
 * Filtros de `listSectors` e de `exportSectorsReport`: `status` só quando quem
 * chama o informa (a lista de setores sempre informa; Vínculos não), e `search`
 * só quando não vazio (SPEC-006, D2).
 */
function sectorFilterParams({ search = "", filters = {} } = {}) {
  return {
    status: filters.status,
    search: search.trim(),
    presence: filters.presence,
    type: filters.type,
  };
}

/**
 * `listSectors`: sem `status`, o servidor não devolve os inativos. Com
 * `sortOrder`, ordena pelo nome (`sortBy=name`).
 */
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
      sortBy: sortOrder ? "name" : undefined,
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

/** `listSectorPropertyManagement` (SPEC-011). */
export async function listSectorPropertyManagement(
  sectorId,
  { page = 1, pageSize, search = "", filters = {} } = {},
) {
  return apiRequest(
    `/sectors/${encodeURIComponent(sectorId)}/property-management${toQueryString({
      page,
      pageSize,
      search: search || undefined,
      status: filters.status || undefined,
      region: filters.region || undefined,
    })}`,
    { authenticated: true },
  );
}

/** `getPropertyTypeSectors`, com o `ETag` dos setores do tipo (ADR-017). */
export async function getPropertyTypeSectors(type) {
  const { data, etag } = await apiRequest(
    `/property-types/${encodeURIComponent(type)}/sectors`,
    { authenticated: true, withEtag: true },
  );

  return {
    type: data?.type ?? type,
    sectors: data?.sectors ?? [],
    // Só na consulta; ausente para quem não vê o número (SPEC-011).
    propertiesCount: data?.propertiesCount,
    etag,
  };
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

/** `getSectorFormOptions`: `{ types }`. */
export async function getSectorFormOptions() {
  return apiRequest("/sectors/form-options", { authenticated: true });
}

/** `getSector`, com o `ETag` para a edição e a inativação (ADR-017). */
export async function getSector(id) {
  const { data, etag } = await apiRequest(`/sectors/${encodeURIComponent(id)}`, {
    authenticated: true,
    withEtag: true,
  });

  return { sector: data, etag };
}

/** `createSector`: `input` com `name` e `type` (RN-ORG-200). */
export async function createSector(input) {
  return apiRequest("/sectors", {
    method: "POST",
    authenticated: true,
    body: input,
  });
}

/** `updateSector`: `input` no formato de `SectorUpdateInput`, com `If-Match`. */
export async function updateSector(id, input, { etag } = {}) {
  const { data, etag: nextEtag } = await apiRequest(`/sectors/${encodeURIComponent(id)}`, {
    method: "PUT",
    authenticated: true,
    body: input,
    headers: etag ? { "If-Match": etag } : undefined,
    withEtag: true,
  });

  return { sector: data, etag: nextEtag };
}

/** `inactivateSector`: sem corpo, com `If-Match`. */
export async function inactivateSector(id, { etag } = {}) {
  const { data, etag: nextEtag } = await apiRequest(
    `/sectors/${encodeURIComponent(id)}/inactivate`,
    {
      method: "POST",
      authenticated: true,
      headers: etag ? { "If-Match": etag } : undefined,
      withEtag: true,
    },
  );

  return { sector: data, etag: nextEtag };
}

/** `activateSector`: sem corpo, com `If-Match`. */
export async function activateSector(id, { etag } = {}) {
  const { data, etag: nextEtag } = await apiRequest(
    `/sectors/${encodeURIComponent(id)}/activate`,
    {
      method: "POST",
      authenticated: true,
      headers: etag ? { "If-Match": etag } : undefined,
      withEtag: true,
    },
  );

  return { sector: data, etag: nextEtag };
}

/** `getSectorJobTitles`, com o `ETag` da lista de cargos do setor. */
export async function getSectorJobTitles(id) {
  const { data, etag } = await apiRequest(`/sectors/${encodeURIComponent(id)}/job-titles`, {
    authenticated: true,
    withEtag: true,
  });

  return { sectorId: data?.sectorId ?? id, jobTitles: data?.jobTitles ?? [], etag };
}

/**
 * `replaceSectorJobTitles`: envia sempre a lista completa pretendida, com
 * `If-Match` (ADR-017).
 */
export async function replaceSectorJobTitles(id, { jobTitleIds }, { etag } = {}) {
  const { data, etag: nextEtag } = await apiRequest(
    `/sectors/${encodeURIComponent(id)}/job-titles`,
    {
      method: "PUT",
      authenticated: true,
      body: { jobTitleIds },
      headers: etag ? { "If-Match": etag } : undefined,
      withEtag: true,
    },
  );

  return { sectorId: data?.sectorId ?? id, jobTitles: data?.jobTitles ?? [], etag: nextEtag };
}
