// Todo ícone desenha caminhos SVG válidos. Nos testes o SVG não é desenhado,
// então um `d` inválido só quebraria no aparelho ("Unexpected character").
const React = require("react");
const { act, create } = require("react-test-renderer");
const { Path } = require("react-native-svg");
const Icon = require("@/components/ui/Icon").default;
const { iconNames } = require("@/components/ui/Icon");

// Comandos e números de um caminho SVG; nada além disso.
const SVG_PATH = /^[Mm][\sMmLlHhVvCcSsQqTtAaZz0-9.,eE+-]*$/;

function pathsOf(name) {
  let renderer;
  act(() => {
    renderer = create(React.createElement(Icon, { name }));
  });
  return renderer.root.findAllByType(Path).map((node) => node.props.d);
}

describe("Icon", () => {
  it.each(iconNames)("%s desenha caminhos SVG válidos", (name) => {
    for (const d of pathsOf(name)) {
      expect(d).toMatch(SVG_PATH);
    }
  });
});
