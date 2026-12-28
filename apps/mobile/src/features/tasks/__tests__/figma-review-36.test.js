// Conferência com o Figma da SPEC-036 (TAR 36.01 a 36.21): os acréscimos opcionais
// nos componentes compartilhados não mudam o padrão das outras telas, e os campos
// da edição seguem os frames sem mudar a criação da SPEC-035.
const React = require("react");
const { StyleSheet, Text, TextInput, View } = require("react-native");
const { act, create } = require("react-test-renderer");
const {
  default: Button,
  BUTTON_SIZES,
  BUTTON_STYLES,
} = require("@/components/ui/Button");
const Icon = require("@/components/ui/Icon").default;
const TextField = require("@/components/ui/TextField").default;
const { FIELD_APPEARANCES } = require("@/components/ui/TextField");
const { ListLoadingCaption, OfflineBanner } = require("@/features/chat/components/ChatParts");
const TaskFormFields = require("@/features/tasks/components/TaskFormFields").default;
const { taskButtonStyles } = require("@/features/tasks/task-button-styles");
const { taskOfflineBannerStyles } = require("@/features/tasks/task-offline-banner-styles");
const { colors, fontVariants } = require("@/theme");

function render(element) {
  let renderer;
  act(() => {
    renderer = create(element);
  });
  return renderer;
}

const flat = (style) => StyleSheet.flatten(style);
const textNode = (renderer, value) =>
  renderer.root.findAllByType(Text).find((node) => node.props.children === value);

describe("ListLoadingCaption", () => {
  it("sem style, fica como no Chat; com style, o texto recebe o ajuste (TAR 36.05)", () => {
    const plain = render(React.createElement(ListLoadingCaption, { label: "Carregando…" }));
    const plainStyle = flat(plain.root.findByType(Text).props.style);
    expect(plainStyle).toMatchObject({ fontSize: 12, lineHeight: 16, textAlign: "center" });

    const tuned = render(
      React.createElement(ListLoadingCaption, {
        label: "Carregando…",
        style: { fontSize: 13, lineHeight: 19, color: colors.palette.grey[500] },
      }),
    );
    expect(flat(tuned.root.findByType(Text).props.style)).toMatchObject({
      fontSize: 13,
      lineHeight: 19,
      color: colors.palette.grey[500],
      textAlign: "center",
    });
  });
});

describe("OfflineBanner", () => {
  it("sem style e textStyle, fica como no Chat", () => {
    const renderer = render(React.createElement(OfflineBanner, { message: "Sem internet." }));
    expect(flat(renderer.root.findByType(View).props.style)).toMatchObject({
      alignItems: "center",
      gap: 12,
      paddingHorizontal: 16,
      paddingVertical: 12,
    });
    expect(flat(textNode(renderer, "Sem internet.").props.style)).toMatchObject({
      fontSize: 12,
      lineHeight: 16,
    });
  });

  it("com os estilos das tarefas, segue o TAR 36.09 e o 36.16", () => {
    const renderer = render(
      React.createElement(OfflineBanner, {
        icon: "wifi-off",
        iconSize: 20,
        message: "Sem internet.",
        style: taskOfflineBannerStyles.banner,
        textStyle: taskOfflineBannerStyles.text,
      }),
    );
    expect(flat(renderer.root.findByType(View).props.style)).toMatchObject({
      alignItems: "flex-start",
      gap: 10,
      paddingHorizontal: 14,
      paddingVertical: 12,
    });
    expect(flat(textNode(renderer, "Sem internet.").props.style)).toMatchObject({
      ...fontVariants.inter.medium,
      fontSize: 13,
      lineHeight: 19,
    });
  });
});

describe("taskButtonStyles", () => {
  const LABEL = "Editar";
  const stylesOf = (options) => {
    const renderer = render(
      React.createElement(Button, {
        ...options,
        label: LABEL,
        size: BUTTON_SIZES.LARGE,
        ...taskButtonStyles(options),
      }),
    );
    const pressable = renderer.root.find((node) => typeof node.props.style === "function");

    return {
      button: flat(pressable.props.style({ pressed: false })),
      label: flat(textNode(renderer, LABEL).props.style),
    };
  };
  const FRAME_LABEL = { ...fontVariants.inter.semiBold, fontSize: 16, lineHeight: 20 };
  const GREY = colors.palette.grey[200];

  it("os botões das tarefas têm a letra, o raio e a borda dos frames (TAR 36.09 e 36.14)", () => {
    const outline = stylesOf({ buttonStyle: BUTTON_STYLES.OUTLINE });
    expect(outline.button).toMatchObject({ borderRadius: 12, borderWidth: 1.5 });
    expect(outline.label).toMatchObject(FRAME_LABEL);

    const danger = stylesOf({ buttonStyle: BUTTON_STYLES.OUTLINE, isDanger: true });
    expect(danger.button).toMatchObject({ borderWidth: 1.5, borderColor: colors.palette.red[700] });
    expect(danger.label).toMatchObject({ ...FRAME_LABEL, color: colors.palette.red[700] });
  });

  it("indisponíveis, ficam cinza, sem esmaecer (TAR 36.16)", () => {
    const filled = stylesOf({ disabled: true });
    expect(filled.button).toMatchObject({ opacity: 1, borderRadius: 12, backgroundColor: GREY });
    expect(filled.label).toMatchObject({ ...FRAME_LABEL, color: colors.palette.grey[400] });

    const outline = stylesOf({ buttonStyle: BUTTON_STYLES.OUTLINE, disabled: true });
    expect(outline.button).toMatchObject({ opacity: 1, borderWidth: 1.5, borderColor: GREY });
    expect(outline.label).toMatchObject({ ...FRAME_LABEL, color: colors.palette.grey[400] });
  });
});

describe("TextField desabilitado", () => {
  const inputStyleOf = (props) => {
    const renderer = render(
      React.createElement(TextField, { label: "TÍTULO", value: "Texto", ...props }),
    );

    return flat(renderer.root.findByType(TextInput).props.style);
  };

  it("na aparência frame, o texto fica cinza 600 (TAR 36.19)", () => {
    expect(inputStyleOf({ appearance: FIELD_APPEARANCES.FRAME, disabled: true }).color).toBe(
      colors.palette.grey[600],
    );
    expect(inputStyleOf({ appearance: FIELD_APPEARANCES.FRAME }).color).toBe(
      colors.palette.grey[900],
    );
  });

  it("fora da aparência frame, a cor do texto não muda", () => {
    expect(inputStyleOf({ disabled: true }).color).toBe(inputStyleOf({}).color);
  });
});

describe("TaskFormFields", () => {
  const ASSIGNEE = Object.freeze({
    id: "user-3",
    name: "Bruno Lima",
    jobTitleName: "Governanta",
  });
  const fieldsOf = (props) =>
    render(
      React.createElement(TaskFormFields, {
        errors: {},
        form: {
          title: "Levar berço",
          description: "",
          source: null,
          assignee: ASSIGNEE,
          dueDate: "",
          dueTime: "",
        },
        onChange: () => {},
        onChangeAssignee: () => {},
        selfName: "Ana Souza",
        ...props,
      }),
    );
  const fieldProps = (renderer) =>
    renderer.root.findAllByType(TextField).map((node) => ({
      label: node.props.label,
      appearance: node.props.appearance,
      labelAside: node.props.labelAside,
      optional: node.props.optional,
    }));

  it("na criação (SPEC-035), os campos ficam na aparência padrão, sem Opcional", () => {
    const renderer = fieldsOf({});

    for (const field of fieldProps(renderer)) {
      expect(field.appearance).toBe(FIELD_APPEARANCES.DEFAULT);
      expect(field.labelAside).toBeUndefined();
      expect(field.optional).toBeUndefined();
    }
    expect(flat(textNode(renderer, "Bruno Lima").props.style)).toMatchObject({
      ...fontVariants.inter.semiBold,
      fontSize: 14,
    });
    expect(flat(textNode(renderer, "Trocar").props.style)).toMatchObject({ fontSize: 12 });
  });

  it("na edição, os campos, os rótulos e as dicas seguem os frames (TAR 36.17)", () => {
    const renderer = fieldsOf({ isEditing: true });

    expect(fieldProps(renderer)).toEqual([
      { label: "TÍTULO", appearance: FIELD_APPEARANCES.FRAME, labelAside: undefined },
      { label: "DESCRIÇÃO", appearance: FIELD_APPEARANCES.FRAME, labelAside: "Opcional" },
      { label: "PRAZO", appearance: FIELD_APPEARANCES.FRAME, labelAside: undefined },
      { label: " ", appearance: FIELD_APPEARANCES.FRAME, labelAside: "Opcional" },
    ]);
    expect(flat(textNode(renderer, "RESPONSÁVEL").props.style)).toMatchObject({
      fontSize: 13,
      lineHeight: 19,
      color: colors.palette.grey[600],
    });
    expect(
      flat(textNode(renderer, "Sem hora, o prazo vence no fim do dia.").props.style),
    ).toMatchObject({ fontSize: 13, lineHeight: 19 });
    expect(flat(textNode(renderer, "Bruno Lima").props.style)).toMatchObject({
      ...fontVariants.inter.medium,
      fontSize: 16,
      lineHeight: 23,
      color: colors.palette.grey[900],
    });
    expect(flat(textNode(renderer, "Governanta").props.style)).toMatchObject({
      fontSize: 13,
      lineHeight: 19,
      color: colors.palette.grey[500],
    });
    expect(flat(textNode(renderer, "Trocar").props.style)).toMatchObject({
      ...fontVariants.inter.semiBold,
      fontSize: 14,
      lineHeight: 20,
    });
    const box = renderer.root.find(
      (node) => node.type === View && node.props.accessibilityLabel === "Responsável: Bruno Lima",
    );
    expect(flat(box.props.style)).toMatchObject({
      gap: 8,
      paddingHorizontal: 14,
      borderRadius: 12,
    });
  });

  it("o título vazio na edição tem a borda de 2 e o texto do frame (TAR 36.18)", () => {
    const renderer = fieldsOf({ isEditing: true, errors: { title: "title_required" } });
    const title = renderer.root
      .findAllByType(TextInput)
      .find((node) => node.props.accessibilityLabel === "TÍTULO");

    expect(flat(title.props.style)).toMatchObject({
      borderWidth: 2,
      borderColor: colors.frames.error,
    });
    expect(flat(textNode(renderer, "Digite um título para a tarefa.").props.style)).toMatchObject(
      { ...fontVariants.inter.regular, fontSize: 13, lineHeight: 19, color: colors.frames.error },
    );
  });

  it("ao salvar a edição, o cargo fica cinza 600 (TAR 36.19)", () => {
    const renderer = fieldsOf({ isEditing: true, isSubmitting: true });

    expect(flat(textNode(renderer, "Governanta").props.style).color).toBe(
      colors.palette.grey[600],
    );
  });

  it("o aviso do lembrete que vira tarefa segue o TAR 36.20; o do prazo, não muda", () => {
    const editing = fieldsOf({ isEditing: true, assigneeWarning: "Vira tarefa." });
    expect(flat(textNode(editing, "Vira tarefa.").props.style)).toMatchObject({
      fontSize: 13,
      lineHeight: 19,
      color: colors.tasks.returnedText,
    });
    const warningIcon = editing.root
      .findAllByType(Icon)
      .find((node) => node.props.name === "alert-triangle");
    expect(warningIcon.props.color).toBe(colors.tasks.returnedText);

    const pastDue = fieldsOf({
      isEditing: true,
      pastDueText: "O prazo já passou.",
      form: {
        title: "Levar berço",
        description: "",
        source: null,
        assignee: ASSIGNEE,
        dueDate: "01/01/2020",
        dueTime: "",
      },
    });
    expect(flat(textNode(pastDue, "O prazo já passou.").props.style)).toMatchObject({
      fontSize: 12,
      lineHeight: 16,
      color: colors.status.warningText,
    });
  });
});
