// Vocabulario de papeis que o backend envia em `User.Roles`.
//
// Modulo folha, sem imports: e consumido tanto pela fachada de permissoes quanto
// pelas fixtures de autenticacao, e um import de volta fecharia um ciclo.

export const ROLES = Object.freeze({
  ADMIN: "admin",
  HR: "hr",
  MANAGER: "manager",
  EMPLOYEE: "employee",
});

/**
 * Se a sessao carrega o papel informado.
 *
 * Qualquer coisa que nao seja uma lista conta como nenhum papel: sessao antiga,
 * campo ausente ou payload malformado nunca liberam nada.
 */
export function hasRole(roles, role) {
  return Array.isArray(roles) && roles.includes(role);
}

/** Atalho para o papel que libera as operacoes restritas. */
export function isAdmin(roles) {
  return hasRole(roles, ROLES.ADMIN);
}
