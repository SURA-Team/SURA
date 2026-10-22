// Fachada do Serviço de Usuários. O backend ainda não expõe as operações
// (TASK-USER-005, TASK-USER-006 e TASK-USER-007), então os dois modos usam o
// mock; quando existirem, criar `users-service.api.js` e trocar este re-export
// por `selectServiceImplementation`, como em `auth-service.js`.
//
// O segundo argumento das operações é o contexto de quem pergunta
// (`{ roles, userId }`). No backend real ele sai do token; o mock o recebe por
// parâmetro porque não tem sessão para consultar.
//
// Perfil próprio e autocadastro (`getMyProfile`, `lookupAddressByPostalCode` e
// `completeMyRegistration`) recebem `{ userId, email }` da sessão.
// `uploadProfilePhoto` faz as vezes do Serviço de Arquivos (ADR-015), que o
// app ainda não consome.
export {
  cancelInvitation,
  completeMyRegistration,
  getInvitationOptions,
  getMyProfile,
  getUser,
  getUserFilterOptions,
  inactivateUser,
  inviteUser,
  listInvitations,
  listUsers,
  lookupAddressByPostalCode,
  resendInvitation,
  uploadProfilePhoto,
} from "./users-service.mock";
export { USER_STATUS, USER_STATUS_LABELS } from "./user-status";
