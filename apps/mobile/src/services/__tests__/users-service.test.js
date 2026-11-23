process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const {
  cancelInvitation,
  getInvitationOptions,
  getUser,
  inactivateUser,
  inviteUser,
  listInvitations,
  listUsers,
  resendInvitation,
  USER_STATUS,
} = require("../users/users-service");
const { resetUsersMock } = require("../users/users-service.mock");
const { MOCK_ACCOUNTS } = require("../mocks/fixtures/auth-fixtures");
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

  it("reúne convidados e convites expirados no filtro de convite pendente", async () => {
    const result = await allUsers({
      status: [USER_STATUS.INVITED, USER_STATUS.INVITATION_EXPIRED],
    });

    expect(result.length).toBeGreaterThan(0);
    expect(
      result.every((user) =>
        [USER_STATUS.INVITED, USER_STATUS.INVITATION_EXPIRED].includes(user.status),
      ),
    ).toBe(true);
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
    ["officialLink.propertyId", { officialLink: { ...VALID_LINK, propertyId: "" } }],
    ["officialLink.sectorId", { officialLink: { ...VALID_LINK, sectorId: "" } }],
    ["officialLink.jobTitleId", { officialLink: { ...VALID_LINK, jobTitleId: "" } }],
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
