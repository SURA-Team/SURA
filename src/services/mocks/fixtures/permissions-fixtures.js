import { MOCK_ROLES } from "./auth-fixtures";

// Permissoes concedidas a cada papel. No backend real essa tabela vive no
// servidor e o app so recebe a lista ja resolvida; aqui ela e explicita para que
// dê para exercitar os dois lados da regra trocando de conta no login.
//
// Cadastrar propriedade e privilegio de administrador e do RH. Gerente e
// colaborador comum enxergam a listagem, mas nao o botao "Adicionar
// Propriedade" nem a rota de cadastro.
const PERMISSIONS_BY_ROLE = Object.freeze({
  [MOCK_ROLES.ADMIN]: Object.freeze([
    "structures.properties.read",
    "structures.properties.create",
  ]),
  [MOCK_ROLES.HR]: Object.freeze([
    "structures.properties.read",
    "structures.properties.create",
  ]),
  [MOCK_ROLES.MANAGER]: Object.freeze(["structures.properties.read"]),
  [MOCK_ROLES.EMPLOYEE]: Object.freeze(["structures.properties.read"]),
});

// Usada quando a sessao nao traz papel algum — por exemplo uma sessao antiga,
// gravada antes de `User.Roles` existir no contrato.
export const MOCK_DEFAULT_PERMISSIONS = PERMISSIONS_BY_ROLE[MOCK_ROLES.EMPLOYEE];

/** Uniao das permissoes de todos os papeis informados, sem repeticao. */
export function findPermissionsByRoles(roles) {
  if (!Array.isArray(roles) || roles.length === 0) {
    return [...MOCK_DEFAULT_PERMISSIONS];
  }

  const granted = roles.flatMap((role) => PERMISSIONS_BY_ROLE[role] ?? []);

  return [...new Set(granted)];
}
