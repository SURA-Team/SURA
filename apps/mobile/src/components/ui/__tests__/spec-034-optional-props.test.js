// Acréscimos opcionais da SPEC-034 em componentes do Design System, sem mudar
// o padrão das outras telas: o contador do `TextField` (CHAT 34.13 e 34.19), o
// botão à direita do título do `ScreenHeader` (CHAT 22.01, T053), o círculo de
// fundo do ícone do `AppModal` (CHAT 34.04, DEC-078 q7) e os ícones novos
// (`bookmark` e `pencil`, do Figma).
const React = require("react");
const { act, create } = require("react-test-renderer");
const { Pressable, Text } = require("react-native");
const { Path } = require("react-native-svg");
const AppModal = require("@/components/ui/AppModal").default;
const FieldError = require("@/components/ui/FieldError").default;
const Icon = require("@/components/ui/Icon").default;
const { iconNames } = require("@/components/ui/Icon");
const ScreenHeader = require("@/components/ui/ScreenHeader").default;
const TextField = require("@/components/ui/TextField").default;

function render(element) {
  let renderer;
  act(() => {
    renderer = create(element);
  });
  return renderer;
}

const textsOf = (renderer) => renderer.root.findAllByType(Text).map((node) => node.props.children);

describe("TextField com contador", () => {
  it("sem counter, a linha abaixo do campo fica como antes", () => {
    const renderer = render(React.createElement(TextField, { label: "NOME", value: "", error: "Erro" }));

    expect(textsOf(renderer)).toEqual(["NOME", "Erro"]);
  });

  it("com counter, mostra o contador à direita do erro", () => {
    const renderer = render(
      React.createElement(TextField, { label: "NOME", value: "Contatos úteis", error: "Repetido", counter: "14/40" }),
    );

    expect(textsOf(renderer)).toEqual(["NOME", "Repetido", "14/40"]);
    expect(renderer.root.findAllByType(FieldError)).toHaveLength(1);
  });

  it("com counter e sem erro, mostra só o contador", () => {
    const renderer = render(React.createElement(TextField, { label: "NOME", value: "", counter: "0/40" }));

    expect(textsOf(renderer)).toEqual(["NOME", "0/40"]);
  });
});

describe("ScreenHeader com ação", () => {
  it("sem action, título e subtítulo como antes", () => {
    const renderer = render(React.createElement(ScreenHeader, { title: "Chat", subtitle: "Sub" }));

    expect(textsOf(renderer)).toEqual(["Chat", "Sub"]);
    expect(renderer.root.findAll((node) => node.props.style?.flexDirection === "row")).toHaveLength(0);
  });

  it("com action, o botão fica na linha do título, antes do subtítulo", () => {
    const action = React.createElement(Pressable, { accessibilityLabel: "Ação", onPress: jest.fn() });
    const renderer = render(React.createElement(ScreenHeader, { title: "Chat", subtitle: "Sub", action }));

    const [row] = renderer.root.findAll(
      (node) => node.type === "View" && node.props.style?.flexDirection === "row" && node.props.style?.justifyContent === "space-between",
    );
    expect(row.findAll((node) => node.props.accessibilityLabel === "Ação").length).toBeGreaterThan(0);
    expect(row.findAllByType(Text).map((node) => node.props.children)).toEqual(["Chat"]);
    expect(textsOf(renderer)).toEqual(["Chat", "Sub"]);
  });
});

describe("AppModal com círculo atrás do ícone", () => {
  it("sem iconBackgroundColor, o ícone fica sem círculo; com ele, no círculo de 64", () => {
    const base = { visible: true, iconName: "alert-triangle", iconSize: 32, title: "Já há 3 mensagens fixadas" };
    const plain = render(React.createElement(AppModal, base));
    expect(plain.root.findAll((node) => node.props.testID === "app-modal-icon-circle")).toHaveLength(0);

    const circled = render(React.createElement(AppModal, { ...base, iconBackgroundColor: "#FFF7E6" }));
    const [circle] = circled.root.findAll((node) => node.props.testID === "app-modal-icon-circle" && node.type === "View");
    expect(circle.props.style).toEqual(
      expect.arrayContaining([expect.objectContaining({ width: 64, height: 64, borderRadius: 32 }), { backgroundColor: "#FFF7E6" }]),
    );
    expect(circle.findByType(Icon).props.name).toBe("alert-triangle");
  });
});

describe("ícones novos", () => {
  // Só comandos de caminho do SVG e números: nada de atributo colado no `d`.
  const SVG_PATH = /^[MmLlHhVvCcSsQqTtAaZz0-9.,\s-]+$/;

  it.each([
    ["bookmark", 24],
    ["pencil", 20],
  ])("%s existe e tem um caminho SVG válido", (name, size) => {
    expect(iconNames).toContain(name);
    const renderer = render(React.createElement(Icon, { name, size, color: "#131927" }));
    const paths = renderer.root.findAllByType(Path);

    expect(paths.length).toBeGreaterThan(0);
    for (const path of paths) expect(path.props.d).toMatch(SVG_PATH);
  });

  it("bookmark é o contorno do ic/bookmark do Figma", () => {
    const renderer = render(React.createElement(Icon, { name: "bookmark", color: "#131927" }));
    const path = renderer.root.findByType(Path);

    expect(path.props).toMatchObject({ d: "M6 3H18V21L12 16.5L6 21V3Z", stroke: "#131927", strokeWidth: 1.5 });
  });
});
