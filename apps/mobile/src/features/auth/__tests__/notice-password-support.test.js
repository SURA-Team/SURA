// Login depois que a sessão termina, olho da senha, lista de regras e suporte
// (AJUSTE-013 e AJUSTE-032; frames AUTH 02, 03.3, 04.2 e 06.3).
jest.mock("@/hooks/useKeyboardAwareInput", () => (_ref, onFocus) => onFocus);
jest.mock("@/components/ui/LoadingOverlay", () => "LoadingOverlay");

const React = require("react");
const { StyleSheet, Text, TextInput } = require("react-native");
const { act, create } = require("react-test-renderer");
const Icon = require("@/components/ui/Icon").default;
const ContactSupportScreen = require("@/features/auth/components/ContactSupportScreen").default;
const LoginScreen = require("@/features/auth/components/LoginScreen").default;
const NewPasswordFields = require("@/features/auth/components/NewPasswordFields").default;

let renderer;

async function render(Component, props = {}) {
  await act(async () => {
    renderer = create(React.createElement(Component, props));
  });
}

const flat = (node) => StyleSheet.flatten(node.props.style) ?? {};
const contentOf = (node) => [].concat(node.props.children).join("");
const texts = () => renderer.root.findAllByType(Text);
const text = (content) => texts().find((node) => contentOf(node) === content);
const icons = (name) => renderer.root.findAllByType(Icon).filter((node) => node.props.name === name);
/** O primeiro elemento nativo acima do nó, que é a caixa em que ele está. */
function boxOf(node) {
  let parent = node.parent;
  while (typeof parent.type !== "string") parent = parent.parent;
  return parent;
}
const eyeButton = (label) =>
  renderer.root.findAll(
    (node) => node.props.accessibilityLabel === label && typeof node.type === "string",
  )[0];

afterEach(() => {
  act(() => renderer?.unmount());
});

describe("login depois que a sessão termina (AUTH 06.3)", () => {
  it("é o login de sempre: quem orienta é o texto abaixo do título, sem caixa de aviso", async () => {
    await render(LoginScreen);

    expect(texts().map(contentOf).slice(0, 3)).toEqual([
      "Seu espaço na Rede Andrade",
      "Que bom ter você aqui",
      "Use seu e-mail e sua senha para continuar.",
    ]);
    expect(texts().some((node) => node.props.accessibilityRole === "alert")).toBe(false);
  });
});

describe("olho da senha", () => {
  it("fica cortado com a senha escondida e aberto com ela à mostra", async () => {
    await render(LoginScreen);
    const password = () =>
      renderer.root.findAllByType(TextInput).find((node) => node.props.placeholder === "Digite sua senha");

    expect(password().props.secureTextEntry).toBe(true);
    expect(icons("eye-off")).toHaveLength(1);
    expect(flat(eyeButton("Mostrar senha")).width).toBe(44);

    const [button] = renderer.root.findAll(
      (node) => node.props.accessibilityLabel === "Mostrar senha" && node.props.onPress,
    );
    await act(async () => button.props.onPress());

    expect(password().props.secureTextEntry).toBe(false);
    expect(icons("eye")).toHaveLength(1);
    expect(icons("eye-off")).toHaveLength(0);
    expect(eyeButton("Ocultar senha")).toBeDefined();
    expect(eyeButton("Mostrar senha")).toBeUndefined();
  });

  it("tem 26 no login e 24 na nova senha, como nos frames", async () => {
    await render(LoginScreen);
    expect(icons("eye-off")[0].props.size).toBe(26);

    act(() => renderer.unmount());
    await render(NewPasswordFields, { newPassword: "", confirmation: "", errors: {} });
    expect(icons("eye-off").map((node) => node.props.size)).toEqual([24, 24]);
  });
});

describe("regras da senha (AUTH 03.3)", () => {
  it("têm letra 13, ícone maior e mais espaço, e continuam cinco (ADR-006)", async () => {
    await render(NewPasswordFields, { newPassword: "segredo", confirmation: "", errors: {} });
    const rules = [
      "8 caracteres ou mais",
      "Uma letra maiúscula",
      "Uma letra minúscula",
      "Um número",
      "Um símbolo",
    ];

    for (const rule of rules) {
      expect(flat(text(rule))).toMatchObject({ fontSize: 13, lineHeight: 18 });
    }
    const item = boxOf(text(rules[0]));
    expect(flat(item).gap).toBe(10);
    expect(flat(boxOf(item)).gap).toBe(12);

    const marks = [...icons("check-circle-fill"), ...icons("close-circle-fill")];
    expect(marks.map((node) => node.props.size)).toEqual([22, 22, 22, 22, 22]);
    expect(icons("check-circle-fill")[0].props.color).toBe("#20B486");
    expect(flat(text("Força da senha")).fontSize).toBe(14);
  });
});

describe("falar com o suporte (AUTH 04.2)", () => {
  it("o relógio fica num quadrado lilás", async () => {
    await render(ContactSupportScreen);

    expect(flat(boxOf(icons("clock")[0]))).toMatchObject({
      width: 36,
      height: 36,
      borderRadius: 11,
      backgroundColor: "#DEDDFE",
    });
  });

  it("a borda tracejada do anexo tem a cor do frame", async () => {
    await render(ContactSupportScreen);
    const [attachment] = renderer.root.findAll(
      (node) => typeof node.type === "string" && flat(node).borderStyle === "dashed",
    );

    expect(flat(attachment)).toMatchObject({ borderColor: "#DEDDFE", minHeight: 84 });
    expect(icons("attachment")[0].props.size).toBe(48);
  });
});
