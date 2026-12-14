// Regras da transferência de colaboradores em lote (SPEC-018, data-model.md), sem
// tela nem texto. O lote existe só no aplicativo: cada colaborador é uma chamada
// de `transferUser`.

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

/** Recusa decidida aqui, sem chamada: sem cargo não há corpo válido (D4). */
export const JOB_TITLE_MISSING = "jobTitleMissing";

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
const STALE_LINK_CODES = Object.freeze([
  "USER_NOT_FOUND",
  "USER_ALREADY_INACTIVE",
  "USER_INVALID_STATE",
  "USER_LINK_CHANGED",
  "TRANSFER_SAME_DESTINATION",
]);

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
          !STALE_LINK_CODES.includes(result.error?.code),
      )
      .map((result) => result.id),
  );

  return items.filter((item) => keptIds.has(item.id));
}
