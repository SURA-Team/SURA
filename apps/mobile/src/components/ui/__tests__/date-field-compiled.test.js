/* global __dirname */
// O botão do calendário com o React Compiler, como no aplicativo (AJUSTE-031). O Jest não
// o aplica: sem compilar aqui, a leitura de `calendar.date` com a folha fechada, que o
// compilador adianta para a montagem, só quebra no aparelho.
jest.setTimeout(20000);

jest.mock("@react-native-community/datetimepicker", () => ({
  __esModule: true,
  default: "DateTimePicker",
  DateTimePickerAndroid: { open: jest.fn() },
}));

const path = require("path");
const { transformFileSync } = require("@babel/core");
const React = require("react");
const { Platform } = require("react-native");
const { act, create } = require("react-test-renderer");
const { DateTimePickerAndroid } = require("@react-native-community/datetimepicker");

const APP_ROOT = path.resolve(__dirname, "../../../..");
const BUTTON = path.join(APP_ROOT, "src/components/ui/DateField/CalendarButton/index.jsx");
const CALENDAR = "Abrir o calendário: Data de admissão";

/** Código do botão com o preset do aplicativo e o React Compiler ligado. */
function compileButton() {
  return transformFileSync(BUTTON, {
    cwd: APP_ROOT,
    caller: { name: "metro", platform: "android", supportsReactCompiler: true },
  }).code;
}

function loadButton(code) {
  const module = { exports: {} };
  const requireFromButton = (id) =>
    require(id.startsWith(".") ? path.resolve(path.dirname(BUTTON), id) : id);
  new Function("require", "module", "exports", code)(requireFromButton, module, module.exports);
  return module.exports.default;
}

let renderer;
let onPick;
let compiledCode;
let CalendarButton;

const calendars = () => renderer.root.findAllByType("DateTimePicker");
const press = (label) =>
  act(() =>
    renderer.root
      .findAll(
        (node) =>
          typeof node.props.onPress === "function" &&
          (node.props.accessibilityLabel === label || node.props.label === label),
      )[0]
      .props.onPress(),
  );

// Fora do teste: a frio, compilar e carregar o botão passa do limite dele.
beforeAll(() => {
  compiledCode = compileButton();
  CalendarButton = loadButton(compiledCode);
}, 120000);

beforeEach(() => {
  onPick = jest.fn();
  DateTimePickerAndroid.open.mockClear();
});

afterEach(() => {
  act(() => renderer?.unmount());
  jest.restoreAllMocks();
});

function render() {
  act(() => {
    renderer = create(
      React.createElement(CalendarButton, {
        accessibilityLabel: CALENDAR,
        onPick,
        value: "14/10/2026",
      }),
    );
  });
}

describe("botão do calendário com o React Compiler", () => {
  // Sem isto, os outros passariam mesmo com o compilador desligado.
  it("compila o botão com o React Compiler", () => {
    expect(compiledCode).toContain("react/compiler-runtime");
  });

  it("no iPhone, aparece com a folha fechada e leva a data escolhida para o campo", () => {
    render();
    expect(calendars()).toHaveLength(0);

    press(CALENDAR);
    expect(calendars()[0].props.value).toEqual(new Date(2026, 9, 14));

    act(() => calendars()[0].props.onValueChange({}, new Date(2026, 2, 5)));
    press("Escolher");
    expect(onPick.mock.calls).toEqual([["05/03/2026"]]);
    expect(calendars()).toHaveLength(0);
  });

  it("no Android, aparece e abre a janela do sistema", () => {
    jest.replaceProperty(Platform, "OS", "android");
    render();

    press(CALENDAR);
    expect(calendars()).toHaveLength(0);
    act(() => DateTimePickerAndroid.open.mock.calls[0][0].onValueChange({}, new Date(2026, 0, 9)));
    expect(onPick.mock.calls).toEqual([["09/01/2026"]]);
  });
});
