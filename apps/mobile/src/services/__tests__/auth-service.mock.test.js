import { ApiRequestError, getLoginErrorFeedback } from "../http/errors";
import {
  MOCK_EXPIRED_RESET_TOKEN,
  MOCK_PASSWORD,
  MOCK_VALID_RESET_CODE,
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
  verifyPasswordCode,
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
      // Janela de sessão com os valores do contrato, como a API real devolve.
      sessionInactivityTimeout: 1800,
      sessionAbsoluteTimeout: 43200,
      user: {
        id: expect.any(String),
        email: "admin@sura.test",
        roles: ["admin"],
      },
    });
  });

  it("normaliza espaços e maiúsculas do e-mail", async () => {
    const session = await login({
      email: "  ADMIN@sura.test  ",
      password: MOCK_PASSWORD,
    });

    expect(session.user.email).toBe("admin@sura.test");
  });

  it("rejeita senha incorreta com o equivalente a HTTP 401", async () => {
    const error = await expectApiRequestError(
      login({ email: "admin@sura.test", password: "senha-errada" }),
    );

    expect(error.status).toBe(401);
    expect(error.code).toBe("INVALID_CREDENTIALS");
    expect(getLoginErrorFeedback(error)).toMatchObject({
      title: "Não foi possível entrar",
      description: "Confira seu e-mail e sua senha.",
    });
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
    expect(getLoginErrorFeedback(error)).toMatchObject({
      title: "Não foi possível conectar",
      description: "Verifique sua internet e tente novamente.",
    });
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

    expect(known).toEqual(unknown);
    expect(unknown.message).toEqual(expect.any(String));
  });

  it("não devolve código nem resetToken, como o contrato (ADR-014)", async () => {
    const result = await forgotPassword({ email: "qualquer@exemplo.com" });

    expect(Object.keys(result)).toEqual(["message"]);
  });

  it("possui um cenário determinístico de excesso de pedidos (429)", async () => {
    const error = await expectApiRequestError(
      forgotPassword({ email: "limite@sura.test" }),
    );

    expect(error.status).toBe(429);
    expect(error.code).toBe("AUTH_RATE_LIMIT_EXCEEDED");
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

describe("verifyPasswordCode mockado (TASK-AUTH-033)", () => {
  it("emite o resetToken para o código válido", async () => {
    await expect(
      verifyPasswordCode({ email: "qualquer@exemplo.com", code: MOCK_VALID_RESET_CODE }),
    ).resolves.toEqual({ resetToken: MOCK_VALID_RESET_TOKEN, expiresIn: 600 });
  });

  it.each([
    ["000000", "PASSWORD_CODE_INVALID"],
    ["111111", "PASSWORD_CODE_EXPIRED"],
    ["222222", "PASSWORD_CODE_ALREADY_USED"],
    ["333333", "PASSWORD_CODE_ATTEMPTS_EXCEEDED"],
  ])("o código %s responde 400 %s, sem repetir o código", async (code, errorCode) => {
    const error = await expectApiRequestError(
      verifyPasswordCode({ email: "qualquer@exemplo.com", code }),
    );

    expect(error.status).toBe(400);
    expect(error.code).toBe(errorCode);
    expect(error.message).not.toContain(code);
  });

  it("dá a mesma resposta para e-mail cadastrado e não cadastrado", async () => {
    const known = await verifyPasswordCode({ email: "admin@sura.test", code: "000000" }).catch(
      (error) => error,
    );
    const unknown = await verifyPasswordCode({ email: "ninguem@exemplo.com", code: "000000" }).catch(
      (error) => error,
    );

    expect([known.status, known.code]).toEqual([unknown.status, unknown.code]);
  });

  it("recusa código que não tem exatamente seis dígitos", async () => {
    for (const code of ["12345", "1234567", "12345a"]) {
      const error = await expectApiRequestError(
        verifyPasswordCode({ email: "qualquer@exemplo.com", code }),
      );

      expect(error.code).toBe("VALIDATION_ERROR");
    }
  });
});

describe("resetPassword mockado", () => {
  const VALID_PASSWORD = "NovaSenha@1";

  it("aceita o token mockado conhecido com senha dentro da política", async () => {
    const result = await resetPassword({
      resetToken: MOCK_VALID_RESET_TOKEN,
      newPassword: VALID_PASSWORD,
    });

    expect(result).toEqual({ message: expect.any(String) });
  });

  it.each([
    ["444444", "PASSWORD_RESET_TOKEN_INVALID"],
    ["555555", "PASSWORD_RESET_TOKEN_EXPIRED"],
    ["666666", "PASSWORD_RESET_TOKEN_ALREADY_USED"],
  ])("o token emitido pelo código %s responde 400 %s", async (code, errorCode) => {
    const { resetToken } = await verifyPasswordCode({ email: "qualquer@exemplo.com", code });
    const error = await expectApiRequestError(
      resetPassword({ resetToken, newPassword: VALID_PASSWORD }),
    );

    expect(error.status).toBe(400);
    expect(error.code).toBe(errorCode);
  });

  it("rejeita token desconhecido", async () => {
    const error = await expectApiRequestError(
      resetPassword({ resetToken: "token-qualquer", newPassword: VALID_PASSWORD }),
    );

    expect(error.code).toBe("PASSWORD_RESET_TOKEN_INVALID");
  });

  it("rejeita token expirado", async () => {
    const error = await expectApiRequestError(
      resetPassword({ resetToken: MOCK_EXPIRED_RESET_TOKEN, newPassword: VALID_PASSWORD }),
    );

    expect(error.code).toBe("PASSWORD_RESET_TOKEN_EXPIRED");
  });

  it.each([
    ["curta", "Ab@1"],
    ["sem símbolo", "NovaSenha1"],
    ["acima de 72 bytes", `Aa1@${"é".repeat(35)}`],
  ])("rejeita senha %s sem repetir o valor", async (_label, newPassword) => {
    const error = await expectApiRequestError(
      resetPassword({ resetToken: MOCK_VALID_RESET_TOKEN, newPassword }),
    );

    expect(error.status).toBe(400);
    expect(error.code).toBe("VALIDATION_ERROR");
    expect(error.details).toEqual({ field: "newPassword" });
    expect(error.message).not.toContain(newPassword);
  });

  it("aceita senha com exatamente 72 bytes em UTF-8", async () => {
    const newPassword = `Aa1@${"é".repeat(34)}`;
    expect(new TextEncoder().encode(newPassword).length).toBe(72);

    await expect(
      resetPassword({ resetToken: MOCK_VALID_RESET_TOKEN, newPassword }),
    ).resolves.toEqual({ message: expect.any(String) });
  });
});
