jest.mock("@/services/auth/auth-service", () => ({
  forgotPassword: jest.fn(),
  resetPassword: jest.fn(),
  verifyPasswordCode: jest.fn(),
}));
jest.mock("@/components/ui/AppModal", () => "AppModal");
jest.mock("@/components/ui/LoadingOverlay", () => "LoadingOverlay");
jest.mock("@/components/ui/Button", () => {
  const actual = jest.requireActual("@/components/ui/Button");
  return { ...actual, __esModule: true, default: "Button" };
});
jest.mock("@/features/auth/components/FormField", () => "FormField");
jest.mock("@/features/auth/components/ResetCodeInput", () => "ResetCodeInput");
jest.mock("@/features/auth/components/PasswordRequirements", () => "PasswordRequirements");

const React = require("react");
const { StyleSheet, Text } = require("react-native");
const { act, create } = require("react-test-renderer");
const {
  forgotPassword,
  resetPassword,
  verifyPasswordCode,
} = require("@/services/auth/auth-service");
const { ApiRequestError } = require("@/services/http/errors");
const ForgotPasswordScreen = require("@/features/auth/components/ForgotPasswordScreen").default;
const VerifyResetCodeScreen = require("@/features/auth/components/VerifyResetCodeScreen").default;
const ResetNewPasswordScreen = require("@/features/auth/components/ResetNewPasswordScreen").default;

// TASK-AUTH-033: as três etapas da redefinição de senha (ADR-014).

let renderer;

async function render(element) {
  await act(async () => {
    renderer = create(element);
  });
}

function field(label) {
  return renderer.root
    .findAll((node) => ["FormField", "ResetCodeInput"].includes(node.type))
    .find((node) => node.props.label === label);
}

function button(label) {
  return renderer.root
    .findAllByType("Button")
    .find((node) => node.props.label.startsWith(label));
}

function modal() {
  return renderer.root.findByType("AppModal").props;
}

function texts() {
  return renderer.root.findAllByType(Text).map((node) => [].concat(node.props.children).join(""));
}

async function type(label, value) {
  await act(async () => field(label).props.onChangeText(value));
}

async function press(label) {
  await act(async () => button(label).props.onPress());
}

beforeEach(() => {
  jest.clearAllMocks();
});

afterEach(() => {
  act(() => renderer?.unmount());
});

describe("AUTH 03.1 — pedido do código", () => {
  it("mostra a resposta neutra, sem o e-mail, e leva ao código", async () => {
    forgotPassword.mockResolvedValue({ message: "texto do servidor" });
    const onCodeRequested = jest.fn();
    const onEnterCode = jest.fn();
    await render(
      React.createElement(ForgotPasswordScreen, { onCodeRequested, onEnterCode }),
    );

    await type("E-mail", " pessoa@exemplo.com ");
    await press("Enviar código");

    expect(forgotPassword).toHaveBeenCalledWith({ email: "pessoa@exemplo.com" });
    expect(onCodeRequested).toHaveBeenCalledWith("pessoa@exemplo.com");
    expect(modal()).toMatchObject({
      iconName: "confirmed-bold",
      visible: true,
      title: "Confira seu e-mail",
      description: "Se esse e-mail estiver cadastrado, enviaremos um código de 6 dígitos.",
      primaryAction: { label: "Digitar código" },
    });
    expect(JSON.stringify(modal())).not.toContain("pessoa@exemplo.com");
    expect(JSON.stringify(modal())).not.toContain("texto do servidor");

    modal().primaryAction.onPress();
    expect(onEnterCode).toHaveBeenCalled();
  });

  it("o contorno fica com 1, como no frame", async () => {
    await render(React.createElement(ForgotPasswordScreen, {}));

    expect(StyleSheet.flatten(button("Voltar à tela de entrada").props.style)).toMatchObject({ borderWidth: 1 });
  });

  it("deixa 16 entre os botões, como no frame", async () => {
    await render(React.createElement(ForgotPasswordScreen));
    const group = button("Enviar código").parent;

    expect(StyleSheet.flatten(group.props.style).gap).toBe(16);
  });

  it("não envia e-mail inválido", async () => {
    await render(React.createElement(ForgotPasswordScreen));

    await type("E-mail", "sem-arroba");
    await press("Enviar código");

    expect(forgotPassword).not.toHaveBeenCalled();
    expect(field("E-mail").props.error).toBe("Digite um e-mail válido.");
  });

  it("segura um novo pedido durante os 60 segundos", async () => {
    await render(
      React.createElement(ForgotPasswordScreen, { lastSentAt: Date.now() }),
    );

    expect(button("Enviar código").props.disabled).toBe(true);
    expect(button("Enviar código").props.label).toMatch(/^Enviar código em [01]:\d\d$/);
    expect(button("Digitar código")).toBeDefined();
  });
});

describe("AUTH 03.2 — verificação do código", () => {
  const props = (overrides = {}) => ({
    email: "pessoa@exemplo.com",
    lastSentAt: null,
    onCodeResent: jest.fn(),
    onVerified: jest.fn(),
    onRestart: jest.fn(),
    ...overrides,
  });

  it("só envia um código com exatamente seis dígitos", async () => {
    verifyPasswordCode.mockResolvedValue({ resetToken: "token-opaco", expiresIn: 600 });
    const screenProps = props();
    await render(React.createElement(VerifyResetCodeScreen, screenProps));

    await type("Código de verificação", "12345");
    // O botão fica desabilitado até o sexto dígito, como no frame AUTH 03.2.
    expect(button("Verificar código").props.disabled).toBe(true);
    await press("Verificar código");
    expect(verifyPasswordCode).not.toHaveBeenCalled();
    expect(field("Código de verificação").props.error).toBe("Digite os 6 dígitos do código.");

    await type("Código de verificação", "12a3456789");
    expect(field("Código de verificação").props.value).toBe("123456");
    expect(button("Verificar código").props.disabled).toBe(false);
    await press("Verificar código");

    expect(verifyPasswordCode).toHaveBeenCalledWith({
      email: "pessoa@exemplo.com",
      code: "123456",
    });
    expect(screenProps.onVerified).toHaveBeenCalledWith("token-opaco");
  });

  it.each([
    "PASSWORD_CODE_INVALID",
    "PASSWORD_CODE_EXPIRED",
    "PASSWORD_CODE_ALREADY_USED",
  ])("%s fica na tela, limpa o campo e não mostra o código", async (code) => {
    verifyPasswordCode.mockRejectedValue(new ApiRequestError("Código 987654 inválido.", { status: 400, code }));
    const screenProps = props();
    await render(React.createElement(VerifyResetCodeScreen, screenProps));

    await type("Código de verificação", "987654");
    await press("Verificar código");

    expect(field("Código de verificação").props.value).toBe("");
    expect(field("Código de verificação").props.error).toEqual(expect.any(String));
    expect(field("Código de verificação").props.error).not.toContain("987654");
    expect(texts().join(" ")).not.toContain("987654");
    expect(screenProps.onRestart).not.toHaveBeenCalled();
    expect(screenProps.onVerified).not.toHaveBeenCalled();
  });

  it("tentativas esgotadas oferecem pedir um novo código", async () => {
    verifyPasswordCode.mockRejectedValue(
      new ApiRequestError("Limite.", { status: 400, code: "PASSWORD_CODE_ATTEMPTS_EXCEEDED" }),
    );
    const screenProps = props();
    await render(React.createElement(VerifyResetCodeScreen, screenProps));

    await type("Código de verificação", "987654");
    await press("Verificar código");

    expect(modal()).toMatchObject({ iconName: "error-bold", visible: true });
    expect(modal().primaryAction.label).toBe("Pedir novo código");
    // A ação e o voltar do Android fecham o modal pelo mesmo caminho.
    await act(async () => modal().onRequestClose());
    expect(screenProps.onRestart).toHaveBeenCalledTimes(1);
  });

  it("não verifica o código duas vezes com Enter e toque no mesmo frame", async () => {
    verifyPasswordCode.mockResolvedValue({ resetToken: "token-opaco", expiresIn: 600 });
    await render(React.createElement(VerifyResetCodeScreen, props()));
    await type("Código de verificação", "123456");

    await act(async () => {
      field("Código de verificação").props.onSubmitEditing();
      button("Verificar código").props.onPress();
    });

    expect(verifyPasswordCode).toHaveBeenCalledTimes(1);
  });

  it("o contorno fica com 1, como no frame", async () => {
    await render(React.createElement(VerifyResetCodeScreen, props()));

    expect(StyleSheet.flatten(button("Reenviar código").props.style)).toMatchObject({ borderWidth: 1 });
  });

  it("reenvia o código com a mensagem neutra da seção 3.3", async () => {
    forgotPassword.mockResolvedValue({ message: "texto do servidor" });
    const screenProps = props();
    await render(React.createElement(VerifyResetCodeScreen, screenProps));

    await press("Reenviar código");

    expect(forgotPassword).toHaveBeenCalledWith({ email: "pessoa@exemplo.com" });
    expect(screenProps.onCodeResent).toHaveBeenCalled();
    expect(texts()).toContain("Se esse e-mail estiver cadastrado, enviaremos um novo código.");
    expect(texts().join(" ")).not.toContain("pessoa@exemplo.com");
  });

  it("segura o reenvio durante os 60 segundos", async () => {
    await render(
      React.createElement(VerifyResetCodeScreen, props({ lastSentAt: Date.now() })),
    );

    expect(button("Reenviar código").props.disabled).toBe(true);
    await press("Reenviar código");
    expect(forgotPassword).not.toHaveBeenCalled();
  });
});

describe("AUTH 03.3 — nova senha", () => {
  const SEVENTY_TWO_BYTES = `Aa1@${"é".repeat(34)}`;
  const SEVENTY_FOUR_BYTES = `Aa1@${"é".repeat(35)}`;

  async function renderNewPassword(overrides = {}) {
    const screenProps = {
      resetToken: "token-opaco",
      onDone: jest.fn(),
      onRestart: jest.fn(),
      ...overrides,
    };
    await render(React.createElement(ResetNewPasswordScreen, screenProps));
    return screenProps;
  }

  async function fill(newPassword, confirmation = newPassword) {
    await type("Nova senha", newPassword);
    await type("Confirmar nova senha", confirmation);
  }

  it("mostra os requisitos que faltam enquanto se digita", async () => {
    await renderNewPassword();
    await type("Nova senha", "abc");

    expect(renderer.root.findByType("PasswordRequirements").props.value).toBe("abc");
  });

  it("não submete senha com menos de 8 caracteres", async () => {
    await renderNewPassword();
    await fill("Aa1@aaa");
    await press("Criar nova senha");

    expect(resetPassword).not.toHaveBeenCalled();
  });

  it("não submete acima de 72 bytes e não repete a senha", async () => {
    await renderNewPassword();
    await fill(SEVENTY_FOUR_BYTES);
    await press("Criar nova senha");

    expect(resetPassword).not.toHaveBeenCalled();
    expect(field("Nova senha").props.error).toBe("Sua senha é muito longa.");
    expect(field("Confirmar nova senha").props.error).toBe("Sua senha é muito longa.");
    // O indicador não repete a mensagem que o campo já mostra.
    expect(renderer.root.findByType("PasswordRequirements").props.showTooLong).toBe(false);
  });

  it("não envia a nova senha duas vezes com Enter e toque no mesmo frame", async () => {
    resetPassword.mockResolvedValue({ message: "Senha redefinida com sucesso." });
    await renderNewPassword();
    await fill("NovaSenha@1");

    await act(async () => {
      field("Confirmar nova senha").props.onSubmitEditing();
      button("Criar nova senha").props.onPress();
    });

    expect(resetPassword).toHaveBeenCalledTimes(1);
    expect(modal()).toMatchObject({
      iconName: "confirmed-bold",
      visible: true,
      title: "Senha criada",
    });
  });

  it("envia a senha de exatamente 72 bytes com o resetToken e conclui no login", async () => {
    resetPassword.mockResolvedValue({ message: "Senha redefinida com sucesso." });
    const screenProps = await renderNewPassword();
    await fill(SEVENTY_TWO_BYTES);
    await press("Criar nova senha");

    expect(resetPassword).toHaveBeenCalledWith({
      resetToken: "token-opaco",
      newPassword: SEVENTY_TWO_BYTES,
    });
    expect(modal()).toMatchObject({
      iconName: "confirmed-bold",
      visible: true,
      title: "Senha criada",
    });

    await act(async () => modal().onRequestClose());
    expect(screenProps.onDone).toHaveBeenCalledTimes(1);
  });

  it.each([
    "PASSWORD_RESET_TOKEN_INVALID",
    "PASSWORD_RESET_TOKEN_EXPIRED",
    "PASSWORD_RESET_TOKEN_ALREADY_USED",
  ])("%s não deixa a pessoa presa na nova senha", async (code) => {
    resetPassword.mockRejectedValue(new ApiRequestError("Token.", { status: 400, code }));
    const screenProps = await renderNewPassword();
    await fill("NovaSenha@1");
    await press("Criar nova senha");

    expect(modal().iconName).toBe("error-bold");
    expect(modal().primaryAction.label).toBe("Pedir novo código");
    await act(async () => modal().onRequestClose());
    expect(screenProps.onRestart).toHaveBeenCalledTimes(1);
  });

  it("senha recusada pelo servidor mostra mensagem sem o valor digitado", async () => {
    resetPassword.mockRejectedValue(
      new ApiRequestError("Senha NovaSenha@1 recusada.", {
        status: 400,
        code: "VALIDATION_ERROR",
        details: { field: "newPassword" },
      }),
    );
    await renderNewPassword();
    await fill("NovaSenha@1");
    await press("Criar nova senha");

    const error = field("Nova senha").props.error;
    expect(error).toEqual(expect.any(String));
    expect(error).not.toContain("NovaSenha@1");
    expect(error).not.toContain("recusada");
  });
});
