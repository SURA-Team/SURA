import { listJobTitles } from "@/services/job-titles/job-titles-service";
import { listRoles } from "@/services/job-title-roles/job-title-roles-service";
import { listSectors } from "@/services/sectors/sectors-service";

// Leituras completas das seleções de Vínculos: os itens que podem ser marcados
// vêm de listas paginadas, lidas página a página até o fim.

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

/** Todos os perfis, inclusive o `admin`. */
export function listAllRoles(context) {
  return readAllPages((params) => listRoles(params, context));
}
