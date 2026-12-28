// Conferência com o Figma da SPEC-035 (AJUSTE-001; TAR 35.01, 35.03 e 35.11): "Nova
// tarefa" e "Escolher responsável" têm o visual de "Editar tarefa".
const {
  ANA,
  input,
  press,
  pressable,
  render,
  screen,
  setUp,
  tasksService,
  tearDown,
  texts,
} = require("@/features/tasks/test-support/task-screens");
const React = require("react");
const { Dimensions, StyleSheet, Text, TextInput, View } = require("react-native");
const { act, create } = require("react-test-renderer");
const Avatar = require("@/components/ui/Avatar").default;
const { avatarColor } = require("@/components/ui/Avatar");
const DateField = require("@/components/ui/DateField").default;
const Icon = require("@/components/ui/Icon").default;
const TextField = require("@/components/ui/TextField").default;
const { pickDate } = require("@/components/ui/test-support/pick-date");
const { ListCard } = require("@/features/chat/components/ChatParts");
const TaskFormFields = require("@/features/tasks/components/TaskFormFields").default;
const { colors, fontVariants } = require("@/theme");

const { grey } = colors.palette;
const COLLEAGUE = Object.freeze({
  id: "user-3",
  name: "Fernanda Lima",
  jobTitleName: "Governanta",
});

const flat = (style) => StyleSheet.flatten(style);
const textStyle = (value, root = screen()) =>
  flat(root.findAllByType(Text).find((node) => node.props.children === value).props.style);
const iconNames = () =>
  screen()
    .findAllByType(Icon)
    .map((node) => node.props.name);

function expectFrameHeading(title, subtitle) {
  expect(textStyle("Voltar")).toMatchObject({
    ...fontVariants.inter.medium,
    fontSize: 16,
    lineHeight: 23,
    color: colors.brand.deep,
  });
  const arrow = screen()
    .findAllByType(Icon)
    .find((node) => node.props.name === "arrow-left");
  expect(arrow.props.color).toBe(colors.brand.deep);
  expect(textStyle(title)).toMatchObject({ fontSize: 22, lineHeight: 32, color: grey[900] });
  expect(textStyle(subtitle)).toMatchObject({ fontSize: 14, lineHeight: 20, color: grey[500] });
}

beforeEach(setUp);
afterEach(tearDown);

describe("Nova tarefa (TAR 35.01)", () => {
  beforeEach(() => render(ANA, ["/tasks/new"]));

  it("o topo tem o Voltar de 16 e o subtítulo cinza", () => {
    expectFrameHeading("Nova tarefa", "Anote algo para você ou peça a um colega.");
  });

  it.each(["TÍTULO", "DESCRIÇÃO", "RESPONSÁVEL", "PRAZO"])(
    "o rótulo %s é cinza e sem letras espaçadas",
    (label) => {
      expect(textStyle(label)).toMatchObject({
        ...fontVariants.inter.semiBold,
        fontSize: 13,
        lineHeight: 19,
        letterSpacing: 0,
        color: grey[600],
      });
    },
  );

  it("Opcional aparece na descrição e no prazo", () => {
    expect(texts().filter((text) => text === "Opcional")).toHaveLength(2);
    expect(textStyle("Opcional")).toMatchObject({ fontSize: 13, lineHeight: 19, color: grey[500] });
    const asides = screen()
      .findAllByType(TextField)
      .map((node) => [node.props.label, node.props.labelAside]);
    expect(asides).toEqual([
      ["TÍTULO", undefined],
      ["DESCRIÇÃO", "Opcional"],
      ["PRAZO", undefined],
      [" ", "Opcional"],
    ]);
  });

  it("o prazo tem os ícones de calendário e de relógio", () => {
    expect(iconNames()).toEqual(expect.arrayContaining(["calendar", "clock"]));
  });

  it("data e hora dividem a linha e, sem espaço para as duas, ficam uma embaixo da outra", () => {
    const { fontScale } = Dimensions.get("window");
    const place = (label) =>
      screen().find(
        (node) =>
          node.type === "View" &&
          flat(node.props.style)?.flexBasis &&
          node.findAll((child) => child.type === TextInput && child.props.accessibilityLabel === label)
            .length > 0,
      );
    const date = place("Data do prazo, DD/MM/AAAA");
    const time = place("Hora do prazo, HH:MM");

    expect(flat(date.props.style)).toMatchObject({ flexGrow: 33, flexBasis: 58 + 95 * fontScale });
    expect(flat(time.props.style)).toMatchObject({ flexGrow: 24, flexBasis: 58 + 46 * fontScale });
    let row = date.parent;
    while (flat(row.props.style)?.flexDirection !== "row") row = row.parent;
    expect(flat(row.props.style)).toMatchObject({ flexWrap: "wrap", gap: 10 });
    expect(row.findAll((node) => node === time)).toHaveLength(1);
  });

  it("o ícone do prazo abre o calendário, e a hora continua digitada", async () => {
    const calendar = await pickDate(
      screen(),
      "Abrir o calendário do prazo",
      new Date(2099, 11, 4),
    );

    // O prazo não tem limite: a data que já passou só mostra um aviso.
    expect([calendar.minimumDate, calendar.maximumDate]).toEqual([undefined, undefined]);
    expect(input("Data do prazo, DD/MM/AAAA").props.value).toBe("04/12/2099");
    expect(screen().findAllByType(DateField)).toHaveLength(1);
    expect(input("Hora do prazo, HH:MM").props.value).toBe("");
  });

  it("os campos têm a altura, o canto e a letra do frame", () => {
    for (const label of ["TÍTULO", "Data do prazo, DD/MM/AAAA", "Hora do prazo, HH:MM"]) {
      expect(flat(input(label).props.style)).toMatchObject({
        height: 51,
        borderRadius: 12,
        fontSize: 16,
      });
    }
    // A descrição cresce com o texto, de 96 até 6 linhas; depois, ele rola por dentro.
    expect(flat(input("DESCRIÇÃO").props.style)).toMatchObject({
      height: "auto",
      minHeight: 96,
      maxHeight: 166,
      borderRadius: 12,
      fontSize: 16,
    });
    expect(input("Hora do prazo, HH:MM").props.placeholderTextColor).toBe(grey[600]);
  });

  it("o responsável tem o avatar colorido e as letras do frame", () => {
    const avatar = screen().findByType(Avatar);
    expect(avatar.props).toMatchObject({ colored: true, size: 32 });
    expect(textStyle("Eu (lembrete)")).toMatchObject({
      ...fontVariants.inter.medium,
      fontSize: 16,
      lineHeight: 23,
      color: grey[900],
    });
    expect(textStyle("Só você vê")).toMatchObject({ fontSize: 13, lineHeight: 19, color: grey[500] });
    expect(textStyle("Trocar")).toMatchObject({ fontSize: 14, lineHeight: 20 });
    expect(textStyle("Sem escolher um colega, vira um lembrete só seu.")).toMatchObject({
      fontSize: 13,
      lineHeight: 19,
      color: grey[500],
    });
  });

  it("a área de toque de Trocar tem 44 de altura", () => {
    const { hitSlop } = pressable("Trocar o responsável").props;

    expect(textStyle("Trocar").lineHeight + 2 * hitSlop).toBeGreaterThanOrEqual(44);
  });
});

describe("campos da criação", () => {
  function fieldsOf(props) {
    let renderer;
    act(() => {
      renderer = create(
        React.createElement(TaskFormFields, {
          errors: {},
          form: {
            title: "Trocar lâmpada",
            description: "",
            source: null,
            assignee: COLLEAGUE,
            dueDate: "",
            dueTime: "",
          },
          onChange: () => {},
          onChangeAssignee: () => {},
          selfName: "Ana Souza",
          ...props,
        }),
      );
    });
    return renderer.root;
  }

  it("para um colega, o avatar tem a cor dele (TAR 35.03)", () => {
    const root = fieldsOf({});
    const avatar = root.findByType(Avatar);

    expect(flat(avatar.findByType(View).props.style).backgroundColor).toBe(
      avatarColor(COLLEAGUE.name),
    );
    expect(textStyle("FL", root)).toMatchObject({ fontSize: 16, color: colors.text.onBrand });
    expect(textStyle(COLLEAGUE.name, root)).toMatchObject({ fontSize: 16, lineHeight: 23 });
  });

  it("ao salvar, os campos ficam cinza, como na edição", () => {
    const fields = fieldsOf({ isSubmitting: true }).findAllByType(TextInput);

    expect(fields).toHaveLength(4);
    for (const field of fields) {
      expect(field.props.editable).toBe(false);
      expect(flat(field.props.style).backgroundColor).toBe(grey[100]);
    }
  });
});

describe("Escolher responsável (TAR 35.11)", () => {
  beforeEach(async () => {
    jest.spyOn(tasksService, "listAssigneeOptions").mockResolvedValue({
      items: [COLLEAGUE],
      pagination: { page: 1, pageSize: 50, totalItems: 1, totalPages: 1 },
    });
    await render(ANA, ["/tasks/new"]);
    await press(pressable("Trocar o responsável"));
  });

  it("o topo tem o Voltar de 16 e o subtítulo cinza", () => {
    expectFrameHeading(
      "Escolher responsável",
      "Colegas ativos da sua propriedade. Toque para escolher.",
    );
  });

  it("o texto da busca é cinza", () => {
    expect(input("Buscar colega pelo nome").props.placeholderTextColor).toBe(grey[500]);
  });

  it("os avatares são coloridos, de 48", () => {
    const avatars = screen().findAllByType(Avatar);

    expect(avatars).toHaveLength(2);
    for (const avatar of avatars) {
      expect(avatar.props).toMatchObject({ colored: true, size: 48 });
    }
  });

  it.each([
    ["Eu (lembrete)", "Só você vê · vira um lembrete"],
    [COLLEAGUE.name, COLLEAGUE.jobTitleName],
  ])("%s e a linha de baixo têm as letras do frame", (name, detail) => {
    expect(textStyle(name)).toMatchObject({
      ...fontVariants.inter.semiBold,
      fontSize: 16,
      lineHeight: 23,
      color: grey[900],
    });
    expect(textStyle(detail)).toMatchObject({
      ...fontVariants.inter.regular,
      fontSize: 13,
      lineHeight: 19,
      color: grey[500],
    });
  });

  it("o título da lista e a legenda seguem o frame", () => {
    const label = textStyle("COLEGAS · 1");
    expect(label).toMatchObject({ fontSize: 13, lineHeight: 19, color: grey[600] });
    expect(label.letterSpacing).toBeUndefined();
    expect(textStyle("Aparecem só colegas ativos da sua propriedade.")).toMatchObject({
      fontSize: 13,
      lineHeight: 19,
      color: grey[500],
      textAlign: "center",
    });
    const card = screen().findByType(ListCard).findAllByType(View)[0];
    expect(flat(card.props.style)).toMatchObject({ paddingVertical: 4 });
  });
});
