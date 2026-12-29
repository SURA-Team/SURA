import { MOCK_ACCOUNTS } from "./auth-fixtures";
import { MOCK_PROPERTIES, primaryManagerOf } from "./properties-fixtures";
import { MOCK_SECTORS, SECTOR_STATUS } from "./sectors-fixtures";
import { USER_STATUS } from "../../users/user-status";
import { AREA_CODES } from "../../validation/brazilian-formats";

const DDD_CODES = [...AREA_CODES];

// Dados do Serviço de Usuários no modo mock, no formato do schema `User` do
// contrato de Usuários. Os vínculos usam as propriedades e os setores das
// fixtures de Estrutura Organizacional, para que os nomes batam com as outras
// telas; os cargos só existem aqui, porque o app ainda não tem tela de cargos.

export const USERS_PAGE_SIZE = 6;
export const INVITATIONS_PAGE_SIZE = 20;

// Os convites são datados a partir do início da execução: um convite
// "pendente" das fixtures continua dentro do prazo de 24 horas, e um
// "expirado" já passou dele, qualquer que seja o dia em que o app rode.
const FIXTURE_NOW = Date.now();
const HOUR = 60 * 60 * 1000;
export const INVITATION_VALIDITY_MS = 24 * HOUR;

/** Cargos de cada setor. Setor sem cargo não aparece no convite. */
const JOB_TITLES_BY_SECTOR = Object.freeze({
  "Recepção": ["Recepcionista", "Supervisor de Recepção", "Mensageiro"],
  "Governança": ["Camareira", "Governanta", "Auxiliar de Governança", "Sem perfil"],
  Copa: ["Garçom", "Copeiro", "Cozinheiro"],
  "Manutenção": ["Técnico de Manutenção", "Eletricista"],
  Lavanderia: ["Auxiliar de Lavanderia"],
  Tecnologia: ["Analista de Sistemas", "Técnico de Suporte"],
  Atendimento: ["Atendente", "Supervisor de Atendimento"],
  Financeiro: ["Gerente Financeiro", "Analista Financeiro", "Assistente Financeiro"],
  "Grupos e Eventos": ["Executivo de Grupos", "Assistente de Eventos"],
  Reservas: ["Agente de Reservas", "Supervisor de Reservas"],
  "Recursos Humanos": ["Analista de RH", "Assistente de RH"],
  "Tarifário": ["Analista de Tarifas"],
  "Consistência": ["Analista de Consistência"],
  Compras: ["Comprador", "Assistente de Compras"],
  Eventos: ["Coordenador de Eventos"],
  Contabilidade: ["Contador", "Assistente Contábil"],
  "Operações": ["Coordenador de Operações"],
  Controladoria: ["Controller"],
  "Jurídico": ["Advogado", "Assistente Jurídico"],
});

function slugOf(name) {
  return String(name)
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/(^-|-$)/g, "");
}

function jobTitleRef(name) {
  return Object.freeze({ id: `job-title-${slugOf(name)}`, name });
}

const SECTOR_BY_NAME = new Map(MOCK_SECTORS.map((sector) => [sector.name, sector]));

function activeSectorsOf(property) {
  return property.sectors
    .map(({ name }) => SECTOR_BY_NAME.get(name))
    .filter((sector) => sector && sector.status === SECTOR_STATUS.ACTIVE);
}

/**
 * Propriedades ativas, com os setores ativos de cada uma e os cargos de cada
 * setor. É o que o convite oferece: inativos não aparecem para seleção.
 */
export const MOCK_STRUCTURE = Object.freeze(
  MOCK_PROPERTIES.filter((property) => property.status === "active").map(
    (property) =>
      Object.freeze({
        id: property.id,
        name: property.name,
        sectors: Object.freeze(
          activeSectorsOf(property)
            .map((sector) =>
              Object.freeze({
                id: sector.id,
                name: sector.name,
                jobTitles: Object.freeze(
                  (JOB_TITLES_BY_SECTOR[sector.name] ?? []).map(jobTitleRef),
                ),
              }),
            )
            .filter((sector) => sector.jobTitles.length > 0),
        ),
      }),
  ),
);

/**
 * Cargo superior de cada cargo (ADR-030), pelo nome; quem não está aqui fica
 * abaixo do "Gerente Geral", que fica no topo e não pertence a nenhum setor.
 * Usado pelo corte dos cargos inferiores no convite e na transferência (SPEC-019).
 */
const JOB_TITLE_PARENTS = Object.freeze({
  Recepcionista: "Supervisor de Recepção",
  Mensageiro: "Supervisor de Recepção",
  Camareira: "Governanta",
  "Auxiliar de Governança": "Governanta",
  "Analista Financeiro": "Gerente Financeiro",
  "Assistente Financeiro": "Gerente Financeiro",
  Atendente: "Supervisor de Atendimento",
  "Agente de Reservas": "Supervisor de Reservas",
});
const TOP_JOB_TITLE = "Gerente Geral";

/** Superior de cada cargo, por id; o "Gerente Geral" não tem superior. */
export const MOCK_JOB_TITLE_PARENT_IDS = Object.freeze(
  Object.fromEntries(
    [...new Set(Object.values(JOB_TITLES_BY_SECTOR).flat())].map((name) => [
      jobTitleRef(name).id,
      jobTitleRef(JOB_TITLE_PARENTS[name] ?? TOP_JOB_TITLE).id,
    ]),
  ),
);

function accountIdOf(email) {
  return MOCK_ACCOUNTS.find((account) => account.email === email)?.id;
}

/**
 * Escopo da permissão de convite de cada conta de teste (ADR-007). O que o
 * escopo fixa aparece travado no formulário; sem entrada, a permissão não tem
 * escopo e todos os campos ficam livres.
 */
export const MOCK_INVITATION_SCOPES = Object.freeze({
  // Gerente de hotel: propriedade travada, escolhe setor e cargo.
  [accountIdOf("gestor@sura.test")]: Object.freeze({ propertyId: "property-4" }),
  // Gerente de um setor da sede: propriedade e setor travados.
  [accountIdOf("gestor-setor@sura.test")]: Object.freeze({
    propertyId: "property-1",
    sectorId: "sector-financeiro",
  }),
});

/**
 * Cargo do vínculo de cada conta com escopo, para o corte dos cargos inferiores
 * (ADR-030, SPEC-019). Conta com escopo e sem entrada aqui não vê cargo nenhum.
 */
export const MOCK_SCOPE_JOB_TITLE_IDS = Object.freeze({
  [accountIdOf("gestor@sura.test")]: jobTitleRef(TOP_JOB_TITLE).id,
  [accountIdOf("gestor-setor@sura.test")]: jobTitleRef("Gerente Financeiro").id,
});

// Quem convidou, nas fixtures. O nome é o que o contrato devolve em
// `invitation.invitedBy`.
const INVITERS = Object.freeze({
  admin: Object.freeze({ id: accountIdOf("admin@sura.test"), name: "Administrador SURA" }),
  manager: Object.freeze({ id: accountIdOf("gestor@sura.test"), name: "Gestor Manaus" }),
  hr: Object.freeze({ id: accountIdOf("rh@sura.test"), name: "Recursos Humanos" }),
});

/**
 * Nome da conta de teste que não está na lista de usuários, para o perfil próprio
 * (`getMyProfile`). Sem nome aqui, o perfil dela vem sem `name`.
 */
export function mockAccountNameOf(id) {
  return Object.values(INVITERS).find((account) => account.id === id)?.name;
}

/** CPF fictício, mas com dígitos verificadores válidos. */
function buildCpf(seed) {
  const base = String(100000000 + seed * 7919).slice(-9).split("").map(Number);
  const digit = (numbers) => {
    const factor = numbers.length + 1;
    const sum = numbers.reduce((total, value, index) => total + value * (factor - index), 0);
    const rest = (sum * 10) % 11;

    return rest === 10 ? 0 : rest;
  };
  const first = digit(base);
  const second = digit([...base, first]);

  return [...base, first, second].join("");
}

// [nome, sobrenome, propriedade, setor, cargo, situação, cadastro, dados fixos]
//
// `dados fixos` é opcional e troca os campos gerados, como o CPF e o telefone.
//
// A propriedade é o índice em `MOCK_PROPERTIES`. A ordem é a de cadastro; a
// lista ordena por nome.
const USER_SEEDS = [
  ["Marina", "Souza", 0, "Financeiro", "Gerente Financeiro", USER_STATUS.ACTIVE, "2024-03-18"],
  ["Carlos", "Menezes", 3, "Recepção", "Recepcionista", USER_STATUS.ACTIVE, "2024-04-02"],
  ["Fernanda", "Lima", 3, "Governança", "Governanta", USER_STATUS.ACTIVE, "2024-05-11"],
  ["João", "Pereira", 0, "Financeiro", "Analista Financeiro", USER_STATUS.INACTIVE, "2024-05-20"],
  ["Patrícia", "Alves", 1, "Atendimento", "Supervisor de Atendimento", USER_STATUS.ACTIVE, "2024-06-07"],
  ["Rafael", "Costa", 3, "Copa", "Cozinheiro", USER_STATUS.ACTIVE, "2024-06-30"],
  ["Beatriz", "Rocha", 7, "Recepção", "Supervisor de Recepção", USER_STATUS.ACTIVE, "2024-07-15"],
  ["Gustavo", "Martins", 7, "Copa", "Garçom", USER_STATUS.ACTIVE, "2024-08-01"],
  ["Larissa", "Gomes", 8, "Governança", "Camareira", USER_STATUS.ACTIVE, "2024-08-19"],
  ["Eduardo", "Ribeiro", 1, "Tecnologia", "Analista de Sistemas", USER_STATUS.ACTIVE, "2024-09-03"],
  ["Camila", "Barbosa", 0, "Recursos Humanos", "Analista de RH", USER_STATUS.ACTIVE, "2024-09-25"],
  ["Thiago", "Cardoso", 9, "Recepção", "Mensageiro", USER_STATUS.INACTIVE, "2024-10-12"],
  ["Juliana", "Teixeira", 10, "Copa", "Copeiro", USER_STATUS.ACTIVE, "2024-11-04"],
  ["Lucas", "Moreira", 13, "Manutenção", "Técnico de Manutenção", USER_STATUS.ACTIVE, "2024-11-28"],
  ["Aline", "Correia", 14, "Governança", "Auxiliar de Governança", USER_STATUS.ACTIVE, "2025-01-09"],
  ["Rodrigo", "Nunes", 17, "Recepção", "Recepcionista", USER_STATUS.ACTIVE, "2025-02-14"],
  ["Vanessa", "Araújo", 1, "Reservas", "Agente de Reservas", USER_STATUS.ACTIVE, "2025-03-03"],
  ["Felipe", "Azevedo", 17, "Copa", "Garçom", USER_STATUS.ACTIVE, "2025-03-27"],
  ["Renata", "Pinto", 20, "Governança", "Governanta", USER_STATUS.ACTIVE, "2025-04-16"],
  ["Bruno", "Mendes", 21, "Recepção", "Supervisor de Recepção", USER_STATUS.INACTIVE, "2025-05-05"],
  ["Tatiane", "Freitas", 20, "Lavanderia", "Auxiliar de Lavanderia", USER_STATUS.ACTIVE, "2025-06-10"],
  ["Diego", "Castro", 0, "Contabilidade", "Contador", USER_STATUS.ACTIVE, "2025-07-01"],
  ["Mariana", "Dias", 21, "Recepção", "Recepcionista", USER_STATUS.ACTIVE, "2025-07-22"],
  ["André", "Ramos", 23, "Copa", "Cozinheiro", USER_STATUS.ACTIVE, "2025-08-13"],
  ["Letícia", "Monteiro", 1, "Compras", "Comprador", USER_STATUS.ACTIVE, "2025-09-02"],
  ["Vinícius", "Cavalcanti", 25, "Governança", "Camareira", USER_STATUS.ACTIVE, "2025-10-20"],
  ["Gabriela", "Farias", 26, "Recepção", "Recepcionista", USER_STATUS.ACTIVE, "2025-12-01"],
  ["Ricardo", "Lopes", 26, "Manutenção", "Eletricista", USER_STATUS.ACTIVE, "2026-02-09"],
  ["Sabrina", "Vieira", 0, "Jurídico", "Advogado", USER_STATUS.ACTIVE, "2026-04-14"],
  ["Otávio", "Prates", 3, "Recepção", "Mensageiro", USER_STATUS.ACTIVE, "2026-06-23"],
  // Única responsável pela Sede Curitiba (P1 da SPEC-013): a inativação e a
  // transferência para outra propriedade são bloqueadas
  // (`USER_IS_LAST_PROPERTY_MANAGER`). O mock de Usuários acha as
  // responsabilidades pelo nome, nas propriedades.
  ["Ana", "Prado", 0, "Financeiro", "Gerente Financeiro", USER_STATUS.ACTIVE, "2024-03-01"],
  // A Auth API não confirma a revogação: a inativação falha com
  // `SERVICE_UNAVAILABLE`, sempre.
  ["Paulo", "Indisponível", 1, "Tecnologia", "Técnico de Suporte", USER_STATUS.ACTIVE, "2025-05-30"],
  // Responsáveis da Rede Andrade Belém (P2 da SPEC-013): a principal não sai sem
  // o novo principal (`USER_IS_PRIMARY_PROPERTY_MANAGER`); a adicional sai, e a
  // transferência dela para a Rede Andrade Belo Horizonte, com 5 responsáveis,
  // avisa `PROPERTY_MANAGERS_LIMIT_REACHED`.
  ["Carla", "Meneses", 4, "Governança", "Governanta", USER_STATUS.ACTIVE, "2025-02-03"],
  ["Eduarda", "Nogueira", 4, "Recepção", "Supervisor de Recepção", USER_STATUS.ACTIVE, "2025-04-07"],
  // R da SPEC-013: vínculo oficial na Sede Curitiba e responsável adicional em
  // dois hotéis; a transferência não mexe neles (FR-014).
  ["Gabriel", "Assunção", 0, "Operações", "Coordenador de Operações", USER_STATUS.ACTIVE, "2025-03-10"],
  // Massa da SPEC-015 que os demais não cobrem: CPF e celular conhecidos, para
  // conferir as máscaras do ADR-055, telefone fixo e acesso bloqueado. O CPF não
  // é o 52998224725 da tabela de casos, porque ele precisa ficar livre para o
  // autocadastro.
  ["Adriana", "Almeida", 0, "Recursos Humanos", "Assistente de RH", USER_STATUS.ACTIVE, "2025-08-25", { cpf: "11144477735", phone: "41999998888" }],
  ["Bruno", "Tavares", 3, "Manutenção", "Eletricista", USER_STATUS.ACTIVE, "2025-09-15", { phone: "4133334444" }],
  ["Elisa", "Duarte", 26, "Lavanderia", "Auxiliar de Lavanderia", USER_STATUS.BLOCKED, "2025-11-12"],
  // Massa da SPEC-016: inativos para reativar. Gil era responsável por uma
  // propriedade, e a inativação encerrou a responsabilidade. A reativação do Hugo
  // falha na primeira tentativa (`MOCK_REACTIVATION_UNAVAILABLE_EMAIL`).
  ["Fábio", "Siqueira", 0, "Recepção", "Recepcionista", USER_STATUS.INACTIVE, "2025-03-17", { inactivationReason: "Desligamento" }],
  ["Gil", "Moraes", 3, "Recepção", "Supervisor de Recepção", USER_STATUS.INACTIVE, "2025-04-22"],
  ["Hugo", "Indisponível", 1, "Tecnologia", "Técnico de Suporte", USER_STATUS.INACTIVE, "2025-06-18"],
];

// Usuários com o perfil `admin`, para o filtro `role` de `listUsers`. Há um só
// administrador ativo, o que mostra o aviso de administrador único em Vínculos
// (ADR-030). Os demais perfis não têm usuários no mock.
export const MOCK_ADMIN_USER_EMAILS = Object.freeze(["marina.souza@redeandrade.com.br"]);

/** Cenário determinístico de indisponibilidade, pelo e-mail do usuário. */
export const MOCK_INACTIVATION_UNAVAILABLE_EMAIL = "paulo.indisponivel@redeandrade.com.br";

/**
 * Cargo igual ou superior ao de quem transfere (ADR-030): o mock não tem a
 * árvore de cargos, e a transferência deste usuário é sempre recusada com
 * `FORBIDDEN` (SPEC-018). Ele fica na Sede São Paulo, com quem falha por
 * indisponibilidade e com quem pode ser transferido para outra sede; para um
 * hotel, que não tem os setores da sede, a recusa é `VALIDATION_ERROR` em
 * `sectorId`.
 */
export const MOCK_TRANSFER_OUT_OF_REACH_EMAIL = "patricia.alves@redeandrade.com.br";

/**
 * A reativação deste usuário responde `SERVICE_UNAVAILABLE` na primeira
 * tentativa de cada execução, e a repetição com a mesma chave a conclui
 * (SPEC-016, cenário 2.4).
 */
export const MOCK_REACTIVATION_UNAVAILABLE_EMAIL = "hugo.indisponivel@redeandrade.com.br";

/** Cargo sem perfil vinculado: `JOB_TITLE_WITHOUT_ROLES` (ADR-030). */
export const MOCK_JOB_TITLE_WITHOUT_ROLES_ID = "job-title-sem-perfil";

function emailOf(firstName, lastName) {
  return `${slugOf(firstName)}.${slugOf(lastName)}@redeandrade.com.br`.replace(/-/g, "");
}

function officialLinkOf(property, sectorName, jobTitleName) {
  const sector = SECTOR_BY_NAME.get(sectorName);

  return {
    property: { id: property.id, name: property.name },
    sector: { id: sector.id, name: sector.name },
    jobTitle: jobTitleRef(jobTitleName),
  };
}

function managerOf(property, user) {
  // O gestor é derivado da estrutura (`RN-ORG-113`): aqui, o responsável
  // principal da propriedade (SPEC-013, cenário 4.3). Ninguém é gestor de si
  // mesmo.
  const primary = primaryManagerOf(property);
  if (!primary?.name || primary.name === user.name) return undefined;

  return { id: primary.id, name: primary.name };
}

function buildActiveOrInactiveUser(seed, index) {
  const [
    firstName,
    lastName,
    propertyIndex,
    sectorName,
    jobTitleName,
    status,
    createdOn,
    fixedData = {},
  ] = seed;
  const property = MOCK_PROPERTIES[propertyIndex];
  const name = `${firstName} ${lastName}`;
  // DDD da lista da Anatel e a forma gravada da SPEC-021: só os dígitos, sem o +55.
  const ddd = DDD_CODES[index % DDD_CODES.length];
  const user = {
    id: `user-${index + 1}`,
    name,
    firstName,
    lastName,
    email: emailOf(firstName, lastName),
    status,
    phone: `${ddd}9${String(80000000 + index * 1373).slice(-8)}`,
    cpf: buildCpf(index + 1),
    address: {
      postalCode: `${String(80010000 + index * 1021).slice(0, 8)}`,
      street: "Rua XV de Novembro",
      number: String(100 + index * 11),
      district: "Centro",
      city: property.city,
      state: property.stateCode,
    },
    admissionDate: createdOn,
    officialLink: officialLinkOf(property, sectorName, jobTitleName),
    documentFileIds: [],
    createdAt: `${createdOn}T13:00:00Z`,
    ...fixedData,
  };

  user.manager = managerOf(property, user);

  if (status === USER_STATUS.INACTIVE) {
    // A inativação encerra o vínculo (`RN-USER-82`) e o gestor deixa de existir.
    delete user.officialLink;
    delete user.manager;
    user.inactivationReason ??= "Pedido de desligamento do colaborador.";
  }

  return user;
}

function isoHoursBefore(hours) {
  return new Date(FIXTURE_NOW - hours * HOUR).toISOString();
}

function invitationOf(invitedBy, sentHoursAgo) {
  const sentAt = isoHoursBefore(sentHoursAgo);

  return {
    invitedBy,
    sentAt,
    expiresAt: new Date(Date.parse(sentAt) + INVITATION_VALIDITY_MS).toISOString(),
  };
}

// [e-mail, propriedade, setor, cargo, situação, quem convidou, horas desde o envio]
const INVITATION_SEEDS = [
  ["joao.pereira.novo@gmail.com", 3, "Recepção", "Recepcionista", USER_STATUS.INVITED, "manager", 3],
  ["ana.lima@gmail.com", 3, "Governança", "Camareira", USER_STATUS.INVITED, "manager", 5],
  ["carlos.rocha@gmail.com", 3, "Copa", "Garçom", USER_STATUS.INVITATION_EXPIRED, "manager", 50],
  ["helena.martins@gmail.com", 0, "Financeiro", "Assistente Financeiro", USER_STATUS.INVITED, "admin", 2],
  ["igor.santos@gmail.com", 7, "Recepção", "Mensageiro", USER_STATUS.INVITATION_EXPIRED, "admin", 72],
  // Cenários determinísticos da lista de convites (documentados em
  // `docs/mocks.md`).
  ["reenvio.falha@gmail.com", 8, "Copa", "Copeiro", USER_STATUS.INVITED, "admin", 8],
  ["cancelamento.falha@gmail.com", 8, "Governança", "Camareira", USER_STATUS.INVITED, "admin", 9],
  ["ja.aceito@gmail.com", 9, "Recepção", "Recepcionista", USER_STATUS.INVITED, "admin", 10],
  ["paula.rh@gmail.com", 1, "Reservas", "Agente de Reservas", USER_STATUS.INVITED, "hr", 4],
  // Primeiro acesso: entram com a senha temporária `MOCK_TEMPORARY_PASSWORD`
  // (`auth-fixtures.js`). O segundo falha na primeira tentativa de concluir o
  // autocadastro.
  ["primeiro.acesso@gmail.com", 3, "Recepção", "Recepcionista", USER_STATUS.INVITED, "hr", 1],
  ["falha-cadastro@gmail.com", 3, "Copa", "Garçom", USER_STATUS.INVITED, "hr", 1],
  // Convite cancelado: sai da lista de convites, continua na de usuários (DEC-072
  // q6), e o e-mail aceita um novo convite (FEAT-USER-012).
  ["convite.cancelado@gmail.com", 3, "Copa", "Garçom", USER_STATUS.INVITATION_CANCELLED, "manager", 30],
];

export const MOCK_RESEND_FAILURE_EMAIL = "reenvio.falha@gmail.com";
export const MOCK_CANCEL_FAILURE_EMAIL = "cancelamento.falha@gmail.com";
// O convidado trocou a senha enquanto a lista estava aberta: reenviar ou
// cancelar responde `USER_INVALID_STATE`.
export const MOCK_ALREADY_ACCEPTED_EMAIL = "ja.aceito@gmail.com";
// Prefixo de e-mail cujo convite falha na primeira tentativa de cada execução
// (`SERVICE_UNAVAILABLE`), e é aceito na repetição.
export const MOCK_INVITE_FAILURE_PREFIX = "falha-envio";
/** Convites para e-mails com este prefixo caem em cargo sem perfil (409). */
export const MOCK_JOB_TITLE_WITHOUT_ROLES_PREFIX = "sem-perfil";
// O mesmo, para a conclusão do autocadastro (USR 03.11).
export const MOCK_REGISTRATION_FAILURE_PREFIX = "falha-cadastro";
// Foto de perfil com este trecho no nome é aceita no autocadastro e reprovada
// depois: o perfil passa a trazer `photoStatus: rejected` (SPEC-017, US6). A
// reprovada no envio e a falha de envio usam os padrões de `files-fixtures.js`.
export const MOCK_PROFILE_PHOTO_LATE_REJECTED_PATTERN = /recusa-depois/i;
// Foto de perfil com este trecho no nome não sai da verificação: o perfil traz
// `photoStatus: verifying`, como a quarentena do ADR-023.
export const MOCK_PROFILE_PHOTO_VERIFYING_PATTERN = /em-verificacao/i;

// Endereços que a consulta por CEP encontra (`lookupAddressByPostalCode`). Um
// CEP válido fora desta lista responde `ADDRESS_NOT_FOUND`, como o ViaCEP sem
// resultado ou indisponível (ADR-027).
export const MOCK_ADDRESSES = Object.freeze({
  80010000: Object.freeze({
    street: "Rua XV de Novembro",
    district: "Centro",
    city: "Curitiba",
    state: "PR",
  }),
  "01310100": Object.freeze({
    street: "Avenida Paulista",
    district: "Bela Vista",
    city: "São Paulo",
    state: "SP",
  }),
  69005000: Object.freeze({
    street: "Avenida Eduardo Ribeiro",
    district: "Centro",
    city: "Manaus",
    state: "AM",
  }),
  // Cidade com CEP único: o ViaCEP devolve rua e bairro vazios (ADR-027).
  85960000: Object.freeze({
    street: "",
    district: "",
    city: "Marechal Cândido Rondon",
    state: "PR",
  }),
});

function buildInvitedUser(seed, index) {
  const [email, propertyIndex, sectorName, jobTitleName, status, inviter, sentHoursAgo] = seed;
  const property = MOCK_PROPERTIES[propertyIndex];
  const invitation = invitationOf(INVITERS[inviter], sentHoursAgo);

  return {
    id: `user-invited-${index + 1}`,
    email,
    status,
    admissionDate: invitation.sentAt.slice(0, 10),
    officialLink: officialLinkOf(property, sectorName, jobTitleName),
    invitation,
    documentFileIds: [],
    createdAt: invitation.sentAt,
  };
}

// Já trocou a senha e ainda não fez o autocadastro: sem nome.
function buildRegistrationPendingUser() {
  return {
    id: "user-registration-pending-1",
    email: "debora.campos@gmail.com",
    status: USER_STATUS.REGISTRATION_PENDING,
    admissionDate: "2026-10-10",
    officialLink: officialLinkOf(MOCK_PROPERTIES[3], "Recepção", "Recepcionista"),
    documentFileIds: [],
    createdAt: "2026-10-10T15:00:00Z",
  };
}

/**
 * Base inicial de usuários. É uma função para que o mock monte uma cópia
 * mutável a cada execução (e a cada teste que pedir o estado inicial).
 */
export function buildInitialUsers() {
  return [
    ...USER_SEEDS.map(buildActiveOrInactiveUser),
    ...INVITATION_SEEDS.map(buildInvitedUser),
    buildRegistrationPendingUser(),
  ];
}

/** Nome do convidante para a sessão atual, quando ela convida no mock. */
export function inviterFor(userId) {
  return (
    Object.values(INVITERS).find((inviter) => inviter.id === userId) ?? {
      id: userId,
      name: "Você",
    }
  );
}
