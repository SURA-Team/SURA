// Todo ícone desenha caminhos SVG válidos. Nos testes o SVG não é desenhado,
// então um `d` inválido só quebraria no aparelho ("Unexpected character").
const React = require("react");
const { act, create } = require("react-test-renderer");
const { default: Svg, Path } = require("react-native-svg");
const Icon = require("@/components/ui/Icon").default;
const { iconNames } = require("@/components/ui/Icon");
const { PHOSPHOR_REGULAR_PATHS } = require("@/components/ui/Icon/phosphor-regular");
const AccordionItem = require("@/components/ui/AccordionItem").default;
const AppModal = require("@/components/ui/AppModal").default;
const CheckboxGroup = require("@/components/ui/CheckboxGroup").default;
const SearchField = require("@/components/ui/SearchField").default;
const { SEARCH_FIELD_APPEARANCES } = require("@/components/ui/SearchField");
const { colors } = require("@/theme");

// O campo de busca usa a área segura pelo teclado.
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));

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
  // Nome no app, que é o do `ic/…` do Figma, e o desenho do Phosphor Regular.
  it.each([
    ["alert-triangle", "warning"],
    ["arrow-down", "arrow-down"],
    ["arrow-right", "arrow-right"],
    ["bell-off", "bell-slash"],
    ["building", "buildings"],
    ["camera", "camera"],
    ["check", "check"],
    ["check-circle", "check-circle"],
    ["chevron-down", "caret-down"],
    ["chevron-up", "caret-up"],
    ["clock", "clock"],
    ["copy", "copy"],
    ["dots-vertical", "dots-three-vertical"],
    ["download", "download-simple"],
    ["eye-off", "eye-slash"],
    ["file-text", "file-text"],
    ["folder", "folder"],
    ["hash", "hash"],
    ["home", "house"],
    ["inbox", "tray"],
    ["link", "link"],
    ["list", "list-bullets"],
    ["lock", "lock-key"],
    ["logout", "sign-out"],
    ["megaphone", "megaphone"],
    ["message-plus", "note-pencil"],
    ["pencil", "pencil-simple"],
    ["plus", "plus"],
    ["refresh", "arrows-clockwise"],
    ["search", "magnifying-glass"],
    ["send", "paper-plane-right"],
    ["shield", "shield-check"],
    ["star", "star"],
    ["task", "check-square"],
    ["thread", "chat-circle"],
    ["trash", "trash"],
    ["tree-structure", "tree-structure"],
    ["user", "user"],
    ["user-plus", "user-plus"],
    ["users", "users"],
    ["wifi-off", "wifi-slash"],
    ["x", "x"],
    ["x-circle", "x-circle"],
  ])("%s usa o desenho %s, na cor pedida", (name, drawing) => {
    const { others, path, viewBox } = drawingOf(name, "#123456");

    expect(viewBox).toBe("0 0 256 256");
    expect(others).toHaveLength(0);
    expect(path.d).toBe(PHOSPHOR_REGULAR_PATHS[drawing]);
    expect(path.fill).toBe("#123456");
    expect(path.stroke).toBeUndefined();
  });

  it("sem cor pedida, usa a cor padrão dos ícones, também nos avisos", () => {
    for (const name of ["plus", "check-circle", "x-circle", "alert-triangle", "wifi-off"]) {
      expect(drawingOf(name).path.fill).toBe(colors.icon.default);
    }
  });

  it("sem cor pedida, a janela de aviso colore o ícone; com cor, respeita a pedida", () => {
    const colorOf = (iconName, iconColor) =>
      render(
        React.createElement(AppModal, { iconColor, iconName, title: "Aviso", visible: true }),
      ).findByType(Icon).props.color;

    expect(colorOf("check-circle")).toBe("#3DA755");
    expect(colorOf("x-circle")).toBe("#D93E39");
    expect(colorOf("alert-triangle")).toBe("#E89B00");
    expect(colorOf("wifi-off")).toBe("#EE443F");
    expect(colorOf("check-circle", "#123456")).toBe("#123456");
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

  it("o \"x\" que limpa a busca é o do círculo vazado, em todas as aparências", () => {
    for (const appearance of Object.values(SEARCH_FIELD_APPEARANCES)) {
      const icons = render(
        React.createElement(SearchField, { appearance, onClear: () => {}, value: "ana" }),
      ).findAllByType(Icon);

      expect(icons.map((icon) => icon.props.name)).toEqual(["search", "x-circle"]);
      expect(icons[1].props).toMatchObject({ color: colors.palette.grey[400], size: 20 });
    }
  });
});
