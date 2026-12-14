process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";
delete process.env.EXPO_PUBLIC_API_BASE_URL;

const { changePassword, login } = require("../auth/auth-service");
const { resetAuthMock } = require("../auth/auth-service.mock");
const { ACCESS_STAGE, resolveAccessStage } = require("../auth/access-stage");
const {
  completeMyRegistration,
  getMyProfile,
  inactivateUser,
  listUsers,
  lookupAddressByPostalCode,
  reactivateUser,
  uploadProfilePhoto,
  USER_STATUS,
} = require("../users/users-service");
const { resetUsersMock } = require("../users/users-service.mock");
const { ApiRequestError, getLoginErrorMessage } = require("../http/errors");
const { MOCK_PASSWORD, MOCK_TEMPORARY_PASSWORD } = require("../mocks/fixtures/auth-fixtures");

const INVITEE = "primeiro.acesso@gmail.com";
const NEW_PASSWORD = "NovaSenha@1";

function contextOf(session) {
  return { userId: session.user.id, email: session.user.email };
}

const REGISTRATION = Object.freeze({
  firstName: "Marina",
  lastName: "Teste",
  cpf: "52998224725",
  phone: "+5541999998888",
  address: {
    postalCode: "80010000",
    street: "Rua XV de Novembro",
    district: "Centro",
    city: "Curitiba",
    state: "PR",
    number: "1200",
  },
});

async function signInAndChangePassword(email = INVITEE) {
  const session = await login({ email, password: MOCK_TEMPORARY_PASSWORD });
  await changePassword({
    accessToken: session.accessToken,
    currentPassword: MOCK_TEMPORARY_PASSWORD,
    newPassword: NEW_PASSWORD,
  });

  // Como no app: a primeira consulta do perfil depois da troca passa o
  // convidado a cadastro pendente (ADR-026).
  const unrestricted = { ...session, passwordChangeRequired: undefined };
  await getMyProfile(contextOf(unrestricted));

  return unrestricted;
}

beforeEach(() => {
  resetUsersMock();
  resetAuthMock();
});

describe("login com a senha temporÃ¡ria (FEAT-AUTH-009)", () => {
  it("abre uma sessÃ£o restrita para o convidado", async () => {
    const session = await login({ email: INVITEE, password: MOCK_TEMPORARY_PASSWORD });

    expect(session.passwordChangeRequired).toBe(true);
    expect(session.user.email).toBe(INVITEE);
    await expect(resolveAccessStage(session)).resolves.toBe(ACCESS_STAGE.PASSWORD_CHANGE);
  });

  it("recusa senha errada com a resposta neutra", async () => {
    await expect(login({ email: INVITEE, password: "errada" })).rejects.toMatchObject({
      status: 401,
      code: "INVALID_CREDENTIALS",
    });
  });

  it("avisa que a senha temporÃ¡ria venceu sÃ³ com a senha correta", async () => {
    await expect(
      login({ email: "carlos.rocha@gmail.com", password: MOCK_TEMPORARY_PASSWORD }),
    ).rejects.toMatchObject({ status: 401, code: "AUTH_TEMPORARY_PASSWORD_EXPIRED" });
    await expect(login({ email: "carlos.rocha@gmail.com", password: "x" })).rejects.toMatchObject({
      code: "INVALID_CREDENTIALS",
    });
  });

  it("nÃ£o deixa entrar com convite cancelado", async () => {
    await expect(
      login({ email: "convite.cancelado@gmail.com", password: MOCK_TEMPORARY_PASSWORD }),
    ).rejects.toMatchObject({ code: "INVALID_CREDENTIALS" });
  });

  it("mantÃ©m a sessÃ£o comum sem passwordChangeRequired", async () => {
    const session = await login({ email: "admin@sura.test", password: MOCK_PASSWORD });

    expect(session).not.toHaveProperty("passwordChangeRequired");
    await expect(resolveAccessStage(session)).resolves.toBe(ACCESS_STAGE.READY);
  });
});

describe("troca obrigatÃ³ria de senha", () => {
  it("recusa nova senha igual Ã  temporÃ¡ria (RN-AUTH-40)", async () => {
    const session = await login({ email: INVITEE, password: MOCK_TEMPORARY_PASSWORD });

    await expect(
      changePassword({
        accessToken: session.accessToken,
        currentPassword: MOCK_TEMPORARY_PASSWORD,
        newPassword: MOCK_TEMPORARY_PASSWORD,
      }),
    ).rejects.toMatchObject({ status: 400, details: { field: "newPassword" } });
  });

  it("recusa nova senha fora da polÃ­tica", async () => {
    const session = await login({ email: INVITEE, password: MOCK_TEMPORARY_PASSWORD });

    await expect(
      changePassword({
        accessToken: session.accessToken,
        currentPassword: MOCK_TEMPORARY_PASSWORD,
        newPassword: "fraca",
      }),
    ).rejects.toMatchObject({ code: "VALIDATION_ERROR" });
  });

  it("troca a senha, passa o convidado a cadastro pendente e aceita a nova senha no login", async () => {
    const session = await signInAndChangePassword();

    await expect(resolveAccessStage(session)).resolves.toBe(ACCESS_STAGE.REGISTRATION);
    expect((await getMyProfile(contextOf(session))).status).toBe(USER_STATUS.REGISTRATION_PENDING);

    await expect(login({ email: INVITEE, password: MOCK_TEMPORARY_PASSWORD })).rejects.toMatchObject({
      code: "INVALID_CREDENTIALS",
    });
    const again = await login({ email: INVITEE, password: NEW_PASSWORD });
    expect(again).not.toHaveProperty("passwordChangeRequired");
    // O app fechou antes de concluir: o prÃ³ximo acesso volta ao autocadastro.
    await expect(resolveAccessStage(again)).resolves.toBe(ACCESS_STAGE.REGISTRATION);
  });

  it("o cadastro pendente das fixtures entra com a senha comum e vai ao autocadastro", async () => {
    const session = await login({ email: "debora.campos@gmail.com", password: MOCK_PASSWORD });

    await expect(resolveAccessStage(session)).resolves.toBe(ACCESS_STAGE.REGISTRATION);
  });
});

describe("autocadastro (FEAT-USER-013)", () => {
  it("consulta o CEP, recusa formato invÃ¡lido e informa CEP nÃ£o encontrado", async () => {
    await expect(lookupAddressByPostalCode("80010-000")).resolves.toEqual({
      postalCode: "80010000",
      street: "Rua XV de Novembro",
      district: "Centro",
      city: "Curitiba",
      state: "PR",
    });
    await expect(lookupAddressByPostalCode("123")).rejects.toMatchObject({ code: "VALIDATION_ERROR" });
    await expect(lookupAddressByPostalCode("99999-999")).rejects.toMatchObject({
      status: 404,
      code: "ADDRESS_NOT_FOUND",
    });
  });

  it("conclui o cadastro e deixa o usuÃ¡rio ativo, com o acesso liberado", async () => {
    const session = await signInAndChangePassword();
    const user = await completeMyRegistration(REGISTRATION, contextOf(session));

    expect(user).toEqual(
      expect.objectContaining({ name: "Marina Teste", status: USER_STATUS.ACTIVE, cpf: "52998224725" }),
    );
    expect(user).not.toHaveProperty("invitation");
    await expect(resolveAccessStage(session)).resolves.toBe(ACCESS_STAGE.READY);
  });

  // SPEC-021: o mock grava e recusa o telefone como o servidor.
  it("grava o telefone só com os dígitos, sem o +55", async () => {
    const session = await signInAndChangePassword();
    const user = await completeMyRegistration(REGISTRATION, contextOf(session));

    expect(user.phone).toBe("41999998888");
  });

  it("grava o CEP com máscara só com os 8 dígitos e recusa o de outro tamanho", async () => {
    const session = await signInAndChangePassword();
    const address = { ...REGISTRATION.address, postalCode: "8001-000" };

    await expect(
      completeMyRegistration({ ...REGISTRATION, address }, contextOf(session)),
    ).rejects.toMatchObject({
      status: 400,
      details: { field: "address.postalCode", reason: "invalid_format" },
    });

    const user = await completeMyRegistration(
      { ...REGISTRATION, address: { ...REGISTRATION.address, postalCode: "80010-000" } },
      contextOf(session),
    );
    expect(user.address.postalCode).toBe("80010000");
  });

  it.each([
    ["+5541899998888", "invalid_format"],
    ["+5520999998888", "invalid_area_code"],
  ])("recusa o telefone %p com o motivo %p", async (phone, reason) => {
    const session = await signInAndChangePassword();

    await expect(
      completeMyRegistration({ ...REGISTRATION, phone }, contextOf(session)),
    ).rejects.toMatchObject({ status: 400, details: { field: "phone", reason } });
  });

  it.each([
    ["firstName", { firstName: " " }],
    ["cpf", { cpf: "11111111111" }],
    ["cpf", { cpf: "52998224724" }],
    ["phone", { phone: "+55999" }],
    ["address.state", { address: { ...REGISTRATION.address, state: "ParanÃ¡" } }],
  ])("recusa %s invÃ¡lido", async (field, overrides) => {
    const session = await signInAndChangePassword();

    await expect(
      completeMyRegistration({ ...REGISTRATION, ...overrides }, contextOf(session)),
    ).rejects.toMatchObject({ status: 400, details: { field } });
  });

  it("recusa CPF de outro usuÃ¡rio", async () => {
    const session = await signInAndChangePassword();
    const first = await completeMyRegistration(REGISTRATION, contextOf(session));
    resetAuthMock();

    const other = await signInAndChangePassword("falha-cadastro@gmail.com");
    await expect(
      completeMyRegistration({ ...REGISTRATION, cpf: first.cpf }, contextOf(other)),
    ).rejects.toMatchObject({ status: 409, code: "USER_CPF_ALREADY_IN_USE" });
  });

  it("falha na primeira tentativa do cenÃ¡rio e conclui na repetiÃ§Ã£o", async () => {
    const session = await signInAndChangePassword("falha-cadastro@gmail.com");

    await expect(completeMyRegistration(REGISTRATION, contextOf(session))).rejects.toMatchObject({
      status: 503,
    });
    await expect(completeMyRegistration(REGISTRATION, contextOf(session))).resolves.toMatchObject({
      status: USER_STATUS.ACTIVE,
    });
  });

  it("recusa concluir fora do cadastro pendente", async () => {
    const session = await login({ email: INVITEE, password: MOCK_TEMPORARY_PASSWORD });

    await expect(completeMyRegistration(REGISTRATION, contextOf(session))).rejects.toMatchObject({
      code: "USER_INVALID_STATE",
    });
  });

  it("envia a foto e informa a verificaÃ§Ã£o", async () => {
    await expect(uploadProfilePhoto({ uri: "file://eu.jpg", fileName: "eu.jpg" })).resolves.toMatchObject({
      verification: "pending",
    });
    await expect(
      uploadProfilePhoto({ uri: "file://x.jpg", fileName: "foto-recusada.jpg" }),
    ).resolves.toMatchObject({ verification: "rejected" });
  });
});

describe("primeiro acesso do reativado (SPEC-016, cenário 1.4)", () => {
  const ADMIN = { roles: ["admin"], userId: "admin" };
  const EMAIL = "fabio.siqueira@redeandrade.com.br";
  const OFFICIAL_LINK = {
    propertyId: "property-4",
    sectorId: "sector-governanca",
    jobTitleId: "job-title-camareira",
  };

  async function reactivate(idempotencyKey = "k1") {
    const { items } = await listUsers({ search: EMAIL, filters: { status: "inactive" } }, ADMIN);
    await reactivateUser(items[0].id, { officialLink: OFFICIAL_LINK }, idempotencyKey, ADMIN);

    return items[0].id;
  }

  it("troca a senha temporária e vai à tela inicial, sem o autocadastro", async () => {
    await reactivate();

    await expect(login({ email: EMAIL, password: MOCK_PASSWORD })).rejects.toMatchObject({
      code: "INVALID_CREDENTIALS",
    });
    const session = await login({ email: EMAIL, password: MOCK_TEMPORARY_PASSWORD });
    expect(session.passwordChangeRequired).toBe(true);
    await expect(resolveAccessStage(session)).resolves.toBe(ACCESS_STAGE.PASSWORD_CHANGE);

    const unrestricted = await signInAndChangePassword(EMAIL);
    await expect(resolveAccessStage(unrestricted)).resolves.toBe(ACCESS_STAGE.READY);
    expect((await getMyProfile(contextOf(unrestricted))).status).toBe(USER_STATUS.ACTIVE);

    await expect(login({ email: EMAIL, password: MOCK_TEMPORARY_PASSWORD })).rejects.toMatchObject({
      code: "INVALID_CREDENTIALS",
    });
    const again = await login({ email: EMAIL, password: NEW_PASSWORD });
    expect(again).not.toHaveProperty("passwordChangeRequired");
    await expect(resolveAccessStage(again)).resolves.toBe(ACCESS_STAGE.READY);
  });

  it("cenário 1.5: inativada antes do autocadastro, troca a senha e o conclui", async () => {
    const email = "debora.campos@gmail.com";
    const { items } = await listUsers({ search: email }, ADMIN);
    await inactivateUser(items[0].id, { reason: "Desligamento" }, ADMIN);
    await reactivateUser(items[0].id, { officialLink: OFFICIAL_LINK }, "k1", ADMIN);

    const session = await login({ email, password: MOCK_TEMPORARY_PASSWORD });
    expect(session.passwordChangeRequired).toBe(true);
    await expect(resolveAccessStage(session)).resolves.toBe(ACCESS_STAGE.PASSWORD_CHANGE);

    const unrestricted = await signInAndChangePassword(email);
    await expect(resolveAccessStage(unrestricted)).resolves.toBe(ACCESS_STAGE.REGISTRATION);

    const user = await completeMyRegistration(REGISTRATION, contextOf(unrestricted));
    expect(user.status).toBe(USER_STATUS.ACTIVE);
    await expect(resolveAccessStage(unrestricted)).resolves.toBe(ACCESS_STAGE.READY);
  });

  it("a senha definitiva de antes da inativação não volta a valer", async () => {
    const id = await reactivate();
    await signInAndChangePassword(EMAIL);
    await inactivateUser(id, { reason: "Desligamento" }, ADMIN);
    await reactivate("k2");

    await expect(login({ email: EMAIL, password: NEW_PASSWORD })).rejects.toMatchObject({
      code: "INVALID_CREDENTIALS",
    });
    await expect(login({ email: EMAIL, password: MOCK_TEMPORARY_PASSWORD })).resolves.toMatchObject({
      passwordChangeRequired: true,
    });
  });

  it("a senha temporária vencida orienta o convidado e o reativado (DEC-108 q1)", () => {
    expect(
      getLoginErrorMessage(
        new ApiRequestError("Texto do servidor.", {
          status: 401,
          code: "AUTH_TEMPORARY_PASSWORD_EXPIRED",
        }),
      ),
    ).toBe(
      'Sua senha temporária venceu. Se você recebeu um convite, peça um novo a quem convidou. Se o seu acesso foi reativado, toque em "Esqueci minha senha".',
    );
  });
});
