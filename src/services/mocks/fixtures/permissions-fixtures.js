import { ROLES } from "../../permissions/roles";

// Permissoes concedidas a cada papel. No backend real essa tabela vive no
// servidor e o app so recebe a lista ja resolvida; aqui ela e explicita para que
// dê para exercitar os dois lados da regra trocando de conta no login.
//
// Cadastrar e editar propriedade sao privilegios de administrador e do RH.
// Gerente e colaborador comum enxergam a listagem e os detalhes, mas nao o botao
// "Adicionar Propriedade", nem o lapis de edicao, nem as rotas de cadastro e
// edicao.
//
// CPF e e-mail dos colaboradores tambem ficam so com administrador e RH.
//
// Setores seguem a mesma divisao: todos enxergam a listagem, e so administrador
// e RH veem "Adicionar setor" e a rota de cadastro.
const PERMISSIONS_BY_ROLE = Object.freeze({
  [ROLES.ADMIN]: Object.freeze([
    "structures.properties.read",
    "structures.properties.create",
    "structures.properties.update",
    "structures.sectors.read",
    "structures.sectors.create",
    "people.collaborators.personal-data.read",
  ]),
  [ROLES.HR]: Object.freeze([
    "structures.properties.read",
    "structures.properties.create",
    "structures.properties.update",
    "structures.sectors.read",
    "structures.sectors.create",
    "people.collaborators.personal-data.read",
  ]),
  [ROLES.MANAGER]: Object.freeze([
    "structures.properties.read",
    "structures.sectors.read",
  ]),
  [ROLES.EMPLOYEE]: Object.freeze([
    "structures.properties.read",
    "structures.sectors.read",
  ]),
});

// Usada quando a sessao nao traz papel algum — por exemplo uma sessao antiga,
// gravada antes de `User.Roles` existir no contrato.
export const MOCK_DEFAULT_PERMISSIONS = PERMISSIONS_BY_ROLE[ROLES.EMPLOYEE];

/** Uniao das permissoes de todos os papeis informados, sem repeticao. */
export function findPermissionsByRoles(roles) {
  if (!Array.isArray(roles) || roles.length === 0) {
    return [...MOCK_DEFAULT_PERMISSIONS];
  }

  const granted = roles.flatMap((role) => PERMISSIONS_BY_ROLE[role] ?? []);

  return [...new Set(granted)];
}
