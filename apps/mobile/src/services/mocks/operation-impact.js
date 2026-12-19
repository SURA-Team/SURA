import { ApiRequestError } from "../http/errors";

// Avaliação de uma inativação ou retirada no mock de cliente (ADR-021), no
// formato `OperationImpact` do contrato de Estrutura Organizacional. Cada
// operação tem uma função só de avaliação, usada pela recusa e pela consulta
// prévia (SPEC-010, D6).

/** `{ blocked, code, details }`; sem bloqueio, `code` é nulo. */
export function operationImpact({ blocked, code, details }) {
  return { blocked, code: blocked ? code : null, details };
}

/** Recusa a operação bloqueada com o 409 do `code` e o mesmo `details`. */
export function assertNotBlocked({ blocked, code, details }, message) {
  if (!blocked) return;

  throw new ApiRequestError(message, { status: 409, code, details });
}

/** `effects` da operação concluída (`CompletedOperationEffects`, D19). */
export function completedEffects(cancelledInvitationsCount) {
  return { cancelledInvitationsCount };
}
