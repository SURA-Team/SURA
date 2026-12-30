// Campo de data com o calendário do celular (AJUSTE-031): o ícone abre o calendário
// no Android e no iPhone, e digitar continua valendo. Na web, só se digita.
jest.mock("@react-native-community/datetimepicker", () => ({
  __esModule: true,
  default: "DateTimePicker",
  DateTimePickerAndroid: { open: jest.fn() },
}));

const React = require("react");
const { Platform, StyleSheet, Text, TextInput } = require("react-native");
const { act, create } = require("react-test-renderer");
const { DateTimePickerAndroid } = require("@react-native-community/datetimepicker");
const DateField = require("@/components/ui/DateField").default;
const { CALENDAR_SIDES } = require("@/components/ui/DateField");
const CalendarButton = require("@/components/ui/DateField/CalendarButton").default;
const WebCalendarButton = require("@/components/ui/DateField/CalendarButton/index.web").default;
const {
  formatDateText,
  initialCalendarDate,
  parseDateText,
} = require("@/components/ui/DateField/calendar-dates");
const Icon = require("@/components/ui/Icon").default;
const { colors } = require("@/theme");

const CALENDAR = "Abrir o calendário: Data de admissão";
const LIMITS = { minimumDate: new Date(2000, 0, 1), maximumDate: new Date(2026, 9, 20) };

let renderer;
let onChangeText;

function render(props = {}, Component = DateField) {
  act(() => {
    renderer = create(
      React.createElement(Component, {
        label: "Data de admissão",
        onChangeText,
        value: "14/10/2026",
        ...props,
      }),
    );
  });
}

const flat = (node) => StyleSheet.flatten(node.props.style);
const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);
const input = () => renderer.root.findByType(TextInput);
const calendars = () => renderer.root.findAllByType("DateTimePicker");
const pressables = (label) =>
  renderer.root.findAll(
    (node) =>
      typeof node.props.onPress === "function" &&
      (node.props.accessibilityLabel === label || node.props.label === label),
  );
const press = (label) => act(() => pressables(label)[0].props.onPress());
const choose = (date) => act(() => calendars()[0].props.onValueChange({}, date));
const button = () =>
  renderer.root.find(
    (node) => typeof node.type === "string" && node.props.accessibilityLabel === CALENDAR,
  );

beforeEach(() => {
  onChangeText = jest.fn();
  DateTimePickerAndroid.open.mockClear();
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = undefined;
  jest.restoreAllMocks();
});

describe("campo", () => {
  it("o ícone é um botão que abre o calendário para o leitor de tela", () => {
    render();

    expect(button().props.accessibilityRole).toBe("button");
    expect(button().findByType(Icon).props).toMatchObject({
      color: colors.palette.grey[500],
      name: "calendar",
      size: 20,
    });
    expect(flat(button())).toMatchObject({ width: 44, top: 0, bottom: 0 });
    expect(flat(input()).height).toBe(51);
  });

  it("digitar continua valendo", () => {
    render({ value: "" });

    expect(input().props).toMatchObject({
      accessibilityLabel: "Data de admissão",
      keyboardType: "number-pad",
      maxLength: 10,
      placeholder: "dd/mm/aaaa",
    });
    act(() => input().props.onChangeText("14102026"));
    expect(onChangeText).toHaveBeenCalledWith("14102026");
  });

  it("o ícone fica à direita ou à esquerda, com o texto afastado dele", () => {
    render();
    expect(flat(button())).toMatchObject({ right: 0, paddingRight: 15 });
    expect(flat(input()).paddingRight).toBe(42);
    act(() => renderer.unmount());

    render({ calendarSide: CALENDAR_SIDES.LEFT });
    expect(flat(button())).toMatchObject({ left: 0, paddingLeft: 15 });
    expect(flat(input()).paddingLeft).toBe(42);
  });

  it("inválido tem a borda vermelha de 2 e avisa o leitor de tela", () => {
    render({ invalid: true });

    expect(flat(input())).toMatchObject({ borderWidth: 2, borderColor: colors.frames.error });
    expect(input().props.accessibilityState.invalid).toBe(true);
  });

  it.each([{ disabled: true }, { editable: false }])(
    "sem edição (%o), o calendário também não abre",
    (props) => {
      render(props);

      expect(renderer.root.findByType(CalendarButton).props.disabled).toBe(true);
      expect(button().props.accessibilityState.disabled).toBe(true);
    },
  );
});

describe("no iPhone", () => {
  it("abre numa folha no dia do campo, com os limites, e só muda o campo em Escolher", () => {
    render({ getLimits: () => LIMITS });
    expect(calendars()).toHaveLength(0);

    press(CALENDAR);
    expect(texts()).toContain("Escolher data");
    expect(calendars()[0].props).toMatchObject({
      ...LIMITS,
      display: "inline",
      locale: "pt-BR",
      mode: "date",
      value: new Date(2026, 9, 14),
    });

    choose(new Date(2026, 2, 5, 13, 30));
    expect(calendars()[0].props.value).toEqual(new Date(2026, 2, 5, 13, 30));
    expect(onChangeText).not.toHaveBeenCalled();

    press("Escolher");
    expect(onChangeText.mock.calls).toEqual([["05/03/2026"]]);
    expect(calendars()).toHaveLength(0);
  });

  it.each(["Cancelar", "Fechar"])("%s fecha sem mudar o campo", (label) => {
    render();
    press(CALENDAR);
    choose(new Date(2026, 2, 5));

    press(label);
    expect(calendars()).toHaveLength(0);
    expect(onChangeText).not.toHaveBeenCalled();

    // Reaberto, volta ao dia do campo, e não ao que foi descartado.
    press(CALENDAR);
    expect(calendars()[0].props.value).toEqual(new Date(2026, 9, 14));
  });
});

describe("no Android", () => {
  beforeEach(() => {
    jest.replaceProperty(Platform, "OS", "android");
  });

  it("abre a janela do sistema no dia do campo, com os limites", () => {
    render({ getLimits: () => LIMITS });

    press(CALENDAR);
    expect(calendars()).toHaveLength(0);
    expect(DateTimePickerAndroid.open).toHaveBeenCalledTimes(1);
    const [params] = DateTimePickerAndroid.open.mock.calls[0];
    expect(params).toMatchObject({ ...LIMITS, mode: "date", value: new Date(2026, 9, 14) });

    // Aberta ou fechada sem escolher, o campo não muda.
    expect(onChangeText).not.toHaveBeenCalled();

    act(() => params.onValueChange({}, new Date(2026, 0, 9)));
    expect(onChangeText.mock.calls).toEqual([["09/01/2026"]]);
  });

  it("os limites são lidos a cada abertura", () => {
    const getLimits = jest.fn(() => LIMITS);
    render({ getLimits });
    expect(getLimits).not.toHaveBeenCalled();

    press(CALENDAR);
    press(CALENDAR);
    expect(getLimits).toHaveBeenCalledTimes(2);
  });
});

describe("na web", () => {
  it("o ícone é só enfeite: não é botão e deixa o toque passar para o campo", () => {
    render(
      {
        accessibilityLabel: CALENDAR,
        children: React.createElement(Icon, { name: "calendar", size: 20 }),
        onPick: jest.fn(),
      },
      WebCalendarButton,
    );

    expect(renderer.root.findAllByType(Icon)).toHaveLength(1);
    expect(renderer.root.findAll((node) => node.props.accessibilityRole === "button")).toEqual([]);
    expect(renderer.toJSON().props.pointerEvents).toBe("none");
  });
});

describe("datas do calendário", () => {
  const TODAY = new Date(2026, 9, 20, 15, 30);

  it("lê e escreve dd/mm/aaaa no dia local", () => {
    expect(parseDateText("05/03/2026")).toEqual(new Date(2026, 2, 5));
    expect(formatDateText(new Date(2026, 2, 5, 23, 59))).toBe("05/03/2026");
  });

  it.each(["", undefined, "05/03", "31/02/2026", "99/99/9999"])("%p não é uma data", (text) => {
    expect(parseDateText(text)).toBeNull();
  });

  it("abre na data do campo; sem uma data completa, hoje", () => {
    expect(initialCalendarDate("05/03/2026", {}, TODAY)).toEqual(new Date(2026, 2, 5));
    expect(initialCalendarDate("05/03", {}, TODAY)).toBe(TODAY);
    expect(initialCalendarDate("", undefined, TODAY)).toBe(TODAY);
  });

  it("fora dos limites, abre no limite mais perto", () => {
    expect(initialCalendarDate("31/12/1999", LIMITS, TODAY)).toBe(LIMITS.minimumDate);
    expect(initialCalendarDate("01/01/2030", LIMITS, TODAY)).toBe(LIMITS.maximumDate);
  });
});
