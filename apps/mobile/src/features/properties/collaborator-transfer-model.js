// Regras da transferência de colaboradores em lote (SPEC-018, data-model.md), sem
// tela nem texto. O lote existe só no aplicativo: cada colaborador é uma chamada
// de `transferUser`.
import { TRANSFER_REASON } from "./collaborator-transfer-reasons";

/** Situação de cada colaborador do lote. */
export const TRANSFER_STATUS = Object.freeze({
  PENDING: "pending",
  TRANSFERRED: "transferred",
  REFUSED: "refused",
  // O lote parou antes; `unanswered` marca o que ficou sem resposta.
  NOT_PROCESSED: "notProcessed",
});

/** Conclusão do lote: cada uma tem o próprio frame (PROP 18.20 a 18.23). */
export const BATCH_CONCLUSION = Object.freeze({
  COMPLETED: "completed",
  INTERRUPTED: "interrupted",
  PARTIAL: "partial",
  REFUSED: "refused",
});

/**
 * O que a seleção guarda de um `LinkedUser`: o setor e o cargo mostrados na
 * lista, que vão no pedido. `name` e `jobTitle` podem faltar.
 */
export function toSelectedCollaborator({ id, name, sector, jobTitle }) {
  return {
    id,
    name,
    sectorId: sector?.id,
    sectorName: sector?.name,
    jobTitleId: jobTitle?.id,
    jobTitleName: jobTitle?.name,
  };
}

export function isCollaboratorSelected(selected, id) {
  return selected.some((item) => item.id === id);
}

/**
 * Marca ou desmarca, por `id` e na ordem da escolha. A seleção não depende da
 * página nem da busca: quem saiu da lista na tela continua marcado.
 */
export function toggleCollaborator(selected, linkedUser) {
  return isCollaboratorSelected(selected, linkedUser.id)
    ? selected.filter((item) => item.id !== linkedUser.id)
    : [...selected, toSelectedCollaborator(linkedUser)];
}

/**
 * "M" de "N de M selecionados": o total da última consulta sem busca. A resposta
 * de uma busca não o altera (D4).
 */
export function nextLinkedTotal(currentTotal, { search, totalItems }) {
  return search ? currentTotal : totalItems;
}

/**
 * Corpo de `transferUser`: o destino, com o setor e o cargo atuais, e o vínculo
 * mostrado na lista. Nunca leva `roles` nem `primaryManagers` (FR-004).
 */
export function toBatchTransferInput(originPropertyId, destinationPropertyId, item) {
  const { sectorId, jobTitleId } = item;

  return {
    propertyId: destinationPropertyId,
    sectorId,
    jobTitleId,
    expectedLink: { propertyId: originPropertyId, sectorId, jobTitleId },
  };
}

export function countByStatus(results, status) {
  return results.filter((result) => result.status === status).length;
}

/** Os resultados antes do primeiro envio. */
export function pendingResults(items) {
  return items.map(({ id }) => ({ id, status: TRANSFER_STATUS.PENDING }));
}

/**
 * Os resultados antes de "Tentar novamente" (D7): os transferidos ficam como
 * estão, e os demais voltam a pendentes. Quem ficou sem resposta continua com a
 * marca, porque o servidor pode já tê-lo transferido. Quem parou o lote leva
 * `stoppedBatch` e é enviado por último, para não barrar os outros de novo.
 */
export function resultsToRetry(results) {
  return results.map((result) => {
    if (result.status === TRANSFER_STATUS.TRANSFERRED) return result;

    return {
      id: result.id,
      status: TRANSFER_STATUS.PENDING,
      ...(result.unanswered ? { unanswered: true } : null),
      ...(result.stillFinishing ? { stillFinishing: true } : null),
      ...(result.failure ? { stoppedBatch: true } : null),
    };
  });
}

/** Por que o lote parou, para o texto do resultado. */
export const STOP_CAUSE = Object.freeze({
  CONNECTION: "connection",
  SESSION_ENDED: "sessionEnded",
  RATE_LIMITED: "rateLimited",
  SERVICE: "service",
});

/**
 * Causa da parada do lote. O tempo esgotado também vem sem `status`, mas a causa
 * é a demora do serviço. A sessão encerrada já levou o app ao login (cliente
 * HTTP), e o 429 é o excesso de pedidos (ADR-009): nenhum dos dois é o serviço
 * indisponível.
 */
export function stopCause(results) {
  const failure = results.find((result) => result.failure)?.failure;

  if (failure?.status === 0 && failure.code !== "REQUEST_TIMEOUT") return STOP_CAUSE.CONNECTION;
  if (failure?.status === 401) return STOP_CAUSE.SESSION_ENDED;
  if (failure?.status === 429) return STOP_CAUSE.RATE_LIMITED;

  return STOP_CAUSE.SERVICE;
}

/** Se o lote parou por falta de conexão. */
export function hasLostConnection(results) {
  return stopCause(results) === STOP_CAUSE.CONNECTION;
}

/**
 * Conclusão do lote. Só é `COMPLETED` quando todos foram confirmados pelo
 * servidor: a tela não pode afirmar o que não sabe.
 */
export function concludeBatch(results) {
  const transferred = countByStatus(results, TRANSFER_STATUS.TRANSFERRED);
  const refused = countByStatus(results, TRANSFER_STATUS.REFUSED);

  if (results.length > 0 && transferred === results.length) return BATCH_CONCLUSION.COMPLETED;
  if (transferred + refused < results.length) return BATCH_CONCLUSION.INTERRUPTED;

  return transferred > 0 ? BATCH_CONCLUSION.PARTIAL : BATCH_CONCLUSION.REFUSED;
}

// Recusas que mostram que o colaborador não está mais como a lista mostrou.
const STALE_LINK_REASONS = Object.freeze([
  TRANSFER_REASON.NOT_AVAILABLE,
  TRANSFER_REASON.LINK_CHANGED,
  TRANSFER_REASON.ALREADY_THERE,
]);

/** Se algum recusado pode não estar mais na propriedade de origem. */
export function hasStaleRefusal(results) {
  return results.some(({ reason }) => STALE_LINK_REASONS.includes(reason));
}

/**
 * A seleção ao voltar do resultado para a lista recarregada: sem os
 * transferidos. Também sai quem pode não estar mais na propriedade, ou estar com
 * outro vínculo: marcado sem aparecer na lista, não haveria como desmarcar.
 */
export function selectionAfterBatch(items, results) {
  const keptIds = new Set(
    results
      .filter(
        (result) =>
          result.status !== TRANSFER_STATUS.TRANSFERRED &&
          !result.unanswered &&
          !STALE_LINK_REASONS.includes(result.reason),
      )
      .map((result) => result.id),
  );

  return items.filter((item) => keptIds.has(item.id));
}
