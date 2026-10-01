import { ApiRequestError, getLoginErrorMessage } from "../http/errors";
import {
  MOCK_EXPIRED_RESET_TOKEN,
  MOCK_PASSWORD,
  MOCK_VALID_RESET_TOKEN,
} from "../mocks/fixtures/auth-fixtures";

// A fachada resolve a implementacao a cada chamada, entao basta configurar as
// variaveis antes de importar o modulo.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";
delete process.env.EXPO_PUBLIC_API_BASE_URL;

const {
  forgotPassword,
  login,
  refreshSession,
  resetPassword,
} = require("../auth/auth-service");

async function expectApiRequestError(promise) {
  await expect(promise).rejects.toBeInstanceOf(ApiRequestError);

  return promise.catch((error) => error);
}

describe("login mockado", () => {
  it("retorna a sessão normalizada esperada pelo AuthProvider", async () => {
    const session = await login({
      email: "admin@sura.test",
      password: MOCK_PASSWORD,
    });

    expect(session).toEqual({
      accessToken: expect.any(String),
      refreshToken: expect.any(String),
      tokenType: "Bearer",
      expiresIn: expect.any(Number),
      refreshExpiresIn: expect.any(Number),
      // A janela de sessão do contrato só chega com a TASK-AUTH-015.
      sessionInactivityTimeout: null,
      sessionAbsoluteTimeout: null,
      sessionExpiresAt: expect.any(String),
      sessionExpiresIn: expect.any(Number),
      activityPromptAfter: expect.any(Number),
      requiresActivityConfirmation: false,
      user: {
        id: expect.any(String),
        email: "admin@sura.test",
        roles: ["admin"],
      },
    });
    expect(Date.parse(session.sessionExpiresAt)).toBeGreaterThan(Date.now());
  });

  it("normaliza espaços e maiúsculas do e-mail", async () => {
    const session = await login({
      email: "  ADMIN@sura.test  ",
      password: MOCK_PASSWORD,
    });

    expect(session.user.email).toBe("admin@sura.test");
  });

  it("expõe requiresActivityConfirmation quando a conta exige", async () => {
    const session = await login({
      email: "gestor@sura.test",
      password: MOCK_PASSWORD,
    });

    expect(session.requiresActivityConfirmation).toBe(true);
  });

  it("rejeita senha incorreta com o equivalente a HTTP 401", async () => {
    const error = await expectApiRequestError(
      login({ email: "admin@sura.test", password: "senha-errada" }),
    );

    expect(error.status).toBe(401);
    expect(error.code).toBe("INVALID_CREDENTIALS");
    expect(getLoginErrorMessage(error)).toBe(
      "E-mail ou senha incorretos. Confira os dados e tente novamente.",
    );
  });

  it("não permite enumerar contas: e-mail inexistente também retorna 401", async () => {
    const error = await expectApiRequestError(
      login({ email: "ninguem@sura.test", password: MOCK_PASSWORD }),
    );

    expect(error.status).toBe(401);
  });

  it("rejeita usuário inativo com o equivalente a HTTP 403", async () => {
    const error = await expectApiRequestError(
      login({ email: "inativo@sura.test", password: MOCK_PASSWORD }),
    );

    expect(error.status).toBe(403);
    expect(error.code).toBe("ACCOUNT_INACTIVE");
  });

  it("reproduz erro interno com o equivalente a HTTP 500", async () => {
    const error = await expectApiRequestError(
      login({ email: "erro@sura.test", password: MOCK_PASSWORD }),
    );

    expect(error.status).toBe(500);
    expect(error.code).toBe("INTERNAL_SERVER_ERROR");
  });

  it("reproduz timeout com status 0, como o cliente HTTP real", async () => {
    const error = await expectApiRequestError(
      login({ email: "timeout@sura.test", password: MOCK_PASSWORD }),
    );

    expect(error.status).toBe(0);
    expect(error.code).toBe("REQUEST_TIMEOUT");
    expect(getLoginErrorMessage(error)).toBe(
      "Não foi possível conectar. Verifique sua internet e tente novamente.",
    );
  });

  it("rejeita credenciais vazias com o equivalente a HTTP 400", async () => {
    const error = await expectApiRequestError(login({ email: "", password: "" }));

    expect(error.status).toBe(400);
  });
});

describe("refreshSession mockado", () => {
  async function loginAs(email) {
    return login({ email, password: MOCK_PASSWORD });
  }

  it("rotaciona o par de tokens e não devolve o usuário, como a API", async () => {
    const session = await loginAs("admin@sura.test");
    const renewed = await refreshSession({ refreshToken: session.refreshToken });

    expect(renewed.accessToken).toEqual(expect.any(String));
    expect(renewed.accessToken).not.toBe(session.accessToken);
    expect(renewed.refreshToken).not.toBe(session.refreshToken);
    expect(renewed.user).toBeNull();

    const renewedAgain = await refreshSession({ refreshToken: renewed.refreshToken });
    expect(renewedAgain.refreshToken).not.toBe(renewed.refreshToken);
  });

  it("recusa token desconhecido com HTTP 401 AUTH_REFRESH_FAILED", async () => {
    const error = await expectApiRequestError(
      refreshSession({ refreshToken: "token-qualquer" }),
    );

    expect(error.status).toBe(401);
    expect(error.code).toBe("AUTH_REFRESH_FAILED");
  });

  it("possui uma conta cuja renovação é recusada", async () => {
    const session = await loginAs("retomada-recusada@sura.test");
    const error = await expectApiRequestError(
      refreshSession({ refreshToken: session.refreshToken }),
    );

    expect(error.status).toBe(401);
    expect(error.code).toBe("AUTH_REFRESH_FAILED");
  });

  it("possui uma conta cuja renovação perde a resposta", async () => {
    const session = await loginAs("retomada-sem-resposta@sura.test");
    const error = await expectApiRequestError(
      refreshSession({ refreshToken: session.refreshToken }),
    );

    expect(error.status).toBe(0);
    expect(error.code).toBe("REQUEST_TIMEOUT");
  });
});

describe("latência artificial", () => {
  const originalLatency = process.env.EXPO_PUBLIC_MOCK_LATENCY_MS;

  afterEach(() => {
    process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = originalLatency;
  });

  it("aguarda a latência configurada, mantendo o loading testável", async () => {
    process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "40";

    const startedAt = Date.now();
    await login({ email: "admin@sura.test", password: MOCK_PASSWORD });

    expect(Date.now() - startedAt).toBeGreaterThanOrEqual(30);
  });

  it("faz o cenário de timeout esperar bem mais que a latência normal", async () => {
    process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "20";

    const startedAt = Date.now();
    await login({
      email: "timeout@sura.test",
      password: MOCK_PASSWORD,
    }).catch(() => {});

    expect(Date.now() - startedAt).toBeGreaterThanOrEqual(120);
  });
});

describe("forgotPassword mockado", () => {
  it("aceita qualquer e-mail válido sem revelar se a conta existe", async () => {
    const known = await forgotPassword({ email: "admin@sura.test" });
    const unknown = await forgotPassword({ email: "desconhecido@exemplo.com" });

    expect(known.Message).toBe(unknown.Message);
    expect(unknown.Message).toEqual(expect.any(String));
  });

  it("expõe o token de redefinição usado no fluxo de reset", async () => {
    const result = await forgotPassword({ email: "qualquer@exemplo.com" });

    expect(result.ResetToken).toBe(MOCK_VALID_RESET_TOKEN);
  });

  it("rejeita e-mail inválido com o equivalente a HTTP 400", async () => {
    const error = await expectApiRequestError(
      forgotPassword({ email: "sem-arroba" }),
    );

    expect(error.status).toBe(400);
  });

  it("possui um cenário determinístico de erro interno", async () => {
    const error = await expectApiRequestError(
      forgotPassword({ email: "erro@sura.test" }),
    );

    expect(error.status).toBe(500);
  });
});

describe("resetPassword mockado", () => {
  it("aceita o token mockado conhecido", async () => {
    const result = await resetPassword({
      resetToken: MOCK_VALID_RESET_TOKEN,
      newPassword: "nova-senha-123",
    });

    expect(result.Message).toEqual(expect.any(String));
    expect(Date.parse(result.PasswordChangedAt)).not.toBeNaN();
  });

  it("rejeita token inválido", async () => {
    const error = await expectApiRequestError(
      resetPassword({ resetToken: "token-qualquer", newPassword: "nova-senha" }),
    );

    expect(error.status).toBe(400);
    expect(error.code).toBe("RESET_TOKEN_INVALID");
  });

  it("rejeita token expirado", async () => {
    const error = await expectApiRequestError(
      resetPassword({
        resetToken: MOCK_EXPIRED_RESET_TOKEN,
        newPassword: "nova-senha",
      }),
    );

    expect(error.status).toBe(410);
    expect(error.code).toBe("RESET_TOKEN_EXPIRED");
  });

  it("rejeita senha curta demais", async () => {
    const error = await expectApiRequestError(
      resetPassword({ resetToken: MOCK_VALID_RESET_TOKEN, newPassword: "123" }),
    );

    expect(error.status).toBe(422);
    expect(error.code).toBe("WEAK_PASSWORD");
  });
});
