const {
  PASSWORD_RESET_FEEDBACK,
  PASSWORD_RESET_MESSAGES,
  formatCountdown,
  getForgotPasswordErrorFeedback,
  getResendSecondsLeft,
  getResetPasswordErrorFeedback,
  getVerifyCodeErrorFeedback,
  isValidResetCode,
  sanitizeResetCode,
  validateRecoveryEmail,
} = require("../password-reset-model");
const { NEW_PASSWORD_FORM_MESSAGES, validateNewPasswordForm } = require("../new-password-form");
const { PASSWORD_TOO_LONG_MESSAGE } = require("../password-policy");

// TASK-AUTH-033: redefinição de senha em três etapas (ADR-014).

describe("pedido do código", () => {
  it("usa os textos da seção 3.2 e 3.3, sem espaço para o e-mail", () => {
    expect(PASSWORD_RESET_MESSAGES.REQUEST_SENT_TITLE).toBe("Confira seu e-mail");
    expect(PASSWORD_RESET_MESSAGES.REQUEST_SENT_DESCRIPTION).toBe(
      "Se esse e-mail estiver cadastrado, enviaremos um código de 6 dígitos.",
    );
    expect(PASSWORD_RESET_MESSAGES.REQUEST_SENT_ACTION).toBe("Digitar código");
    expect(PASSWORD_RESET_MESSAGES.RESEND_SENT).toBe(
      "Se esse e-mail estiver cadastrado, enviaremos um novo código.",
    );
  });

  it("valida o e-mail antes de enviar", () => {
    expect(validateRecoveryEmail("  ")).toBe(PASSWORD_RESET_MESSAGES.EMAIL_REQUIRED);
    expect(validateRecoveryEmail("sem-arroba")).toBe(PASSWORD_RESET_MESSAGES.EMAIL_INVALID);
    expect(validateRecoveryEmail(" pessoa@exemplo.com ")).toBeNull();
  });

  it("traduz as recusas sem repetir o texto do servidor", () => {
    expect(getForgotPasswordErrorFeedback({ code: "VALIDATION_ERROR", status: 400 })).toEqual({
      type: PASSWORD_RESET_FEEDBACK.FIELD,
      message: PASSWORD_RESET_MESSAGES.EMAIL_INVALID,
    });
    expect(
      getForgotPasswordErrorFeedback({ code: "AUTH_RATE_LIMIT_EXCEEDED", status: 429 }).title,
    ).toBe("Muitas tentativas");
    expect(getForgotPasswordErrorFeedback(new Error("rede")).type).toBe(
      PASSWORD_RESET_FEEDBACK.DIALOG,
    );
  });
});

describe("código de seis dígitos", () => {
  it("guarda só dígitos, até seis", () => {
    expect(sanitizeResetCode("12 34-56 78")).toBe("123456");
    expect(sanitizeResetCode("abc")).toBe("");
  });

  it("só aceita exatamente seis dígitos", () => {
    expect(isValidResetCode("123456")).toBe(true);
    expect(isValidResetCode("12345")).toBe(false);
    expect(isValidResetCode("1234567")).toBe(false);
    expect(isValidResetCode("12345a")).toBe(false);
  });

  it("mantém a pessoa no fluxo em cada recusa, sem mostrar o código", () => {
    const code = "987654";

    for (const errorCode of [
      "PASSWORD_CODE_INVALID",
      "PASSWORD_CODE_EXPIRED",
      "PASSWORD_CODE_ALREADY_USED",
    ]) {
      const feedback = getVerifyCodeErrorFeedback({ code: errorCode, status: 400 });
      expect(feedback.type).toBe(PASSWORD_RESET_FEEDBACK.FIELD);
      expect(feedback.message).not.toContain(code);
    }

    expect(
      getVerifyCodeErrorFeedback({ code: "PASSWORD_CODE_ATTEMPTS_EXCEEDED", status: 400 }).type,
    ).toBe(PASSWORD_RESET_FEEDBACK.RESTART);
    expect(getVerifyCodeErrorFeedback({ status: 429 }).type).toBe(PASSWORD_RESET_FEEDBACK.DIALOG);
  });
});

describe("reenvio", () => {
  it("libera o reenvio depois de 60 segundos", () => {
    const sentAt = 1_000_000;

    expect(getResendSecondsLeft(null, sentAt)).toBe(0);
    expect(getResendSecondsLeft(sentAt, sentAt)).toBe(60);
    expect(getResendSecondsLeft(sentAt, sentAt + 18_400)).toBe(42);
    expect(getResendSecondsLeft(sentAt, sentAt + 60_000)).toBe(0);
    expect(formatCountdown(42)).toBe("0:42");
    expect(formatCountdown(60)).toBe("1:00");
  });
});

describe("nova senha", () => {
  const SEVENTY_TWO_BYTES = `Aa1@${"é".repeat(34)}`;
  const SEVENTY_FOUR_BYTES = `Aa1@${"é".repeat(35)}`;

  it("não submete senha com menos de 8 caracteres", () => {
    expect(validateNewPasswordForm({ newPassword: "Aa1@aaa", confirmation: "Aa1@aaa" })).toEqual({
      composition: true,
    });
  });

  it("recusa nova senha ou confirmação acima de 72 bytes, sem repetir a senha", () => {
    const errors = validateNewPasswordForm({
      newPassword: SEVENTY_FOUR_BYTES,
      confirmation: SEVENTY_FOUR_BYTES,
    });

    expect(errors).toEqual({
      newPassword: PASSWORD_TOO_LONG_MESSAGE,
      confirmation: PASSWORD_TOO_LONG_MESSAGE,
    });
    expect(validateNewPasswordForm({ newPassword: "NovaSenha@1", confirmation: SEVENTY_FOUR_BYTES }))
      .toEqual({ confirmation: PASSWORD_TOO_LONG_MESSAGE });
  });

  it("submete a senha com exatamente 72 bytes que atende às quatro classes", () => {
    expect(
      validateNewPasswordForm({ newPassword: SEVENTY_TWO_BYTES, confirmation: SEVENTY_TWO_BYTES }),
    ).toEqual({});
  });

  it("exige confirmação igual", () => {
    expect(validateNewPasswordForm({ newPassword: "NovaSenha@1", confirmation: "Outra@123" })).toEqual({
      confirmation: NEW_PASSWORD_FORM_MESSAGES.MISMATCH,
    });
  });

  it("não deixa a pessoa presa com o resetToken recusado", () => {
    for (const errorCode of [
      "PASSWORD_RESET_TOKEN_INVALID",
      "PASSWORD_RESET_TOKEN_EXPIRED",
      "PASSWORD_RESET_TOKEN_ALREADY_USED",
    ]) {
      expect(getResetPasswordErrorFeedback({ code: errorCode, status: 400 }).type).toBe(
        PASSWORD_RESET_FEEDBACK.RESTART,
      );
    }
  });

  it("mostra uma mensagem segura quando o servidor recusa a senha", () => {
    const feedback = getResetPasswordErrorFeedback({
      code: "VALIDATION_ERROR",
      status: 400,
      message: "Senha NovaSenha@1 inválida",
      details: { field: "newPassword" },
    });

    expect(feedback.type).toBe(PASSWORD_RESET_FEEDBACK.FIELD);
    expect(feedback.message).not.toContain("NovaSenha@1");
    expect(feedback.message).not.toContain("inválida");
  });
});
