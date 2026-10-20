import { apiRequest } from "../http/client";
import { toQueryString } from "../http/query-string";

// Implementação real de `listJobTitles`, do contrato
// `estrutura-organizacional.openapi.yaml`. O catálogo de cargos tem rota
// própria, `/job-titles`, e `role` fica reservado ao papel de autorização
// (ADR-020). `context` só existe na assinatura para o mock.

/** `listJobTitles`: sem `status`, o servidor não devolve os inativos. */
export async function listJobTitles({
  page = 1,
  pageSize,
  search = "",
  status,
  sectorType,
  descendantOf,
  sortOrder,
} = {}) {
  return apiRequest(
    `/job-titles${toQueryString({
      page,
      pageSize,
      sortOrder,
      descendantOf,
      status,
      search: search.trim(),
      sectorType,
    })}`,
    { authenticated: true },
  );
}
