import { selectServiceImplementation } from "../service-mode";
import * as apiImplementation from "./history-service.api";
import * as mockImplementation from "./history-service.mock";

// Fachada do histórico da estrutura (SPEC-012, pesquisa D11): propriedade,
// setor, cargo e setor na propriedade. As telas importam sempre este módulo; a
// escolha entre a API do contrato `estrutura-organizacional.openapi.yaml` e o
// mock acontece aqui.
//
// Consulta: `{ page, pageSize, occurredFrom, occurredTo, actions }`, com as duas
// datas inclusivas, em ISO 8601 UTC, e `actions` como lista de `HistoryAction`.
// Resposta: `{ items: HistoryEntry[], pagination }`, do item mais recente para o
// mais antigo.
//
// `context.roles` só é usado pelo mock, que não tem sessão; a API real deriva as
// permissões do access token.
function implementation() {
  return selectServiceImplementation(apiImplementation, mockImplementation);
}

export async function listPropertyHistory(propertyId, query = {}, { roles } = {}) {
  return implementation().listPropertyHistory(propertyId, query, { roles });
}

export async function listSectorHistory(sectorId, query = {}, { roles } = {}) {
  return implementation().listSectorHistory(sectorId, query, { roles });
}

export async function listJobTitleHistory(jobTitleId, query = {}, { roles } = {}) {
  return implementation().listJobTitleHistory(jobTitleId, query, { roles });
}

/** Itens do setor e as trocas de responsáveis dele naquela propriedade. */
export async function listPropertySectorHistory(propertyId, sectorId, query = {}, { roles } = {}) {
  return implementation().listPropertySectorHistory(propertyId, sectorId, query, { roles });
}

/**
 * O CSV do histórico do setor na propriedade, já baixado: `{ bytes, contentType,
 * fileName }`. Aceita só os filtros, sem página. Quem chama o entrega ao usuário
 * com `deliverFile` (ADR-018).
 */
export async function exportPropertySectorHistory(
  propertyId,
  sectorId,
  { occurredFrom, occurredTo, actions } = {},
  { roles } = {},
) {
  return implementation().exportPropertySectorHistory(
    propertyId,
    sectorId,
    { occurredFrom, occurredTo, actions },
    { roles },
  );
}

export {
  HISTORY_ACTIONS,
  HISTORY_ACTION_LABELS,
  HISTORY_EXPORT_LIMIT_REASON,
  HISTORY_FIELD_LABELS,
  HISTORY_ORIGIN_LABELS,
  HISTORY_PAGE_SIZE,
} from "./history-constants";
