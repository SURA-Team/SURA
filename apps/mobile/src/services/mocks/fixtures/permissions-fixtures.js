import { ROLES } from "../../permissions/roles";

// Permissoes concedidas a cada papel. No backend real essa tabela vive no
// servidor e o app so recebe a lista ja resolvida; aqui ela e explicita para que
// dê para exercitar os dois lados da regra trocando de conta no login.
//
// Cadastrar, editar e inativar propriedade (`structures.properties.update`) sao
// privilegios de administrador e do RH, conforme a secao 8 da especificacao de
// UX/UI de Estrutura Organizacional. Gerente e colaborador comum enxergam a
// listagem e os detalhes, mas nao o botao "Adicionar propriedade", nem o lapis
// de edicao, nem as rotas de cadastro e edicao.
//
// A alteração dos setores do tipo e o catálogo de cargos ficam com quem já
// cadastra e edita setores (ADR-017 e ADR-020), como na seção 8 da
// especificação de UX/UI. Quem cadastra cargo também lista os perfis e grava
// os perfis do cargo (ADR-030). Os perfis reais são definidos na homologação;
// a escolha aqui é só do mock.
//
// Os responsáveis do setor na propriedade (`structures.propertySectorManagers.update`,
// ADR-036) ficam com quem altera os setores do tipo.
//
// O histórico da estrutura (`structures.history.read`) é só do administrador
// (ADR-035; SPEC-012).
//
// Em Vínculos (TASK-ORG-018), só o administrador altera as permissões dos
// perfis; o RH as consulta. O gerente e o colaborador veem Propriedades e
// Setores só para consulta, porque têm `structures.sectors.read`.
//
// Em Usuarios, o gerente consulta a lista e convida dentro do proprio escopo
// (`getInvitationScope`), mas nao inativa nem ve CPF e endereco de outro
// usuario. O colaborador comum nao tem acesso a Usuarios.
//
// Arquivos ainda nao tem matriz de permissoes (contrato de Arquivos). No mock,
// administrador e RH consultam e enviam, o gerente so consulta (e ve a recusa
// do envio) e o colaborador comum nao acessa Arquivos.
//
// No Chat (SPEC-022), a escolha tambem e so do mock: o administrador publica no
// canal geral, cria e gerencia canais; o RH publica no canal geral e cria
// canais; o gerente cria canais; o colaborador comum so usa o Chat comum, que
// exige apenas autenticacao.
//
// Os colaboradores vinculados a propriedade (`users.links.read`, SPEC-018) ficam
// so com o administrador, o unico perfil da Matriz de permissoes.
//
// Em Tarefas (SPEC-035 e SPEC-036), todos os papeis criam lembrete e tarefa e
// consultam e alteram as proprias tarefas, como no backend (DEC-023 q1, ADR-047).
//
// `reativador`, `reativador-completo` e `leitor` são as pessoas da tabela de
// casos da SPEC-016: não são papéis do sistema, e nenhuma conta de teste os tem.
const TASKS_PERMISSIONS = Object.freeze([
  "tasks.tasks.create",
  "tasks.tasks.read",
  "tasks.tasks.update",
]);

const PERMISSIONS_BY_ROLE = Object.freeze({
  [ROLES.ADMIN]: Object.freeze([
    "structures.properties.read",
    "structures.properties.create",
    "structures.properties.update",
    "structures.sectors.read",
    "structures.sectors.create",
    "structures.sectors.update",
    "structures.sectorJobTitles.update",
    "structures.propertyTypeSectors.update",
    "structures.propertySectorManagers.update",
    "structures.jobTitles.read",
    "structures.jobTitles.create",
    "structures.jobTitles.update",
    "structures.history.read",
    "users.roles.read",
    "users.roles.update",
    "users.jobTitleRoles.update",
    "users.users.read",
    "users.users.inactivate",
    "users.users.transfer",
    "users.links.read",
    "users.users.reactivate",
    "users.invitations.create",
    "users.personalData.read",
    "files.files.read",
    "files.files.create",
    // SPEC-029: só o administrador a recebe sem inclusão no perfil (ADR-054, item 4).
    "files.chatAttachments.create",
    "chat.generalChannel.publish",
    "chat.channels.create",
    "chat.channels.manage",
    // O `admin` recebe todas as permissões registradas e, por isso, tem perfil
    // restrito (ADR-045, decisão 1).
    "chat.restrictedProfile.apply",
    "chat.restrictedProfiles.contact",
    "chat.messages.moderate",
    ...TASKS_PERMISSIONS,
  ]),
  [ROLES.HR]: Object.freeze([
    "structures.properties.read",
    "structures.properties.create",
    "structures.properties.update",
    "structures.sectors.read",
    "structures.sectors.create",
    "structures.sectors.update",
    "structures.sectorJobTitles.update",
    "structures.propertyTypeSectors.update",
    "structures.propertySectorManagers.update",
    "structures.jobTitles.read",
    "structures.jobTitles.create",
    "structures.jobTitles.update",
    "users.roles.read",
    "users.jobTitleRoles.update",
    "users.users.read",
    "users.users.inactivate",
    "users.users.transfer",
    "users.invitations.create",
    "users.personalData.read",
    "files.files.read",
    "files.files.create",
    "chat.generalChannel.publish",
    "chat.channels.create",
    // O RH tem perfil restrito no Chat (DEC-015 q1).
    "chat.restrictedProfile.apply",
    ...TASKS_PERMISSIONS,
  ]),
  [ROLES.MANAGER]: Object.freeze([
    "structures.properties.read",
    "structures.sectors.read",
    "users.users.read",
    "users.invitations.create",
    "files.files.read",
    "chat.channels.create",
    ...TASKS_PERMISSIONS,
  ]),
  [ROLES.EMPLOYEE]: Object.freeze([
    "structures.properties.read",
    "structures.sectors.read",
    ...TASKS_PERMISSIONS,
  ]),
  reativador: Object.freeze(["users.users.read", "users.users.reactivate"]),
  "reativador-completo": Object.freeze([
    "users.users.read",
    "users.users.reactivate",
    "users.personalData.read",
  ]),
  leitor: Object.freeze(["users.users.read"]),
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

/**
 * Concessões do mock: as mesmas permissões, sem escopo. O mock não tem tabela
 * de escopos por papel; os testes da SPEC-020 exercitam o escopo trocando o
 * serviço.
 */
export function findGrantsByRoles(roles) {
  return findPermissionsByRoles(roles).map((code) => ({ code }));
}
