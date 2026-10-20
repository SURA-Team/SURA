// Fachada do Serviço de Usuários. O backend ainda não expõe as operações
// (TASK-USER-005, TASK-USER-006 e TASK-USER-007), então os dois modos usam o
// mock; quando existirem, criar `users-service.api.js` e trocar este re-export
// por `selectServiceImplementation`, como em `auth-service.js`.
//
// O segundo argumento das operações é o contexto de quem pergunta
// (`{ roles, userId }`). No backend real ele sai do token; o mock o recebe por
// parâmetro porque não tem sessão para consultar.
export {
  cancelInvitation,
  getInvitationOptions,
  getUser,
  getUserFilterOptions,
  inactivateUser,
  inviteUser,
  listInvitations,
  listUsers,
  resendInvitation,
} from "./users-service.mock";
export {
  PENDING_INVITATION_STATUSES,
  USER_STATUS,
  USER_STATUS_LABELS,
  isPendingInvitation,
} from "./user-status";
export {
  INVITATIONS_PAGE_SIZE,
  USERS_PAGE_SIZE,
} from "../mocks/fixtures/users-fixtures";
