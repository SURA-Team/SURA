// Perfis (`Role`) do contrato de Usuários, só no mock (ADR-007 e ADR-030). Não
// existem perfis padrão além do `admin`, que é protegido e não pode ser
// vinculado a cargo; os demais são exemplos para exercitar o cadastro de cargo e
// o menu Vínculos (TASK-ORG-018).

export const ROLES_MAX_PAGE_SIZE = 100;

// Permissões iniciais de cada perfil (`Permission`: código e escopo opcional).
// O `admin` vem sem permissões listadas: tem todas, sem escopo (ADR-030).
const ROLE_PERMISSION_SEEDS = Object.freeze({
  admin: [],
  colaborador: [["structures.properties.read"], ["structures.sectors.read"]],
  "gerente-de-hotel": [
    ["structures.properties.read", "property"],
    ["structures.sectors.read"],
    ["users.users.read", "property"],
    ["users.invitations.create", "property"],
  ],
  governanca: [["structures.sectors.read"], ["users.users.read", "sector"]],
  recepcao: [["structures.properties.read"], ["files.files.read"]],
  "recursos-humanos": [
    ["structures.jobTitles.read"],
    ["users.users.read"],
    ["users.users.inactivate"],
    ["users.invitations.create"],
    ["users.roles.read"],
  ],
});

export function seedPermissionsOf(code) {
  return (ROLE_PERMISSION_SEEDS[code] ?? []).map(([permissionCode, scope]) =>
    scope ? { code: permissionCode, scope } : { code: permissionCode },
  );
}

export const MOCK_ROLES = Object.freeze(
  [
    ["admin", "Administrador", "Acesso total ao SURA.", true],
    ["colaborador", "Colaborador", "Acesso básico do funcionário.", false],
    ["gerente-de-hotel", "Gerente de hotel", "Gestão de uma propriedade.", false],
    ["governanca", "Governança", "Rotina da governança dos hotéis.", false],
    ["recepcao", "Recepção", "Rotina da recepção dos hotéis.", false],
    ["recursos-humanos", "Recursos Humanos", "Admissões, transferências e inativações.", false],
  ].map(([code, name, description, isProtected]) =>
    Object.freeze({ code, name, description, protected: isProtected, permissions: [] }),
  ),
);

// Cadastrar o cargo com este nome faz a segunda etapa, `replaceJobTitleRoles`,
// falhar com HTTP 503: o cargo fica criado e sem perfil (ADR-030).
export const MOCK_JOB_TITLE_ROLES_FAILURE_NAME = "falha nos perfis";

// Perfis iniciais dos cargos das fixtures (ADR-030), um por cargo, como em
// Vínculos → Cargos. O "Agente de Reservas" fica sem perfil, como um cargo cuja
// segunda etapa do cadastro falhou.
// Cargos ativos fora desta lista ficam sem perfil, como o "Agente de Reservas"
// (`job-title-reservations-agent`): é o cargo sem perfil do detalhe (SPEC-007, D15).
export const MOCK_JOB_TITLE_ROLE_SEEDS = Object.freeze({
  "job-title-hotel-manager": ["gerente-de-hotel"],
  "job-title-reception-manager": ["gerente-de-hotel"],
  "job-title-receptionist": ["recepcao"],
  "job-title-concierge": ["recepcao"],
  "job-title-housekeeping-supervisor": ["governanca"],
  "job-title-room-attendant": ["governanca"],
  "job-title-kitchen-assistant": ["colaborador"],
  "job-title-maintenance-technician": ["colaborador"],
  "job-title-financial-analyst": ["colaborador"],
  "job-title-hr-analyst": ["recursos-humanos"],
  "job-title-it-support": ["colaborador"],
  // A estrutura do mock de Usuários (`users-fixtures.js`) dá aos cargos ids
  // tirados do nome em português; sem estas entradas, a transferência no mock
  // nunca teria perfis sugeridos (TASK-USER-018).
  "job-title-recepcionista": ["recepcao"],
  "job-title-supervisor-de-recepcao": ["recepcao"],
  "job-title-camareira": ["governanca"],
  "job-title-governanta": ["governanca"],
  "job-title-auxiliar-de-governanca": ["governanca"],
  "job-title-analista-financeiro": ["colaborador"],
  "job-title-assistente-financeiro": ["colaborador"],
  "job-title-analista-de-rh": ["recursos-humanos"],
  "job-title-atendente": ["recepcao"],
});

// Salvar as permissões deste perfil simula a Auth API indisponível na
// invalidação do cache: 503 e nada muda (ADR-030).
export const MOCK_ROLE_PERMISSIONS_FAILURE_CODE = "governanca";

// Catálogo de permissões registradas pelos serviços (`CatalogPermission`):
// [código, descrição, escopos aceitos]. `users.adminRole.assign` é reservada ao
// `admin` e não entra em perfil nenhum (contrato de Usuários).
const PERMISSION_CATALOG_SEEDS = [
  ["auth.audit.read", "Consultar e exportar a auditoria.", []],
  ["files.files.create", "Enviar arquivos.", []],
  ["files.files.read", "Consultar arquivos.", ["property", "sector"]],
  ["structures.jobTitles.create", "Cadastrar cargos.", []],
  ["structures.jobTitles.read", "Consultar o catálogo de cargos.", []],
  ["structures.jobTitles.update", "Editar cargos e definir o cargo superior.", []],
  ["structures.properties.create", "Cadastrar propriedades.", []],
  ["structures.properties.read", "Consultar propriedades.", ["property"]],
  ["structures.properties.update", "Editar e inativar propriedades.", ["property"]],
  ["structures.propertyTypeSectors.update", "Alterar os setores de cada tipo de propriedade.", []],
  ["structures.sectorJobTitles.update", "Alterar os cargos de cada setor.", []],
  ["structures.sectors.create", "Cadastrar setores.", []],
  ["structures.sectors.read", "Consultar setores.", []],
  ["structures.sectors.update", "Editar e inativar setores.", []],
  ["users.invitations.create", "Convidar funcionários.", ["property", "sector", "team"]],
  ["users.jobTitleRoles.update", "Alterar os perfis de cada cargo.", []],
  ["users.personalData.read", "Ver CPF, e-mail, telefone, endereço e documentos de outros usuários, e buscar usuários pelo e-mail.", []],
  ["users.roles.create", "Cadastrar perfis.", []],
  ["users.roles.read", "Consultar perfis e permissões.", []],
  ["users.roles.update", "Alterar as permissões dos perfis.", []],
  ["users.users.inactivate", "Inativar usuários.", ["property", "sector", "managementChain"]],
  ["users.users.read", "Consultar usuários.", ["self", "team", "sector", "property", "managementChain"]],
];

export const MOCK_PERMISSION_CATALOG = Object.freeze(
  PERMISSION_CATALOG_SEEDS.map(([code, description, allowedScopes]) =>
    Object.freeze({
      code,
      service: code.split(".")[0],
      description,
      allowedScopes: Object.freeze([...allowedScopes]),
      status: "active",
    }),
  ),
);
