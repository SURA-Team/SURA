/* global __dirname */
// Guarda do conjunto de ícones (AJUSTE-002): o app usa só o Phosphor Regular, que é o
// do Figma, e cada desenho tem um nome só. O teste lê o código das telas porque um nome
// errado não quebra nada: o ícone só some.
const fs = require("fs");
const path = require("path");
const React = require("react");
const { act, create } = require("react-test-renderer");
const { default: Svg, Path } = require("react-native-svg");
const ts = require("typescript");
const { default: Icon, iconNames } = require("@/components/ui/Icon");
const { PHOSPHOR_NAME_BY_ICON } = require("@/components/ui/Icon/phosphor-regular");

const SRC = path.resolve(__dirname, "../../..");

// Os únicos desenhos fora do Phosphor Regular. Para acrescentar um, é preciso que o
// frame o desenhe assim: ícone novo entra em `phosphor-regular.js`.
const OUTSIDE_PHOSPHOR = {
  "confirmed-bold": "aviso grosso das telas de entrada (AUTH 05)",
  "error-bold": "aviso grosso das telas de entrada (AUTH 05)",
  "offline-bold": "aviso grosso das telas de entrada (AUTH 05)",
  "check-circle-fill": "regra da senha atendida (AUTH 03.3), tarefa concluída e aviso de Vínculos",
  "close-circle-fill": "regra da senha pendente (AUTH 03.3)",
  support: "telas de Ajuda, iguais ao frame",
  attachment: "telas de Ajuda, iguais ao frame",
  security: "telas de Ajuda, iguais ao frame",
  "star-fill": "mensagem favorita, preenchida no Figma",
  "pin-fill": "mensagem fixada, preenchida no Figma",
  bookmark: "ic/bookmark, que o Figma desenha com traço próprio",
  "bookmark-fill": "ic/bookmark-fill, que o Figma desenha com traço próprio",
};

// Quem pode desenhar SVG. A barra de formatação do Chat traz os `ic/…` do CHAT 32.02
// no próprio arquivo.
const DRAWING_FILES = [
  "components/ui/Icon/index.jsx",
  "components/ui/Loading/index.jsx",
  "components/ui/Logo/index.jsx",
  "features/chat/components/FormatToolbar/index.jsx",
];

// O desenho à mão e os pacotes com outros conjuntos de ícones.
const DRAWING_PACKAGES = /["'](react-native-svg|expo-symbols|@expo\/vector-icons)(\/[^"']*)?["']/;

function sourceFiles(directory) {
  return fs.readdirSync(directory, { withFileTypes: true }).flatMap((entry) => {
    const file = path.join(directory, entry.name);
    if (entry.isDirectory()) return entry.name === "__tests__" ? [] : sourceFiles(file);
    return /\.jsx?$/.test(entry.name) ? [file] : [];
  });
}

const relative = (file) => path.relative(SRC, file).replace(/\\/g, "/");

// `icon`, `iconName`, `iconLeft`, `removeIconName`, `emptyIcon`…
const ICON_KEY = /icon(name|left|right)?$/i;
// `TYPE_ICONS`, `ICON_BY_CONVERSATION_TYPE`…
const ICON_MAP = /ICONS$|^ICON_BY_/;
// `notificationIcon`, `iconOf`, `inAppNoticeIconOf`…
const ICON_FUNCTION = /icon(of|name)?$/i;

const textOf = (node) =>
  node && (ts.isIdentifier(node) || ts.isStringLiteralLike(node)) ? node.text : "";

const functionNameOf = (node) =>
  textOf(node.name) || (ts.isVariableDeclaration(node.parent) ? textOf(node.parent.name) : "");

function walk(node, visit) {
  visit(node);
  ts.forEachChild(node, (child) => walk(child, visit));
}

/** Os textos que a expressão pode valer: dos dois lados de `? :`, de `??`, de um mapa… */
function textsOf(node, isMap = false) {
  if (!node) return [];
  if (ts.isStringLiteralLike(node)) return [node];
  if (ts.isJsxExpression(node) || ts.isParenthesizedExpression(node)) {
    return textsOf(node.expression, isMap);
  }
  if (ts.isConditionalExpression(node)) {
    return [...textsOf(node.whenTrue), ...textsOf(node.whenFalse)];
  }
  if (ts.isBinaryExpression(node)) {
    const operator = node.operatorToken.getText();
    if (operator === "&&") return textsOf(node.right);
    return operator === "??" || operator === "||"
      ? [...textsOf(node.left), ...textsOf(node.right)]
      : [];
  }
  if (isMap && ts.isCallExpression(node)) return textsOf(node.arguments[0], true);
  if (isMap && ts.isObjectLiteralExpression(node)) {
    return node.properties.flatMap((property) => textsOf(property.initializer, true));
  }
  return [];
}

/** As funções que recebem o nome do ícone por posição, como `blockedRemovalDialog`. */
function iconArguments(sources) {
  const positions = new Map();
  for (const source of sources) {
    walk(source, (node) => {
      if (!ts.isFunctionLike(node) || !functionNameOf(node)) return;
      const position = node.parameters.findIndex(({ name }) => ICON_KEY.test(textOf(name)));
      if (position >= 0) positions.set(functionNameOf(node), position);
    });
  }
  return positions;
}

function iconTextsOf(node, positions) {
  if (ts.isJsxAttribute(node)) {
    const name = node.name.getText();
    const component = node.parent.parent.tagName.getText();
    const isIcon = ICON_KEY.test(name) || (name === "name" && /Icon$/.test(component));
    return isIcon ? textsOf(node.initializer) : [];
  }
  if (ts.isVariableDeclaration(node) && ICON_MAP.test(textOf(node.name))) {
    return textsOf(node.initializer, true);
  }
  if (
    ts.isPropertyAssignment(node) ||
    ts.isVariableDeclaration(node) ||
    ts.isBindingElement(node) ||
    ts.isParameter(node)
  ) {
    return ICON_KEY.test(textOf(node.propertyName ?? node.name)) ? textsOf(node.initializer) : [];
  }
  if (ts.isFunctionLike(node) && node.body && ICON_FUNCTION.test(functionNameOf(node))) {
    const texts = ts.isBlock(node.body) ? [] : textsOf(node.body);
    walk(node.body, (child) => {
      if (ts.isReturnStatement(child)) texts.push(...textsOf(child.expression));
    });
    return texts;
  }
  if (ts.isCallExpression(node) && positions.has(textOf(node.expression))) {
    return textsOf(node.arguments[positions.get(textOf(node.expression))]);
  }
  // `dialog.iconName === "info"`: com o nome trocado, a comparação nunca mais valeria.
  if (ts.isBinaryExpression(node) && /^[!=]==?$/.test(node.operatorToken.getText())) {
    const left = ts.isPropertyAccessExpression(node.left) ? node.left.name : node.left;
    return ICON_KEY.test(textOf(left)) ? textsOf(node.right) : [];
  }
  return [];
}

/** Todo nome de ícone escrito no código, com o arquivo e a linha. */
function iconUses(sources) {
  const positions = iconArguments(sources);
  const uses = [];
  for (const source of sources) {
    walk(source, (node) => {
      for (const text of iconTextsOf(node, positions)) {
        // Constante de cor de ícone, como `SAVED_ICON`.
        if (text.text.startsWith("#")) continue;
        const { line } = source.getLineAndCharacterOfPosition(text.getStart());
        uses.push({ name: text.text, place: `${relative(source.fileName)}:${line + 1}` });
      }
    });
  }
  return uses;
}

const parse = (file, text) =>
  ts.createSourceFile(file, text, ts.ScriptTarget.Latest, true, ts.ScriptKind.JSX);

function drawingOf(name) {
  let renderer;
  act(() => {
    renderer = create(React.createElement(Icon, { name, color: "#123456" }));
  });
  return {
    paths: renderer.root.findAllByType(Path).map((node) => node.props),
    viewBox: renderer.root.findByType(Svg).props.viewBox,
  };
}

describe("ícones usados no código (AJUSTE-002)", () => {
  const files = sourceFiles(SRC);
  let uses;

  beforeAll(() => {
    const sources = files
      .filter((file) => !/^(components\/ui\/Icon|theme)\//.test(relative(file)))
      .map((file) => parse(file, fs.readFileSync(file, "utf8")));
    uses = iconUses(sources);
  }, 60000);

  it("todo nome usado existe na peça `Icon`", () => {
    const known = new Set(iconNames);
    const unknown = uses.filter(({ name }) => !known.has(name));

    expect(unknown.map(({ name, place }) => `${place} usa "${name}"`)).toEqual([]);
  });

  it("todo nome da peça é usado: o que sai das telas sai dela também", () => {
    const used = new Set(uses.map(({ name }) => name));

    expect(iconNames.filter((name) => !used.has(name))).toEqual([]);
  });

  it("nenhuma tela desenha o próprio ícone nem usa outro conjunto", () => {
    const drawing = files.filter((file) => DRAWING_PACKAGES.test(fs.readFileSync(file, "utf8")));

    expect(drawing.map(relative).sort()).toEqual(DRAWING_FILES);
  });

  it("a leitura do código acha o nome em cada jeito de escrever", () => {
    const code = `
      const ROW_ICONS = Object.freeze({ a: "no-mapa", b: "no-mapa-2" });
      function rowIcon(row) { return ROW_ICONS[row] ?? "no-retorno"; }
      function openDialog(title, icon) { return { iconName: icon }; }
      function Box({ icon = "no-padrao", iconColor = "fora" }) {
        openDialog("fora", "no-argumento");
        if (icon === "na-comparacao") return null;
        return <Card iconLeft={open ? "no-se" : "no-senao"} label="fora">
          <Icon name="no-atributo" /><Input name="fora" />
        </Card>;
      }
      const dialog = { iconName: "na-propriedade", title: "fora" };`;

    expect(iconUses([parse(path.join(SRC, "exemplo.jsx"), code)]).map(({ name }) => name)).toEqual([
      "no-mapa",
      "no-mapa-2",
      "no-retorno",
      "no-padrao",
      "no-argumento",
      "na-comparacao",
      "no-se",
      "no-senao",
      "no-atributo",
      "na-propriedade",
    ]);
  });
});

describe("desenhos da peça `Icon` (AJUSTE-002)", () => {
  it("fora do Phosphor Regular, só os casos já decididos", () => {
    const outside = iconNames.filter((name) => !(name in PHOSPHOR_NAME_BY_ICON));

    expect(outside.sort()).toEqual(Object.keys(OUTSIDE_PHOSPHOR).sort());
  });

  it.each(Object.keys(PHOSPHOR_NAME_BY_ICON))("%s está no formato do Phosphor Regular", (name) => {
    const { paths, viewBox } = drawingOf(name);

    expect(viewBox).toBe("0 0 256 256");
    expect(paths).toHaveLength(1);
    // Um contorno só, pintado, sem traço por cima, com até duas casas, como nos
    // arquivos do Phosphor: caminho exportado de um frame do Figma não passa.
    expect(paths[0]).toMatchObject({ fill: "#123456" });
    expect(paths[0].stroke).toBeUndefined();
    expect(paths[0].d).toMatch(/^M[\dA-Za-z.,-]+$/);
    expect(paths[0].d).not.toMatch(/\.\d{3}/);
  });

  it("cada desenho tem um nome só", () => {
    const namesByDrawing = new Map();
    for (const name of iconNames) {
      const drawing = JSON.stringify(drawingOf(name).paths.map(({ d }) => d));
      namesByDrawing.set(drawing, [...(namesByDrawing.get(drawing) ?? []), name]);
    }

    expect([...namesByDrawing.values()].filter((names) => names.length > 1)).toEqual([]);
  });
});
