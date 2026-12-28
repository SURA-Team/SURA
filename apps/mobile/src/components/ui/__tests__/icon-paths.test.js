// Todo ícone desenha caminhos SVG válidos. Nos testes o SVG não é desenhado,
// então um `d` inválido só quebraria no aparelho ("Unexpected character").
const React = require("react");
const { act, create } = require("react-test-renderer");
const { default: Svg, Path } = require("react-native-svg");
const Icon = require("@/components/ui/Icon").default;
const { iconNames } = require("@/components/ui/Icon");
const {
  PHOSPHOR_NAME_BY_ICON,
  PHOSPHOR_REGULAR_PATHS,
} = require("@/components/ui/Icon/phosphor-regular");
const AccordionItem = require("@/components/ui/AccordionItem").default;
const CheckboxGroup = require("@/components/ui/CheckboxGroup").default;
const { colors } = require("@/theme");

// Comandos e números de um caminho SVG; nada além disso.
const SVG_PATH = /^[Mm][\sMmLlHhVvCcSsQqTtAaZz0-9.,eE+-]*$/;

function render(element) {
  let renderer;
  act(() => {
    renderer = create(element);
  });
  return renderer.root;
}

function pathsOf(name) {
  return render(React.createElement(Icon, { name }))
    .findAllByType(Path)
    .map((node) => node.props.d);
}

function drawingOf(name, color) {
  const root = render(React.createElement(Icon, { name, color }));
  const [path, ...others] = root.findAllByType(Path);
  return { others, path: path.props, viewBox: root.findByType(Svg).props.viewBox };
}

describe("Icon", () => {
  it.each(iconNames)("%s desenha caminhos SVG válidos", (name) => {
    for (const d of pathsOf(name)) {
      expect(d).toMatch(SVG_PATH);
    }
  });
});

describe("desenho do Figma (AJUSTE-002)", () => {
  // Nome no app e o desenho do Phosphor Regular igual ao `ic/…` do Figma.
  it.each([
    ["plus", "plus"],
    ["check", "check"],
    ["building", "buildings"],
    ["users", "users"],
    ["user-plus", "user-plus"],
    ["logout", "sign-out"],
    ["trash", "trash"],
    ["refresh", "arrows-clockwise"],
    ["link", "link"],
    ["folder", "folder"],
    ["home", "house"],
    ["star", "star"],
    ["list", "list-bullets"],
    ["dots-vertical", "dots-three-vertical"],
    ["download", "download-simple"],
    ["arrow-right", "arrow-right"],
    ["sort-down", "arrow-down"],
    ["x-circle", "x-circle"],
    ["camera", "camera"],
    ["megaphone", "megaphone"],
    ["hash", "hash"],
    ["send", "paper-plane-right"],
    ["bell-off", "bell-slash"],
    ["inbox", "tray"],
    ["shield-check", "shield-check"],
    ["lock", "lock-key"],
    ["lock-dot", "lock-key"],
    ["confirmed", "check-circle"],
    ["error", "x-circle"],
    ["alert", "warning"],
    ["offline", "wifi-slash"],
  ])("%s usa o desenho %s, na cor pedida", (name, drawing) => {
    const { others, path, viewBox } = drawingOf(name, "#123456");

    expect(viewBox).toBe("0 0 256 256");
    expect(others).toHaveLength(0);
    expect(path.d).toBe(PHOSPHOR_REGULAR_PATHS[drawing]);
    expect(path.fill).toBe("#123456");
    expect(path.stroke).toBeUndefined();
  });

  it("cada nome do mapa tem o desenho", () => {
    for (const drawing of Object.values(PHOSPHOR_NAME_BY_ICON)) {
      expect(PHOSPHOR_REGULAR_PATHS[drawing]).toEqual(expect.stringMatching(/^M/));
    }
  });

  it("sem cor pedida, o aviso tem a cor dele, e os outros ícones, a padrão", () => {
    expect(drawingOf("confirmed").path.fill).toBe("#3DA755");
    expect(drawingOf("error").path.fill).toBe("#D93E39");
    expect(drawingOf("alert").path.fill).toBe("#E89B00");
    expect(drawingOf("offline").path.fill).toBe("#EE443F");
    expect(drawingOf("plus").path.fill).toBe(colors.icon.default);
  });

  it.each([
    ["confirmed-bold", "#3DA755"],
    ["error-bold", "#D93E39"],
    ["offline-bold", "#EE443F"],
  ])("%s, da entrada, mantém o traço grosso e a cor própria", (name, fill) => {
    const { path, viewBox } = drawingOf(name, "#123456");

    expect(viewBox).toBe("0 0 64 64");
    expect(path.fill).toBe(fill);
  });

  it("as setas da Ajuda abrem com ⌄ e fecham com ⌃", () => {
    const icons = (initiallyOpen) =>
      render(React.createElement(AccordionItem, { answer: "a", initiallyOpen, question: "p" }))
        .findAllByType(Icon)
        .map((icon) => icon.props.name);

    expect(icons(false)).toEqual(["chevron-down"]);
    expect(icons(true)).toEqual(["chevron-up"]);
  });

  it("a caixa marcada tem o sinal de 16, como nos frames", () => {
    const root = render(
      React.createElement(CheckboxGroup, {
        label: "Tipo",
        onToggle: () => {},
        options: [{ label: "Hotéis", value: "hotel" }],
        values: ["hotel"],
      }),
    );

    expect(root.findByType(Icon).props).toMatchObject({ name: "check", size: 16 });
  });
});
