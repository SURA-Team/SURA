jest.mock("@/components/ui/Icon", () => "Icon");
jest.mock("@/components/ui/Button", () => {
  const actual = jest.requireActual("@/components/ui/Button");
  return { ...actual, __esModule: true, default: "Button" };
});

const React = require("react");
const { Text, TouchableOpacity } = require("react-native");
const { act, create } = require("react-test-renderer");
const HelpScreen = require("@/features/auth/components/HelpScreen").default;

// AJUSTE-012: a ajuda explica a recuperação por código de 6 dígitos (ADR-014).

let renderer;

function texts() {
  return renderer.root.findAllByType(Text).map((node) => node.props.children);
}

async function toggle(question) {
  const header = renderer.root
    .findAllByType(TouchableOpacity)
    .find((node) => node.findAllByType(Text).some((text) => text.props.children === question));
  await act(async () => header.props.onPress());
}

beforeEach(async () => {
  await act(async () => {
    renderer = create(
      React.createElement(HelpScreen, { onForgotPassword: jest.fn(), onContactSupport: jest.fn() }),
    );
  });
});

afterEach(() => {
  act(() => renderer?.unmount());
});

it("explica como criar uma nova senha pelo código enviado por e-mail", () => {
  expect(texts()).toContain("Como crio uma nova senha?");
  expect(texts()).toContain(
    "Na tela de entrada, toque em “Esqueci minha senha”. Informe seu e-mail e digite o código de 6 dígitos que enviarmos.",
  );
});

it("orienta quem não recebeu o código", async () => {
  await toggle("Não recebi o código. O que faço?");

  expect(texts()).toContain(
    "Confira a caixa de spam e se o e-mail está certo. Depois, peça um novo código.",
  );
});

it("não fala mais em telefone nem em link em nenhuma resposta", async () => {
  const closed = renderer.root
    .findAllByType(TouchableOpacity)
    .filter((node) => node.props.accessibilityState?.expanded === false);
  for (const header of closed) await act(async () => header.props.onPress());

  expect(texts().join(" ")).not.toMatch(/telefone|\blink\b/i);
});
