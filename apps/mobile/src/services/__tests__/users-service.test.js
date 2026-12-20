process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const {
  cancelInvitation,
  getInvitationOptions,
  getReactivationOptions,
  getTransferOptions,
  getUser,
  getUserFilterOptions,
  inactivateUser,
  inviteUser,
  listInvitations,
  listUsers,
  reactivateUser,
  resendInvitation,
  transferUser,
  USER_STATUS,
} = require("../users/users-service");
const { resetUsersMock } = require("../users/users-service.mock");
const { getProperty } = require("../properties/properties-service");
const { resetPropertiesMock } = require("../properties/properties-service.mock");
const { MOCK_MANAGER_CASES } = require("../mocks/fixtures/properties-fixtures");
const { MOCK_ACCOUNTS } = require("../mocks/fixtures/auth-fixtures");
const permissionsFixtures = require("../mocks/fixtures/permissions-fixtures");
const { ROLES } = require("../permissions/roles");

function contextOf(email) {
  const account = MOCK_ACCOUNTS.find((item) => item.email === email);

  return { roles: [...account.roles], userId: account.id };
}

const ADMIN = contextOf("admin@sura.test");
const MANAGER = contextOf("gestor@sura.test");
const SECTOR_MANAGER = contextOf("gestor-setor@sura.test");
const EMPLOYEE = { roles: [ROLES.EMPLOYEE], userId: "employee" };

function todayIso() {
  const now = new Date();
  const pad = (value) => String(value).padStart(2, "0");

  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
}

const VALID_LINK = Object.freeze({
  propertyId: "property-4",
  sectorId: "sector-recepcao",
  jobTitleId: "job-title-recepcionista",
});

function invitation(overrides = {}) {
  return {
    email: "novo.colaborador@gmail.com",
    officialLink: { ...VALID_LINK },
    admissionDate: todayIso(),
    ...overrides,
  };
}

async function allUsers(filters = {}, context = ADMIN) {
  const firstPage = await listUsers({ pageSize: 500, filters }, context);

  return firstPage.items;
}

beforeEach(() => {
  resetUsersMock();
});

describe("listUsers (FEAT-USER-004 e FEAT-USER-008)", () => {
  it("pagina por nome crescente, sem os inativos", async () => {
    const page = await listUsers({}, ADMIN);
    const names = page.items.map((user) => user.name ?? user.email);

    expect(page.items).toHaveLength(6);
    expect(page.pagination).toEqual(
      expect.objectContaining({ page: 1, pageSize: 6, totalPages: expect.any(Number) }),
    );
    expect([...names].sort((a, b) => a.localeCompare(b, "pt-BR"))).toEqual(names);

    const everyone = await allUsers();
    expect(everyone.some((user) => user.status === USER_STATUS.INACTIVE)).toBe(false);
  });

  it("mostra os inativos só com o filtro de situação", async () => {
    const inactive = await allUsers({ status: USER_STATUS.INACTIVE });

    expect(inactive.length).toBeGreaterThan(0);
    expect(inactive.every((user) => user.status === USER_STATUS.INACTIVE)).toBe(true);
  });

  it("busca pelo nome ou pelo e-mail, sem caixa nem acento", async () => {
    const byName = await allUsers({}, ADMIN);
    const result = await listUsers({ search: "PATRICIA", pageSize: 50 }, ADMIN);

    expect(result.items.map((user) => user.name)).toEqual(["Patrícia Alves"]);
    expect(byName.length).toBeGreaterThan(result.items.length);

    const byEmail = await listUsers({ search: "carlos.menezes@", pageSize: 50 }, ADMIN);
    expect(byEmail.items.map((user) => user.name)).toEqual(["Carlos Menezes"]);
  });

  it("combina os filtros de propriedade, setor, cargo e data de cadastro", async () => {
    const result = await allUsers({
      propertyId: "property-1",
      sectorId: "sector-financeiro",
      jobTitleId: "job-title-gerente-financeiro",
      createdFrom: "2024-03-10",
      createdTo: "2024-03-31",
    });

    expect(result.map((user) => user.name)).toEqual(["Marina Souza"]);
  });

  it("sem a permissão de dados pessoais, a busca considera só o nome", async () => {
    const byEmail = await listUsers({ search: "carlos.menezes@", pageSize: 50 }, MANAGER);
    expect(byEmail.items).toEqual([]);

    const byName = await listUsers({ search: "carlos men", pageSize: 50 }, MANAGER);
    expect(byName.items.map((user) => user.name)).toEqual(["Carlos Menezes"]);
  });

  it("sem filtro, traz todas as situações menos a inativa", async () => {
    const statuses = new Set((await allUsers()).map((user) => user.status));

    expect([...statuses].sort()).toEqual(
      Object.values(USER_STATUS)
        .filter((status) => status !== USER_STATUS.INACTIVE)
        .sort(),
    );
  });

  it("reúne convidados e convites expirados no filtro de convite pendente", async () => {
    const result = await allUsers({ status: "pendingInvitation" });

    expect(new Set(result.map((user) => user.status))).toEqual(
      new Set([USER_STATUS.INVITED, USER_STATUS.INVITATION_EXPIRED]),
    );
  });

  it("ordena pelo nome, com quem não tem nome no fim nas duas direções", async () => {
    const names = async (sortOrder) =>
      (await listUsers({ sortBy: "name", sortOrder, pageSize: 100 }, ADMIN)).items.map(
        (user) => user.name,
      );
    const ascending = await names("asc");
    const descending = await names("desc");
    const named = ascending.filter(Boolean);

    expect(named[0]).toBe("Adriana Almeida");
    expect(descending.filter(Boolean)).toEqual([...named].reverse());
    for (const list of [ascending, descending]) {
      expect(list.slice(0, named.length).every(Boolean)).toBe(true);
      expect(list.length).toBeGreaterThan(named.length);
    }
  });

  it("ordena pela data de cadastro", async () => {
    const { items } = await listUsers(
      { sortBy: "createdAt", sortOrder: "desc", pageSize: 100 },
      ADMIN,
    );
    const dates = items.map((user) => user.createdAt);

    expect(dates).toEqual([...dates].sort().reverse());
  });

  it("o convite cancelado também abre no detalhe", async () => {
    const [cancelled] = await allUsers({ status: USER_STATUS.INVITATION_CANCELLED });

    await expect(getUser(cancelled.id, ADMIN)).resolves.toMatchObject({
      status: USER_STATUS.INVITATION_CANCELLED,
    });
  });

  it("recusa período com data inicial depois da final", async () => {
    await expect(
      listUsers({ filters: { createdFrom: "2026-02-01", createdTo: "2026-01-01" } }, ADMIN),
    ).rejects.toMatchObject({ status: 400, code: "VALIDATION_ERROR" });
  });

  it("recusa quem não tem users.users.read", async () => {
    await expect(listUsers({}, EMPLOYEE)).rejects.toMatchObject({
      status: 403,
      code: "FORBIDDEN",
    });
  });
});

describe("getUser", () => {
  it("devolve CPF e endereço só com users.personalData.read", async () => {
    const withData = await getUser("user-1", ADMIN);
    const withoutData = await getUser("user-1", MANAGER);

    expect(withData.cpf).toMatch(/^\d{11}$/);
    expect(withData.address).toEqual(expect.objectContaining({ city: expect.any(String) }));
    expect(withoutData).not.toHaveProperty("cpf");
    expect(withoutData).not.toHaveProperty("address");
    expect(withoutData.officialLink.property.name).toBe(withData.officialLink.property.name);
  });

  it("traz o gestor derivado e responde USER_NOT_FOUND para id desconhecido", async () => {
    const user = await getUser("user-2", ADMIN);

    expect(user.manager).toEqual(expect.objectContaining({ name: expect.any(String) }));
    await expect(getUser("nao-existe", ADMIN)).rejects.toMatchObject({
      status: 404,
      code: "USER_NOT_FOUND",
    });
  });
});

// SPEC-015, FR-025 e FR-026; formatos do ADR-055, item 4.
describe("dados pessoais mascarados (ADR-055)", () => {
  const FULL_FIELDS = ["cpf", "email", "phone", "address"];
  const MASKED_FIELDS = ["maskedCpf", "maskedEmail", "maskedPhone"];

  async function idOf(name) {
    const { items } = await listUsers({ search: name, pageSize: 50 }, ADMIN);
    return items.find((user) => user.name === name).id;
  }

  function expectMasked(user) {
    for (const field of FULL_FIELDS) expect(user).not.toHaveProperty(field);
    expect(user.documentFileIds).toEqual([]);
  }

  function expectFull(user) {
    for (const field of MASKED_FIELDS) expect(user).not.toHaveProperty(field);
  }

  it("sem a permissão, o detalhe traz só os campos mascarados", async () => {
    const adriana = await getUser(await idOf("Adriana Almeida"), MANAGER);

    expect(adriana).toMatchObject({
      maskedCpf: "***.444.777-**",
      maskedEmail: "a***@redeandrade.com.br",
      maskedPhone: "(41) *****-8888",
    });
    expectMasked(adriana);
  });

  it("o telefone fixo mostra quatro asteriscos", async () => {
    const bruno = await getUser(await idOf("Bruno Tavares"), MANAGER);

    expect(bruno.maskedPhone).toBe("(41) ****-4444");
  });

  it("a resposta da inativação segue a mesma regra (SPEC-015, research D5)", async () => {
    const id = await idOf("Adriana Almeida");
    // Nenhum papel do mock inativa sem ver os dados pessoais.
    const permissions = jest
      .spyOn(permissionsFixtures, "findPermissionsByRoles")
      .mockReturnValue(["users.users.inactivate"]);

    try {
      const adriana = await inactivateUser(id, { reason: "Desligamento" }, ADMIN);

      expect(adriana.maskedEmail).toBe("a***@redeandrade.com.br");
      expectMasked(adriana);
    } finally {
      permissions.mockRestore();
    }
  });

  it("com a permissão, traz os completos e nenhum mascarado", async () => {
    const adriana = await getUser(await idOf("Adriana Almeida"), ADMIN);

    expect(adriana).toMatchObject({
      cpf: "11144477735",
      email: "adriana.almeida@redeandrade.com.br",
      phone: "41999998888",
      address: expect.any(Object),
    });
    expectFull(adriana);
  });

  it("a lista segue a mesma regra, e o convidado sem CPF nem telefone omite os mascarados", async () => {
    const masked = await allUsers({}, MANAGER);
    masked.forEach(expectMasked);
    expect(masked.every((user) => /^.\*{3}@/.test(user.maskedEmail))).toBe(true);

    const invited = masked.find((user) => user.status === USER_STATUS.INVITED);
    expect(invited).not.toHaveProperty("maskedCpf");
    expect(invited).not.toHaveProperty("maskedPhone");

    const full = await allUsers({}, ADMIN);
    full.forEach(expectFull);
    expect(full.every((user) => user.email.includes("@"))).toBe(true);
  });

  it("a própria pessoa vê os próprios dados completos, na lista e no detalhe", async () => {
    const id = await idOf("Adriana Almeida");
    const self = { roles: [ROLES.MANAGER], userId: id };
    const listed = (await allUsers({}, self)).find((user) => user.id === id);

    for (const user of [await getUser(id, self), listed]) {
      expect(user).toMatchObject({
        cpf: "11144477735",
        email: "adriana.almeida@redeandrade.com.br",
        phone: "41999998888",
      });
      expectFull(user);
    }
  });

  it("os convites de quem convidou continuam com o e-mail completo", async () => {
    const created = await inviteUser(invitation(), MANAGER);
    const { items } = await listInvitations({}, MANAGER);

    expect(created.email).toBe("novo.colaborador@gmail.com");
    expect(items.every((item) => item.email && !item.maskedEmail)).toBe(true);
    expect((await resendInvitation(created.id, MANAGER)).email).toBe(created.email);
    expect((await cancelInvitation(created.id, MANAGER)).email).toBe(created.email);
  });

  it("a massa da SPEC-015 cobre todas as situações", async () => {
    const statuses = new Set(
      (await allUsers({ status: Object.values(USER_STATUS) })).map((user) => user.status),
    );

    expect([...statuses].sort()).toEqual(Object.values(USER_STATUS).sort());
  });
});

describe("inactivateUser (FEAT-USER-006)", () => {
  it("exige motivo", async () => {
    await expect(inactivateUser("user-1", { reason: "   " }, ADMIN)).rejects.toMatchObject({
      status: 400,
      code: "VALIDATION_ERROR",
      details: { field: "reason" },
    });

    expect((await getUser("user-1", ADMIN)).status).toBe(USER_STATUS.ACTIVE);
  });

  it("inativa, encerra o vínculo e tira o usuário da lista padrão", async () => {
    const result = await inactivateUser("user-1", { reason: " Desligamento " }, ADMIN);

    expect(result).toEqual(
      expect.objectContaining({
        status: USER_STATUS.INACTIVE,
        inactivationReason: "Desligamento",
      }),
    );
    expect(result).not.toHaveProperty("officialLink");
    expect((await allUsers()).some((user) => user.id === "user-1")).toBe(false);
  });

  it("não conclui em indisponibilidade, e o usuário continua ativo", async () => {
    const [user] = (await listUsers({ search: "Paulo Indisponível" }, ADMIN)).items;

    await expect(inactivateUser(user.id, { reason: "Teste" }, ADMIN)).rejects.toMatchObject({
      status: 503,
      code: "SERVICE_UNAVAILABLE",
    });
    expect((await getUser(user.id, ADMIN)).status).toBe(USER_STATUS.ACTIVE);
  });

  it("bloqueia o último responsável de uma propriedade", async () => {
    const [user] = (await listUsers({ search: "Ana Prado" }, ADMIN)).items;

    await expect(inactivateUser(user.id, { reason: "Teste" }, ADMIN)).rejects.toMatchObject({
      status: 409,
      code: "USER_IS_LAST_PROPERTY_MANAGER",
      details: { propertyIds: expect.arrayContaining(["property-1"]) },
    });
  });

  it("recusa usuário já inativo e quem não tem a permissão", async () => {
    await expect(inactivateUser("user-4", { reason: "x" }, ADMIN)).rejects.toMatchObject({
      code: "USER_ALREADY_INACTIVE",
    });
    await expect(inactivateUser("user-1", { reason: "x" }, MANAGER)).rejects.toMatchObject({
      status: 403,
      code: "FORBIDDEN",
    });
  });
});

describe("getInvitationOptions", () => {
  it("sem escopo, oferece as propriedades ativas", async () => {
    const options = await getInvitationOptions(ADMIN);

    expect(options.scope).toEqual({});
    expect(options.properties.length).toBeGreaterThan(5);
    expect(options.properties.map((property) => property.id)).not.toContain("property-6");
  });

  it("trava a propriedade do gerente de hotel", async () => {
    const options = await getInvitationOptions(MANAGER);

    expect(options.scope).toEqual({ propertyId: "property-4" });
    expect(options.properties.map((property) => property.id)).toEqual(["property-4"]);
  });

  it("trava propriedade e setor do gerente de setor", async () => {
    const options = await getInvitationOptions(SECTOR_MANAGER);

    expect(options.scope).toEqual({ propertyId: "property-1", sectorId: "sector-financeiro" });
    expect(options.properties[0].sectors.map((sector) => sector.id)).toEqual([
      "sector-financeiro",
    ]);
  });
});

describe("opções no formato do contrato (SPEC-019, T014)", () => {
  const jobTitleIds = (options) =>
    options.properties.flatMap((property) =>
      property.sectors.flatMap((sector) => sector.jobTitles.map((jobTitle) => jobTitle.id)),
    );
  const names = (items) => items.map((item) => item.name);
  const sortedNames = (items) => [...names(items)].sort((a, b) => a.localeCompare(b, "pt-BR"));

  it("o gerente de setor só vê os cargos inferiores ao dele no convite", async () => {
    const options = await getInvitationOptions(SECTOR_MANAGER);

    expect(options.properties[0].sectors[0].jobTitles.map((item) => item.name)).toEqual([
      "Analista Financeiro",
      "Assistente Financeiro",
    ]);
  });

  it("o filtro do gerente de setor traz todos os cargos do setor", async () => {
    const options = await getUserFilterOptions(SECTOR_MANAGER);

    expect(names(options.properties)).toHaveLength(1);
    expect(names(options.sectors)).toEqual(["Financeiro"]);
    expect(names(options.jobTitles)).toContain("Gerente Financeiro");
  });

  it("sem escopo, convite e filtro oferecem os mesmos cargos", async () => {
    const invitation = await getInvitationOptions(ADMIN);
    const filter = await getUserFilterOptions();

    expect(new Set(jobTitleIds(invitation))).toEqual(
      new Set(filter.jobTitles.map((jobTitle) => jobTitle.id)),
    );
  });

  it("propriedades, setores e cargos em ordem alfabética", async () => {
    const options = await getInvitationOptions(ADMIN);

    expect(names(options.properties)).toEqual(sortedNames(options.properties));
    for (const property of options.properties) {
      expect(names(property.sectors)).toEqual(sortedNames(property.sectors));
      for (const sector of property.sectors) {
        expect(names(sector.jobTitles)).toEqual(sortedNames(sector.jobTitles));
      }
    }
  });

  it("a transferência devolve scope, properties e o vínculo atual em current", async () => {
    const user = await getUser("user-1", ADMIN);
    const options = await getTransferOptions("user-1", ADMIN);

    expect(Object.keys(options).sort()).toEqual(["current", "properties", "scope"]);
    expect(options.scope).toEqual({});
    expect(options.current).toEqual({
      property: { id: user.officialLink.property.id, name: user.officialLink.property.name },
      sector: { id: user.officialLink.sector.id, name: user.officialLink.sector.name },
      jobTitle: { id: user.officialLink.jobTitle.id, name: user.officialLink.jobTitle.name },
    });
  });

  it("a transferência exige users.users.transfer", async () => {
    await expect(getTransferOptions("user-1", EMPLOYEE)).rejects.toMatchObject({ status: 403 });
  });

  it("a transferência recusa usuário inexistente (404) e inativo (409)", async () => {
    await expect(getTransferOptions("nao-existe", ADMIN)).rejects.toMatchObject({ status: 404 });

    const [inactive] = await allUsers({ status: USER_STATUS.INACTIVE });
    await expect(getTransferOptions(inactive.id, ADMIN)).rejects.toMatchObject({
      status: 409,
      code: "USER_ALREADY_INACTIVE",
    });
  });
});

describe("inviteUser (FEAT-USER-012)", () => {
  it("convida com os cinco campos e o convite aparece nos pendentes", async () => {
    const created = await inviteUser(invitation({ email: "  Novo.Colaborador@Gmail.com " }), MANAGER);

    expect(created).toEqual(
      expect.objectContaining({
        email: "novo.colaborador@gmail.com",
        status: USER_STATUS.INVITED,
        invitation: expect.objectContaining({ sentAt: expect.any(String) }),
      }),
    );

    const pending = await listInvitations({}, MANAGER);
    expect(pending.items[0].id).toBe(created.id);
  });

  it.each([
    ["email", { email: "" }],
    ["propertyId", { officialLink: { ...VALID_LINK, propertyId: "" } }],
    ["sectorId", { officialLink: { ...VALID_LINK, sectorId: "" } }],
    ["jobTitleId", { officialLink: { ...VALID_LINK, jobTitleId: "" } }],
    ["admissionDate", { admissionDate: "" }],
    ["admissionDate", { admissionDate: "1999-12-31" }],
    ["admissionDate", { admissionDate: "2999-01-01" }],
  ])("recusa sem %s válido", async (field, overrides) => {
    await expect(inviteUser(invitation(overrides), ADMIN)).rejects.toMatchObject({
      status: 400,
      code: "VALIDATION_ERROR",
      details: { field },
    });
  });

  it("recusa propriedade fora do escopo", async () => {
    await expect(
      inviteUser(
        invitation({
          officialLink: {
            propertyId: "property-8",
            sectorId: "sector-recepcao",
            jobTitleId: "job-title-recepcionista",
          },
        }),
        MANAGER,
      ),
    ).rejects.toMatchObject({ status: 403, code: "FORBIDDEN" });
  });

  it.each([
    ["carlos.menezes@redeandrade.com.br", "USER_EMAIL_ALREADY_IN_USE"],
    ["debora.campos@gmail.com", "USER_EMAIL_ALREADY_IN_USE"],
    ["ana.lima@gmail.com", "USER_INVITATION_ALREADY_PENDING"],
    ["carlos.rocha@gmail.com", "USER_INVITATION_ALREADY_PENDING"],
    ["joao.pereira@redeandrade.com.br", "USER_EMAIL_BELONGS_TO_INACTIVE_USER"],
  ])("recusa %s com %s", async (email, code) => {
    await expect(inviteUser(invitation({ email }), ADMIN)).rejects.toMatchObject({
      status: 409,
      code,
    });
  });

  it("recusa o cargo sem perfil com 409 JOB_TITLE_WITHOUT_ROLES, sem gravar", async () => {
    await expect(
      inviteUser(invitation({ email: "sem-perfil@gmail.com" }), MANAGER),
    ).rejects.toMatchObject({ status: 409, code: "JOB_TITLE_WITHOUT_ROLES" });
    expect((await listInvitations({}, MANAGER)).items.map((item) => item.email)).not.toContain(
      "sem-perfil@gmail.com",
    );
  });

  it("aceita de novo o e-mail de um convite cancelado", async () => {
    const result = await inviteUser(invitation({ email: "convite.cancelado@gmail.com" }), MANAGER);

    expect(result.status).toBe(USER_STATUS.INVITED);
  });

  it("falha na primeira tentativa do cenário de envio e aceita a repetição, sem duplicar", async () => {
    const input = invitation({ email: "falha-envio@gmail.com" });

    await expect(inviteUser(input, MANAGER)).rejects.toMatchObject({
      status: 503,
      code: "SERVICE_UNAVAILABLE",
    });
    expect((await listInvitations({}, MANAGER)).items.map((item) => item.email)).not.toContain(
      "falha-envio@gmail.com",
    );

    await inviteUser(input, MANAGER);
    const emails = (await listInvitations({}, MANAGER)).items.map((item) => item.email);
    expect(emails.filter((email) => email === "falha-envio@gmail.com")).toHaveLength(1);
  });
});

describe("listInvitations, resendInvitation e cancelInvitation", () => {
  it("lista só convidado e convite expirado de quem convidou, do mais recente ao mais antigo", async () => {
    const { items } = await listInvitations({}, MANAGER);

    expect(items.map((item) => item.email)).toEqual([
      "joao.pereira.novo@gmail.com",
      "ana.lima@gmail.com",
      "carlos.rocha@gmail.com",
    ]);
    expect(items.map((item) => item.status)).toEqual([
      USER_STATUS.INVITED,
      USER_STATUS.INVITED,
      USER_STATUS.INVITATION_EXPIRED,
    ]);
  });

  it("filtra por uma das duas situações", async () => {
    const { items } = await listInvitations({ status: USER_STATUS.INVITATION_EXPIRED }, MANAGER);

    expect(items.map((item) => item.email)).toEqual(["carlos.rocha@gmail.com"]);
  });

  it("reenvia o convite expirado, que volta a convidado com prazo novo", async () => {
    const expired = (await listInvitations({}, MANAGER)).items[2];
    const resent = await resendInvitation(expired.id, MANAGER);

    expect(resent.status).toBe(USER_STATUS.INVITED);
    expect(Date.parse(resent.invitation.expiresAt)).toBeGreaterThan(Date.now());
  });

  it("cancela, e o convite sai da lista", async () => {
    const [first] = (await listInvitations({}, MANAGER)).items;
    await cancelInvitation(first.id, MANAGER);

    const emails = (await listInvitations({}, MANAGER)).items.map((item) => item.email);
    expect(emails).not.toContain(first.email);
  });

  it("não deixa outra pessoa reenviar ou cancelar", async () => {
    const [first] = (await listInvitations({}, MANAGER)).items;

    await expect(cancelInvitation(first.id, ADMIN)).rejects.toMatchObject({ code: "FORBIDDEN" });
  });

  it("mantém o convite quando o reenvio ou o cancelamento ficam indisponíveis", async () => {
    const byEmail = async (email) =>
      (await listInvitations({}, ADMIN)).items.find((item) => item.email === email);

    await expect(
      resendInvitation((await byEmail("reenvio.falha@gmail.com")).id, ADMIN),
    ).rejects.toMatchObject({ status: 503 });
    await expect(
      cancelInvitation((await byEmail("cancelamento.falha@gmail.com")).id, ADMIN),
    ).rejects.toMatchObject({ status: 503 });

    expect(await byEmail("reenvio.falha@gmail.com")).toBeDefined();
    expect(await byEmail("cancelamento.falha@gmail.com")).toBeDefined();
  });

  it("responde USER_INVALID_STATE quando o convidado já trocou a senha", async () => {
    const accepted = (await listInvitations({}, ADMIN)).items.find(
      (item) => item.email === "ja.aceito@gmail.com",
    );

    await expect(resendInvitation(accepted.id, ADMIN)).rejects.toMatchObject({
      status: 409,
      code: "USER_INVALID_STATE",
    });
    const emails = (await listInvitations({}, ADMIN)).items.map((item) => item.email);
    expect(emails).not.toContain("ja.aceito@gmail.com");
  });
});

// SPEC-013, história 5: o mock de Usuários consulta e aplica o efeito sobre os
// responsáveis da propriedade no mock de propriedades, como o `users-api` faz
// com `checkUserPropertyManagerChange` e `applyUserPropertyManagerChange` do
// `org-api` (research D5, D6 e D9). Os usuários das fixtures: Ana Prado (A de
// P1), Carla Meneses (A de P2), Eduarda Nogueira (B de P2) e Gabriel Assunção
// (R, adicional em dois hotéis).
describe("SPEC-013 — responsáveis da propriedade na inativação e na transferência (mock)", () => {
  beforeEach(() => {
    resetPropertiesMock();
  });

  afterAll(() => {
    resetPropertiesMock();
  });

  async function userNamed(name) {
    const { items } = await listUsers({ search: name, pageSize: 50 }, ADMIN);
    return items.find((user) => user.name === name);
  }

  async function managersOf(propertyId) {
    const { property } = await getProperty(propertyId);
    return (property.managers ?? []).map(({ name, primary }) => [name, primary]);
  }

  // A sede não tem Recepção: para P1, o destino é Atendimento, com troca de
  // cargo e, por isso, com `roles`.
  function destinationOf(propertyId) {
    return propertyId === MOCK_MANAGER_CASES.P1
      ? { propertyId, sectorId: "sector-atendimento", jobTitleId: "job-title-atendente", roles: ["recepcao"] }
      : { propertyId, sectorId: "sector-recepcao", jobTitleId: "job-title-supervisor-de-recepcao" };
  }

  it("inativar B de P2 segue e encerra a responsabilidade dele (cenário 5.1)", async () => {
    const eduarda = await userNamed("Eduarda Nogueira");

    await expect(inactivateUser(eduarda.id, { reason: "Desligamento" }, ADMIN)).resolves.toMatchObject({
      status: USER_STATUS.INACTIVE,
    });
    expect(await managersOf(MOCK_MANAGER_CASES.P2)).toEqual([["Carla Meneses", true]]);
  });

  it("transferir B de P2 para P1: sai de P2 e entra em P1 como adicional (cenário 5.2)", async () => {
    const eduarda = await userNamed("Eduarda Nogueira");

    const result = await transferUser(eduarda.id, destinationOf(MOCK_MANAGER_CASES.P1), ADMIN);

    expect(result.user.officialLink.property.id).toBe(MOCK_MANAGER_CASES.P1);
    expect(result.warnings).toEqual([]);
    expect(await managersOf(MOCK_MANAGER_CASES.P2)).toEqual([["Carla Meneses", true]]);
    expect(await managersOf(MOCK_MANAGER_CASES.P1)).toEqual([
      ["Ana Prado", true],
      ["Eduarda Nogueira", false],
    ]);
  });

  it("transferir a única responsável de P1 é bloqueado, e nada muda (cenário 5.3)", async () => {
    const ana = await userNamed("Ana Prado");

    await expect(
      transferUser(
        ana.id,
        { propertyId: "property-2", sectorId: "sector-financeiro", jobTitleId: "job-title-gerente-financeiro" },
        ADMIN,
      ),
    ).rejects.toMatchObject({
      status: 409,
      code: "USER_IS_LAST_PROPERTY_MANAGER",
      details: { propertyIds: [MOCK_MANAGER_CASES.P1] },
    });
    expect((await getUser(ana.id, ADMIN)).officialLink.property.id).toBe(MOCK_MANAGER_CASES.P1);
    expect(await managersOf(MOCK_MANAGER_CASES.P1)).toEqual([["Ana Prado", true]]);
  });

  it("transferir na mesma propriedade não muda os responsáveis (research D6)", async () => {
    const ana = await userNamed("Ana Prado");

    const result = await transferUser(
      ana.id,
      { propertyId: MOCK_MANAGER_CASES.P1, sectorId: "sector-atendimento", jobTitleId: "job-title-atendente", roles: ["recepcao"] },
      ADMIN,
    );

    expect(result.user.officialLink.sector.id).toBe("sector-atendimento");
    expect(await managersOf(MOCK_MANAGER_CASES.P1)).toEqual([["Ana Prado", true]]);
  });

  it("transferir R mantém os dois hotéis pelos quais responde (cenário 5.4, FR-014)", async () => {
    const gabriel = await userNamed("Gabriel Assunção");

    const result = await transferUser(
      gabriel.id,
      { propertyId: "property-2", sectorId: "sector-operacoes", jobTitleId: "job-title-coordenador-de-operacoes" },
      ADMIN,
    );

    expect(result.warnings).toEqual([]);
    expect(await managersOf("property-8")).toEqual([
      ["Bruno Salgado", true],
      ["Gabriel Assunção", false],
    ]);
    expect(await managersOf("property-9")).toEqual([
      ["Camila Antunes", true],
      ["Gabriel Assunção", false],
    ]);
  });

  it("com o novo principal escolhido, a inativação de A de P2 conclui e B passa a principal (cenário 5.5)", async () => {
    const carla = await userNamed("Carla Meneses");

    await inactivateUser(
      carla.id,
      {
        reason: "Desligamento",
        primaryManagers: [{ propertyId: MOCK_MANAGER_CASES.P2, userId: "manager-eduarda-nogueira" }],
      },
      ADMIN,
    );

    expect(await managersOf(MOCK_MANAGER_CASES.P2)).toEqual([["Eduarda Nogueira", true]]);
  });

  it("sem o novo principal, recusa com os responsáveis que ficam, e nada muda (cenário 5.6)", async () => {
    const carla = await userNamed("Carla Meneses");

    await expect(inactivateUser(carla.id, { reason: "Desligamento" }, ADMIN)).rejects.toMatchObject({
      status: 409,
      code: "USER_IS_PRIMARY_PROPERTY_MANAGER",
      details: {
        properties: [
          {
            propertyId: MOCK_MANAGER_CASES.P2,
            propertyName: "Rede Andrade Belém",
            remainingManagers: [{ id: "manager-eduarda-nogueira", name: "Eduarda Nogueira" }],
          },
        ],
      },
    });
    await expect(
      transferUser(carla.id, destinationOf(MOCK_MANAGER_CASES.P1), ADMIN),
    ).rejects.toMatchObject({ status: 409, code: "USER_IS_PRIMARY_PROPERTY_MANAGER" });
    expect((await getUser(carla.id, ADMIN)).status).toBe(USER_STATUS.ACTIVE);
    expect(await managersOf(MOCK_MANAGER_CASES.P2)).toEqual([
      ["Carla Meneses", true],
      ["Eduarda Nogueira", false],
    ]);
  });

  it("transferir B de P2 para P5 conclui sem entrar em P5 e avisa (cenário 5.7)", async () => {
    const eduarda = await userNamed("Eduarda Nogueira");

    const result = await transferUser(eduarda.id, destinationOf(MOCK_MANAGER_CASES.P5), ADMIN);

    expect(result.warnings).toEqual([
      {
        code: "PROPERTY_MANAGERS_LIMIT_REACHED",
        propertyId: MOCK_MANAGER_CASES.P5,
        propertyName: "Rede Andrade Belo Horizonte",
      },
    ]);
    expect(await managersOf(MOCK_MANAGER_CASES.P2)).toEqual([["Carla Meneses", true]]);
    expect((await managersOf(MOCK_MANAGER_CASES.P5)).map(([name]) => name)).not.toContain(
      "Eduarda Nogueira",
    );
  });

  it.each([
    ["usuário que não fica", [{ propertyId: "property-5", userId: "manager-andre-bittencourt" }]],
    ["propriedade em que ela não é a principal", [{ propertyId: "property-1", userId: "manager-ana-prado" }]],
    [
      "propriedade repetida",
      [
        { propertyId: "property-5", userId: "manager-eduarda-nogueira" },
        { propertyId: "property-5", userId: "manager-eduarda-nogueira" },
      ],
    ],
  ])("recusa `primaryManagers` com %s, e nada muda (cenário 5.8)", async (_case, primaryManagers) => {
    const carla = await userNamed("Carla Meneses");

    await expect(
      inactivateUser(carla.id, { reason: "Desligamento", primaryManagers }, ADMIN),
    ).rejects.toMatchObject({
      status: 400,
      code: "VALIDATION_ERROR",
      details: { field: "primaryManagers" },
    });
    expect((await getUser(carla.id, ADMIN)).status).toBe(USER_STATUS.ACTIVE);
  });
});

// SPEC-018, T007: o vínculo esperado e os casos do lote. As recusas vêm na ordem
// do servidor, e `details.field` traz só o último nome.
describe("SPEC-018 — transferência com o vínculo esperado (mock)", () => {
  beforeEach(() => {
    resetUsersMock();
    resetPropertiesMock();
  });

  const CARLOS = "user-2";
  const ORIGIN = Object.freeze({
    propertyId: "property-4",
    sectorId: "sector-recepcao",
    jobTitleId: "job-title-recepcionista",
  });
  const TARGET = Object.freeze({ ...ORIGIN, propertyId: "property-5" });

  async function propertyOf(id) {
    return (await getUser(id, ADMIN)).officialLink.property.id;
  }

  it("com o vínculo certo, transfere; repetida, responde TRANSFER_SAME_DESTINATION", async () => {
    const input = { ...TARGET, expectedLink: ORIGIN };

    const { user } = await transferUser(CARLOS, input, ADMIN);
    expect(user.officialLink).toMatchObject({
      property: { id: "property-5" },
      sector: { id: ORIGIN.sectorId },
      jobTitle: { id: ORIGIN.jobTitleId },
    });

    await expect(transferUser(CARLOS, input, ADMIN)).rejects.toMatchObject({
      status: 409,
      code: "TRANSFER_SAME_DESTINATION",
    });
  });

  it.each([
    ["propriedade", { propertyId: "property-8" }],
    ["setor", { sectorId: "sector-copa" }],
    ["cargo", { jobTitleId: "job-title-mensageiro" }],
  ])("com outro vínculo (%s), responde USER_LINK_CHANGED e nada muda", async (_, changed) => {
    await expect(
      transferUser(CARLOS, { ...TARGET, expectedLink: { ...ORIGIN, ...changed } }, ADMIN),
    ).rejects.toMatchObject({ status: 409, code: "USER_LINK_CHANGED" });
    expect(await propertyOf(CARLOS)).toBe("property-4");
  });

  it("confere o vínculo esperado antes do destino na estrutura, como o servidor", async () => {
    // A Sede Curitiba não tem a Recepção: sem o vínculo trocado, seria `sectorId`.
    const toHeadquarters = { ...ORIGIN, propertyId: "property-1" };

    await expect(
      transferUser(
        CARLOS,
        { ...toHeadquarters, expectedLink: { ...ORIGIN, sectorId: "sector-copa" } },
        ADMIN,
      ),
    ).rejects.toMatchObject({ code: "USER_LINK_CHANGED" });
    await expect(
      transferUser(CARLOS, { ...toHeadquarters, expectedLink: ORIGIN }, ADMIN),
    ).rejects.toMatchObject({ status: 400, code: "VALIDATION_ERROR", details: { field: "sectorId" } });
  });

  it("destino que não existe mais volta `propertyId`", async () => {
    await expect(
      transferUser(CARLOS, { ...ORIGIN, propertyId: "property-6", expectedLink: ORIGIN }, ADMIN),
    ).rejects.toMatchObject({ status: 400, details: { field: "propertyId" } });
  });

  it.each([[null], [{}], [{ propertyId: "property-4", sectorId: "sector-recepcao" }], [{ ...ORIGIN, name: "x" }]])(
    "vínculo esperado incompleto ou com campo a mais (%j) volta `expectedLink`",
    async (expectedLink) => {
      await expect(transferUser(CARLOS, { ...TARGET, expectedLink }, ADMIN)).rejects.toMatchObject({
        status: 400,
        code: "VALIDATION_ERROR",
        details: { field: "expectedLink" },
      });
    },
  );

  it("cargo igual ou superior ao de quem transfere é recusado com FORBIDDEN", async () => {
    const patricia = "user-5";
    const link = {
      propertyId: "property-2",
      sectorId: "sector-atendimento",
      jobTitleId: "job-title-supervisor-de-atendimento",
    };

    await expect(
      transferUser(patricia, { ...link, propertyId: "property-1", expectedLink: link }, ADMIN),
    ).rejects.toMatchObject({ status: 403, code: "FORBIDDEN" });
    expect(await propertyOf(patricia)).toBe("property-2");
  });
});

describe("reactivateUser (SPEC-016, ADR-056)", () => {
  const REACTIVATOR = { roles: ["reativador"], userId: "reativador" };
  const READER = { roles: ["leitor"], userId: "leitor" };
  const LINK = Object.freeze({
    propertyId: "property-4",
    sectorId: "sector-governanca",
    jobTitleId: "job-title-camareira",
  });
  const idOf = async (name) =>
    [
      ...(await allUsers()),
      ...(await allUsers({ status: "inactive" })),
    ].find((user) => user.name === name).id;
  const reactivate = (id, { key = "k1", context = REACTIVATOR, ...link } = {}) =>
    reactivateUser(id, { officialLink: { ...LINK, ...link } }, key, context);

  it("cenário 1.1: devolve o acesso com o vínculo novo, sem dados pessoais", async () => {
    const id = await idOf("Fábio Siqueira");
    expect(await getUser(id, ADMIN)).toMatchObject({
      status: "inactive",
      inactivationReason: "Desligamento",
    });

    const response = await reactivate(id);

    expect(Object.keys(response).sort()).toEqual([
      "id",
      "name",
      "officialLink",
      "reactivatedAt",
      "status",
    ]);
    expect(response).toMatchObject({
      id,
      name: "Fábio Siqueira",
      status: "active",
      officialLink: {
        property: { id: "property-4" },
        sector: { id: "sector-governanca", name: "Governança" },
        jobTitle: { id: "job-title-camareira", name: "Camareira" },
      },
    });
    const user = await getUser(id, ADMIN);
    expect(user).toMatchObject({ status: "active", officialLink: response.officialLink });
    expect(user).not.toHaveProperty("inactivationReason");
  });

  it("cenário 1.5: sem o autocadastro concluído, volta com o cadastro pendente", async () => {
    const { id } = (await allUsers()).find((user) => user.status === "registration_pending");
    await inactivateUser(id, { reason: "Desligamento" }, ADMIN);

    const response = await reactivate(id);

    expect(response.status).toBe("registration_pending");
    expect(response).not.toHaveProperty("name");
    await expect(reactivate(id)).resolves.toEqual(response);
    expect(await getUser(id, ADMIN)).toMatchObject({
      status: "registration_pending",
      officialLink: response.officialLink,
    });
  });

  it("cenário 2.1: quem já está ativo volta `USER_INVALID_STATE`", async () => {
    await expect(reactivate(await idOf("Adriana Almeida"))).rejects.toMatchObject({
      status: 409,
      code: "USER_INVALID_STATE",
    });
  });

  it.each([
    ["propertyId", { propertyId: "" }],
    ["propertyId", { propertyId: "property-inexistente" }],
    ["sectorId", { sectorId: "sector-juridico" }],
    ["jobTitleId", { jobTitleId: "job-title-recepcionista" }],
  ])("cenário 2.2: recusa `%s` sem o prefixo do vínculo (%j)", async (field, link) => {
    const id = await idOf("Fábio Siqueira");

    await expect(reactivate(id, link)).rejects.toMatchObject({
      status: 400,
      code: "VALIDATION_ERROR",
      details: { field },
    });
    expect((await getUser(id, ADMIN)).status).toBe("inactive");
  });

  it("cenário 2.2: sem a chave ou sem o vínculo, `VALIDATION_ERROR`", async () => {
    const id = await idOf("Fábio Siqueira");

    await expect(reactivateUser(id, { officialLink: LINK }, "", REACTIVATOR)).rejects.toMatchObject(
      { details: { field: "Idempotency-Key" } },
    );
    await expect(reactivateUser(id, {}, "k1", REACTIVATOR)).rejects.toMatchObject({
      details: { field: "officialLink" },
    });
  });

  it("cenário 2.2: cargo sem perfil volta `JOB_TITLE_WITHOUT_ROLES`", async () => {
    const id = await idOf("Fábio Siqueira");

    await expect(reactivate(id, { jobTitleId: "job-title-sem-perfil" })).rejects.toMatchObject({
      status: 409,
      code: "JOB_TITLE_WITHOUT_ROLES",
    });
    expect((await getUser(id, ADMIN)).status).toBe("inactive");
  });

  it("cenário 2.3: sem `users.users.reactivate`, nem reativa nem vê as opções", async () => {
    await expect(
      reactivate(await idOf("Fábio Siqueira"), { context: READER }),
    ).rejects.toMatchObject({ status: 403, code: "FORBIDDEN" });
    await expect(getReactivationOptions(READER)).rejects.toMatchObject({ code: "FORBIDDEN" });
  });

  it("cenário 2.4: a falha não reativa, e a mesma chave conclui", async () => {
    const id = await idOf("Hugo Indisponível");

    await expect(reactivate(id)).rejects.toMatchObject({ status: 503, code: "SERVICE_UNAVAILABLE" });
    expect((await getUser(id, ADMIN)).status).toBe("inactive");
    await expect(reactivate(id)).resolves.toMatchObject({ status: "active" });
  });

  it("cenário 2.4: repetir depois de concluída devolve a mesma resposta; com outro vínculo, recusa a chave", async () => {
    const id = await idOf("Gil Moraes");
    const response = await reactivate(id);

    await expect(reactivate(id)).resolves.toEqual(response);
    await expect(reactivate(id, { jobTitleId: "job-title-governanta" })).rejects.toMatchObject({
      status: 409,
      code: "IDEMPOTENCY_KEY_REUSED",
    });
    await expect(reactivate(id, { key: "k2" })).rejects.toMatchObject({
      code: "USER_INVALID_STATE",
    });
  });

  it("as opções são a árvore inteira do filtro, sem escopo", async () => {
    await expect(getReactivationOptions(REACTIVATOR)).resolves.toEqual({
      properties: (await getUserFilterOptions(ADMIN)).tree,
    });
  });
});
