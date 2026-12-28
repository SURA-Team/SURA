import { ApiRequestError, getLoginErrorFeedback } from "../http/errors";

// AJUSTE-012: o aviso do login acompanha a causa da falha.

function feedbackOf(status, code) {
  return getLoginErrorFeedback(
    new ApiRequestError("Texto do servidor.", { status, code }),
  );
}

const WRONG_CREDENTIAL = {
  title: "Não foi possível entrar",
  description: "Confira seu e-mail e sua senha.",
  isWrongCredential: true,
};

describe("getLoginErrorFeedback", () => {
  it.each([
    ["credencial recusada", 401, "AUTH_LOGIN_FAILED"],
    ["dados recusados na validação", 400, "VALIDATION_ERROR"],
    ["conta sem acesso", 403, "ACCOUNT_INACTIVE"],
  ])("dá o mesmo aviso neutro para %s", (_cause, status, code) => {
    expect(feedbackOf(status, code)).toEqual(WRONG_CREDENTIAL);
  });

  it.each([
    ["sem internet", "NETWORK_ERROR"],
    ["tempo esgotado", "REQUEST_TIMEOUT"],
  ])("fala em conexão quando não há resposta: %s", (_cause, code) => {
    expect(feedbackOf(0, code)).toEqual({
      title: "Não foi possível conectar",
      description: "Verifique sua internet e tente novamente.",
      isWrongCredential: false,
    });
  });

  it.each([
    ["erro interno", 500, "INTERNAL_SERVER_ERROR"],
    ["serviço indisponível", 503, "SERVICE_UNAVAILABLE"],
    ["limitador indisponível", 503, "AUTH_RATE_LIMIT_UNAVAILABLE"],
  ])("não culpa a internet nem a senha com o servidor fora do ar: %s", (_cause, status, code) => {
    expect(feedbackOf(status, code)).toEqual({
      title: "Não foi possível entrar agora",
      description: "Tente novamente em alguns instantes.",
      isWrongCredential: false,
    });
  });

  it("pede para aguardar no limite de tentativas (ADR-041)", () => {
    expect(feedbackOf(429, "AUTH_RATE_LIMIT_EXCEEDED")).toEqual({
      title: "Muitas tentativas",
      description: "Aguarde alguns minutos e tente novamente.",
      isWrongCredential: false,
    });
  });

  it("não marca os campos com a senha temporária vencida, que estava correta", () => {
    expect(feedbackOf(401, "AUTH_TEMPORARY_PASSWORD_EXPIRED")).toMatchObject({
      title: "Não foi possível entrar",
      isWrongCredential: false,
    });
  });

  it("trata a falha inesperada do aplicativo como indisponibilidade", () => {
    expect(getLoginErrorFeedback(new Error("Falha inesperada")).title).toBe(
      "Não foi possível entrar agora",
    );
  });
});
