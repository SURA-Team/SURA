import { listJobTitles } from "@/services/job-titles/job-titles-service";
import { listRoles } from "@/services/job-title-roles/job-title-roles-service";
import { listSectors } from "@/services/sectors/sectors-service";

// Leituras completas de Vínculos: as seleções (setores do tipo e cargos do
// setor) mostram todos os itens ativos (D14 revista em 2026-12-09), e o seletor
// de cargo superior e os perfis vêm de listas paginadas, lidas página a página
// até o fim.

// Máximo de `pageSize` dos contratos.
const MAX_PAGE_SIZE = 100;

async function readAllPages(readPage) {
  const items = [];
  let page = 1;
  let totalPages = 1;

  do {
    const response = await readPage({ page, pageSize: MAX_PAGE_SIZE });
    items.push(...response.items);
    totalPages = response.pagination?.totalPages ?? 1;
    page += 1;
  } while (page <= totalPages);

  return items;
}

/** Setores ativos: sem `status`, os inativos não vêm. */
export function listAllActiveSectors() {
  return readAllPages((params) => listSectors(params));
}

/** Cargos ativos do catálogo: sem `status`, os inativos não vêm. */
export function listAllActiveJobTitles(context) {
  return readAllPages((params) => listJobTitles(params, context));
}

/**
 * Identificadores dos cargos abaixo de `jobTitleId` na árvore, diretos e
 * indiretos: `listJobTitles` com `descendantOf` (ADR-030, TASK-ORG-067). Sem
 * `status`, só os ativos, que são os oferecidos no seletor.
 */
export async function listAllDescendantJobTitleIds(jobTitleId, context) {
  const descendants = await readAllPages((params) =>
    listJobTitles({ ...params, descendantOf: jobTitleId }, context),
  );

  return new Set(descendants.map((item) => item.id));
}

/** Todos os perfis, inclusive o `admin`. */
export function listAllRoles(context) {
  return readAllPages((params) => listRoles(params, context));
}
