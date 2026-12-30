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
const { myNameOf, requestMyName } = require("../users/my-name");
const { ApiRequestError, getLoginErrorFeedback } = require("../http/errors");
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
    // Serviço de Usuários fora do ar (USR 17.10).
    await expect(lookupAddressByPostalCode("99999-503")).rejects.toMatchObject({
      status: 503,
      code: "SERVICE_UNAVAILABLE",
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

  // SPEC-017, D3 (T004): como o servidor, `details.fields` traz todos os
  // recusados, na ordem do corpo, e `field` é o primeiro.
  it("devolve todos os campos recusados em `details.fields`", async () => {
    const session = await signInAndChangePassword();

    await expect(
      completeMyRegistration(
        {
          ...REGISTRATION,
          firstName: " ",
          phone: "+5520999998888",
          address: { ...REGISTRATION.address, postalCode: "8001", city: "" },
        },
        contextOf(session),
      ),
    ).rejects.toMatchObject({
      status: 400,
      code: "VALIDATION_ERROR",
      details: {
        field: "firstName",
        fields: ["firstName", "phone", "address.postalCode", "address.city"],
      },
    });
  });

  it("recusa a foto reprovada na verificação simulada", async () => {
    const session = await signInAndChangePassword();
    const photo = await uploadProfilePhoto({ uri: "file:///foto-recusada.jpg", fileName: "foto-recusada.jpg" });

    await expect(
      completeMyRegistration({ ...REGISTRATION, photoFileId: photo.fileId }, contextOf(session)),
    ).rejects.toMatchObject({ status: 400, details: { field: "photoFileId", fields: ["photoFileId"] } });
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

  // SPEC-017, T004: `photoStatus` do data-model, seção 2.
  it.each([
    ["eu.jpg", "approved"],
    ["eu-em-verificacao.jpg", "verifying"],
    ["eu-recusa-depois.jpg", "rejected"],
  ])("com a foto %p, o perfil traz `photoStatus: %s`", async (fileName, photoStatus) => {
    const session = await signInAndChangePassword();
    const photo = await uploadProfilePhoto({ uri: `file:///${fileName}`, fileName });

    await completeMyRegistration({ ...REGISTRATION, photoFileId: photo.fileId }, contextOf(session));

    await expect(getMyProfile(contextOf(session))).resolves.toMatchObject({ photoStatus });
  });

  // AJUSTE-033: o menu e "Eu (lembrete)" mostram o nome de quem entrou.
  it("o nome de quem entrou só aparece depois de concluir, sem entrar de novo", async () => {
    const session = await signInAndChangePassword();
    await expect(resolveAccessStage(session)).resolves.toBe(ACCESS_STAGE.REGISTRATION);
    expect(myNameOf(session.user.id)).toBeNull();

    await completeMyRegistration(REGISTRATION, contextOf(session));
    await requestMyName(contextOf(session));
    expect(myNameOf(session.user.id)).toBe("Marina Teste");
  });

  it("a conta de administração da simulação tem o nome que o Chat já mostra", async () => {
    const session = await login({ email: "admin@sura.test", password: MOCK_PASSWORD });
    await resolveAccessStage(session);

    expect(myNameOf(session.user.id)).toBe("Administrador SURA");
  });

  it("sem foto, o perfil não traz `photoStatus`", async () => {
    const session = await signInAndChangePassword();
    await completeMyRegistration(REGISTRATION, contextOf(session));

    expect(await getMyProfile(contextOf(session))).not.toHaveProperty("photoStatus");
  });

  // SPEC-017, T004: limite de recusas por CPF em uso, como o servidor (ADR-057).
  describe("limite de recusas por CPF em uso", () => {
    const HOUR_MS = 60 * 60 * 1000;
    // Fora das fixtures de Usuários: o 111.444.777-35 passou a ser de uma usuária (SPEC-015).
    const FREE_CPF = "39053344705";

    async function refuseCpf(times, context, cpf) {
      for (let attempt = 0; attempt < times; attempt += 1) {
        await expect(
          completeMyRegistration({ ...REGISTRATION, cpf }, context),
        ).rejects.toMatchObject({ status: 409, code: "USER_CPF_ALREADY_IN_USE" });
      }
    }

    async function pendingWithTakenCpf() {
      const owner = await completeMyRegistration(
        REGISTRATION,
        contextOf(await signInAndChangePassword()),
      );
      resetAuthMock();
      const other = await signInAndChangePassword("falha-cadastro@gmail.com");

      return { context: contextOf(other), takenCpf: owner.cpf };
    }

    afterEach(() => {
      jest.restoreAllMocks();
    });

    it("a 5ª recusa ainda é 409; a 6ª chamada é 429 com `Retry-After`, mesmo com CPF livre", async () => {
      const { context, takenCpf } = await pendingWithTakenCpf();
      const start = Date.now();
      jest.spyOn(Date, "now").mockReturnValue(start);

      await refuseCpf(5, context, takenCpf);

      jest.spyOn(Date, "now").mockReturnValue(start + HOUR_MS + 500);
      await expect(
        completeMyRegistration({ ...REGISTRATION, cpf: FREE_CPF }, context),
      ).rejects.toMatchObject({
        status: 429,
        code: "USER_CPF_ATTEMPTS_EXCEEDED",
        // 23 horas menos meio segundo, arredondado para cima.
        retryAfterSeconds: 23 * 60 * 60,
      });
    });

    it("corpo inválido continua 400 durante o bloqueio", async () => {
      const { context, takenCpf } = await pendingWithTakenCpf();
      await refuseCpf(5, context, takenCpf);

      await expect(
        completeMyRegistration({ ...REGISTRATION, firstName: " " }, context),
      ).rejects.toMatchObject({ status: 400, code: "VALIDATION_ERROR" });
    });

    it("depois de 24 horas da primeira recusa, a janela recomeça", async () => {
      const { context, takenCpf } = await pendingWithTakenCpf();
      const start = Date.now();
      jest.spyOn(Date, "now").mockReturnValue(start);
      await refuseCpf(5, context, takenCpf);

      jest.spyOn(Date, "now").mockReturnValue(start + 24 * HOUR_MS);
      // Janela vencida: a recusa conta como a 1ª de outra janela.
      await refuseCpf(4, context, takenCpf);
      // 503 é a falha simulada da primeira tentativa de `falha-cadastro`.
      await expect(
        completeMyRegistration({ ...REGISTRATION, cpf: FREE_CPF }, context),
      ).rejects.toMatchObject({ status: 503 });
      await expect(
        completeMyRegistration({ ...REGISTRATION, cpf: FREE_CPF }, context),
      ).resolves.toMatchObject({ status: USER_STATUS.ACTIVE });
    });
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

  it("recusa o envio de tipo fora do ADR-015 em `contentType` (T058)", async () => {
    await expect(
      uploadProfilePhoto({ uri: "file://x.gif", fileName: "x.gif", mimeType: "image/gif" }),
    ).rejects.toMatchObject({ status: 400, details: { field: "contentType" } });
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
      getLoginErrorFeedback(
        new ApiRequestError("Texto do servidor.", {
          status: 401,
          code: "AUTH_TEMPORARY_PASSWORD_EXPIRED",
        }),
      ).description,
    ).toBe(
      'Sua senha temporária venceu. Se você recebeu um convite, peça um novo a quem convidou. Se o seu acesso foi reativado, toque em "Esqueci minha senha".',
    );
  });
});
