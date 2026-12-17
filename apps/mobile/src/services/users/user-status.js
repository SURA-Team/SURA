// Situações do usuário, no vocabulário do contrato de Usuários (`UserStatus`).
//
// Módulo folha, sem imports: é consumido pela fachada, pelo mock e pelas
// fixtures, e um import de volta fecharia um ciclo.

export const USER_STATUS = Object.freeze({
  INVITED: "invited",
  REGISTRATION_PENDING: "registration_pending",
  ACTIVE: "active",
  INVITATION_EXPIRED: "invitation_expired",
  INVITATION_CANCELLED: "invitation_cancelled",
  INACTIVE: "inactive",
  BLOCKED: "blocked",
});

// Rótulos dos frames de Usuários (USR 01 e USR 08). A situação sempre aparece
// como texto, e não só como cor (Especificação de UX/UI — Usuários, seção 3).
export const USER_STATUS_LABELS = Object.freeze({
  [USER_STATUS.INVITED]: "Convite pendente",
  [USER_STATUS.REGISTRATION_PENDING]: "Cadastro pendente",
  [USER_STATUS.ACTIVE]: "Ativo",
  [USER_STATUS.INVITATION_EXPIRED]: "Convite expirado",
  [USER_STATUS.INVITATION_CANCELLED]: "Convite cancelado",
  [USER_STATUS.INACTIVE]: "Inativo",
  [USER_STATUS.BLOCKED]: "Bloqueado",
});

// Situações em que o convite ainda pode ser reenviado ou cancelado (ADR-026).
export const PENDING_INVITATION_STATUSES = Object.freeze([
  USER_STATUS.INVITED,
  USER_STATUS.INVITATION_EXPIRED,
]);

// Valor do filtro `status` de `listUsers` que reúne as situações de
// `PENDING_INVITATION_STATUSES` numa só consulta (DEC-012). Não é situação de
// usuário.
export const PENDING_INVITATION_FILTER = "pendingInvitation";

// Situações que `transferUser` aceita; o convite pendente é recusado com
// `USER_INVALID_STATE` (contrato de Usuários).
export const TRANSFERABLE_USER_STATUSES = Object.freeze([
  USER_STATUS.ACTIVE,
  USER_STATUS.REGISTRATION_PENDING,
  USER_STATUS.BLOCKED,
]);

export function isPendingInvitation(status) {
  return PENDING_INVITATION_STATUSES.includes(status);
}
