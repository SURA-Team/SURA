jest.mock("@/features/auth/components/AuthScreenHeader", () => "AuthScreenHeader");
jest.mock("@/features/auth/components/FormField", () => "FormField");
jest.mock("@/components/ui/Button", () => {
  const Button = "Button";
  return { __esModule: true, default: Button, BUTTON_SIZES: {}, BUTTON_STYLES: {} };
});
jest.mock("@/components/ui/LoadingOverlay", () => "LoadingOverlay");

const React = require("react");
const { act, create } = require("react-test-renderer");
const LoginScreen = require("@/features/auth/components/LoginScreen").default;
const PasswordRequirements =
  require("@/features/auth/components/PasswordRequirements").default;
const {
  PASSWORD_TOO_LONG_MESSAGE,
  getMissingPasswordRequirements,
  getUtf8ByteLength,
  isPasswordTooLong,
  validateLoginPassword,
  validateNewPassword,
} = require("@/features/auth/password-policy");

// "é" ocupa 2 bytes em UTF-8; "😀", 4.
const ASCII_72 = "Aa1!" + "x".repeat(68);
const MULTIBYTE_72 = "é".repeat(36);
const MULTIBYTE_73 = "é".repeat(36) + "a";
const EMOJI_72 = "😀".repeat(18);
const EMOJI_76 = "😀".repeat(19);

describe("getUtf8ByteLength", () => {
  it("conta bytes, e não caracteres", () => {
    expect(getUtf8ByteLength("abc")).toBe(3);
    expect(getUtf8ByteLength("é")).toBe(2);
    expect(getUtf8ByteLength("€")).toBe(3);
    expect(getUtf8ByteLength("😀")).toBe(4);
    expect(getUtf8ByteLength("")).toBe(0);
  });

  it("coincide com o TextEncoder", () => {
    for (const value of [ASCII_72, MULTIBYTE_73, EMOJI_76, "Senha€😀ç"]) {
      expect(getUtf8ByteLength(value)).toBe(new TextEncoder().encode(value).length);
    }
  });
});

describe("limite de 72 bytes", () => {
  it("aceita exatamente 72 bytes, com caracteres de um ou mais bytes", () => {
    expect(isPasswordTooLong(ASCII_72)).toBe(false);
    expect(isPasswordTooLong(MULTIBYTE_72)).toBe(false);
    expect(isPasswordTooLong(EMOJI_72)).toBe(false);
  });

  it("recusa mais de 72 bytes, mesmo com menos de 72 caracteres", () => {
    expect(isPasswordTooLong(ASCII_72 + "x")).toBe(true);
    expect(MULTIBYTE_73.length).toBeLessThan(72);
    expect(isPasswordTooLong(MULTIBYTE_73)).toBe(true);
    expect(isPasswordTooLong(EMOJI_76)).toBe(true);
  });

  it("no login, valida só o tamanho, sem reavaliar a composição", () => {
    expect(validateLoginPassword("123456")).toBeNull();
    expect(validateLoginPassword(MULTIBYTE_73)).toBe(PASSWORD_TOO_LONG_MESSAGE);
  });
});

describe("composição da nova senha", () => {
  it("lista todas as regras ausentes, na ordem das mensagens", () => {
    expect(getMissingPasswordRequirements("").map((item) => item.message)).toEqual([
      "Use 8 caracteres ou mais.",
      "Inclua uma letra maiúscula.",
      "Inclua uma letra minúscula.",
      "Inclua um número.",
      "Inclua um símbolo.",
    ]);
  });

  it("indica cada classe que falta", () => {
    const ids = (value) => getMissingPasswordRequirements(value).map((item) => item.id);

    expect(ids("abcdefg1!")).toEqual(["uppercase"]);
    expect(ids("ABCDEFG1!")).toEqual(["lowercase"]);
    expect(ids("Abcdefgh!")).toEqual(["number"]);
    expect(ids("Abcdefgh1")).toEqual(["symbol"]);
  });

  it("não conta frações nem algarismos romanos como número", () => {
    const ids = (value) => getMissingPasswordRequirements(value).map((item) => item.id);

    expect(ids("Abcdefg!½")).toEqual(["number"]);
    expect(ids("Abcdefg!Ⅳ")).toEqual(["number"]);
    expect(ids("Abcdefg!٣")).toEqual([]);
  });

  it("recusa menos de 8 caracteres", () => {
    const result = validateNewPassword("Ab1!xyz");

    expect(result.canSubmit).toBe(false);
    expect(result.missingRequirements.map((item) => item.id)).toEqual(["minLength"]);
  });

  it("permite enviar com 72 bytes quando atende às quatro classes", () => {
    expect(validateNewPassword(ASCII_72)).toEqual({
      tooLong: false,
      missingRequirements: [],
      canSubmit: true,
    });
  });

  it("impede o envio acima de 72 bytes mesmo com a composição atendida", () => {
    const result = validateNewPassword(ASCII_72 + "x");

    expect(result.tooLong).toBe(true);
    expect(result.canSubmit).toBe(false);
  });
});

describe("PasswordRequirements", () => {
  function renderRequirements(value, props = {}) {
    let renderer;
    act(() => {
      renderer = create(React.createElement(PasswordRequirements, { value, ...props }));
    });
    const texts = renderer.root
      .findAll(
        (node) => typeof node.type === "string" && typeof node.props.children === "string",
      )
      .map((node) => node.props.children);
    // Cada item da lista, pelo rótulo acessível: o rótulo quando atendido, a
    // mensagem da regra quando pendente.
    const items = renderer.root
      .findAll((node) => typeof node.type === "string" && node.props.accessible)
      .map((node) => node.props.accessibilityLabel);
    return { texts, items };
  }

  it("marca as classes que faltam, sem repetir a senha", () => {
    const { texts, items } = renderRequirements("segredo");

    expect(texts).toContain("Sua senha precisa ter:");
    expect(items).toEqual([
      "Use 8 caracteres ou mais.",
      "Inclua uma letra maiúscula.",
      "Uma letra minúscula: atendido",
      "Inclua um número.",
      "Inclua um símbolo.",
    ]);
    expect(texts.join(" ")).not.toContain("segredo");
  });

  it("mostra a força da senha", () => {
    expect(renderRequirements("").texts).not.toContain("Fraca");
    expect(renderRequirements("segredo").texts).toContain("Fraca");
    expect(renderRequirements("Segredo1").texts).toContain("Média");
    expect(renderRequirements(ASCII_72).texts).toContain("Forte");
  });

  it("marca tudo como atendido quando a senha atende à política", () => {
    expect(renderRequirements(ASCII_72).items.every((item) => item.endsWith(": atendido"))).toBe(
      true,
    );
    expect(renderRequirements(ASCII_72).texts).not.toContain(PASSWORD_TOO_LONG_MESSAGE);
  });

  it("informa o excesso de tamanho", () => {
    expect(renderRequirements(ASCII_72 + "x").texts).toContain(PASSWORD_TOO_LONG_MESSAGE);
  });

  it("não repete o excesso de tamanho que o campo já mostra", () => {
    expect(
      renderRequirements(ASCII_72 + "x", { showTooLong: false }).texts,
    ).not.toContain(PASSWORD_TOO_LONG_MESSAGE);
  });
});

describe("LoginScreen", () => {
  async function renderLogin() {
    const onSubmit = jest.fn(async () => ({}));
    let renderer;
    await act(async () => {
      renderer = create(React.createElement(LoginScreen, { onSubmit }));
    });
    const field = (label) =>
      renderer.root.find((node) => node.type === "FormField" && node.props.label === label);

    async function submit(password) {
      await act(async () => field("E-mail").props.onChangeText("admin@sura.test"));
      await act(async () => field("Senha").props.onChangeText(password));
      await act(async () => renderer.root.findByType("Button").props.onPress());
    }

    return { field, onSubmit, submit };
  }

  it("envia uma entrada com exatamente 72 bytes", async () => {
    const { onSubmit, submit } = await renderLogin();

    await submit(MULTIBYTE_72);

    expect(onSubmit).toHaveBeenCalledWith({
      email: "admin@sura.test",
      password: MULTIBYTE_72,
    });
  });

  it("não envia mais de 72 bytes e informa o limite sem repetir a senha", async () => {
    const { field, onSubmit, submit } = await renderLogin();

    await submit(MULTIBYTE_73);

    expect(onSubmit).not.toHaveBeenCalled();
    expect(field("Senha").props.error).toBe(PASSWORD_TOO_LONG_MESSAGE);
    // A entrada não é truncada.
    expect(field("Senha").props.value).toBe(MULTIBYTE_73);
  });

  it("não reavalia a composição de uma senha existente", async () => {
    const { onSubmit, submit } = await renderLogin();

    await submit("123456");

    expect(onSubmit).toHaveBeenCalled();
  });
});
