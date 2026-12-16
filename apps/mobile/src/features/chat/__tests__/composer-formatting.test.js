// Botões de formatação do campo de escrever (SPEC-032, T017; FR-001a, CHAT
// 32.02 e 32.03). Sem seleção, a barra não aparece; com texto selecionado,
// cada botão aplica `**`, `_`, `~~`, `` ` ``, `- ` por linha e
// `[seleção](https://)`, o texto final é o mesmo da marcação digitada e é ele
// que vai no envio; depois do botão, o texto continua selecionado, com o botão
// do formato aplicado ativo.
const React = require("react");
const { act, create } = require("react-test-renderer");
const { TextInput } = require("react-native");
const Composer = require("@/features/chat/components/Composer").default;
const { FORMATS } = require("@/features/chat/markdown/apply-format");
const { Text } = require("react-native");
const { MARKDOWN_HINT } = require("@/features/chat/components/Composer");

let renderer;
let onSend;

beforeEach(() => {
  onSend = jest.fn(() => true);
  act(() => {
    renderer = create(React.createElement(Composer, { onSend }));
  });
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
});

const field = () => renderer.root.findByType(TextInput);
const toolbars = () =>
  renderer.root.findAll((node) => node.props.accessibilityRole === "toolbar" && typeof node.type !== "string");
const button = (label) =>
  renderer.root.find(
    (node) =>
      node.props.accessibilityLabel === label &&
      node.props.accessibilityRole === "button" &&
      typeof node.props.onPress === "function",
  );
const sendButton = () => renderer.root.findByProps({ accessibilityLabel: "Enviar mensagem" });

function type(text) {
  act(() => field().props.onChangeText(text));
}

function select(start, end) {
  act(() => field().props.onSelectionChange({ nativeEvent: { selection: { start, end } } }));
}

function selectText(part) {
  const start = field().props.value.indexOf(part);
  select(start, start + part.length);
}

function press(label) {
  act(() => button(label).props.onPress());
}

const selectedText = () => {
  const { start, end } = field().props.selection;
  return field().props.value.slice(start, end);
};

describe("barra de formatação (CHAT 32.02)", () => {
  it("sem texto selecionado, a barra não aparece (CHAT 32.01 e 32.03)", () => {
    expect(toolbars()).toHaveLength(0);

    type("**Atenção:** check-in às _15h_");
    select(5, 5);
    expect(toolbars()).toHaveLength(0);
  });

  it("com texto selecionado, mostra os seis botões na ordem do frame", () => {
    type("Atenção: check-in às 15h");
    selectText("Atenção");

    expect(toolbars()).toHaveLength(1);
    const labels = toolbars()[0]
      .findAll((node) => node.props.accessibilityRole === "button" && typeof node.props.onPress === "function")
      .map((node) => node.props.accessibilityLabel);
    expect(labels).toEqual(["Negrito", "Itálico", "Tachado", "Código", "Lista", "Link"]);
  });

  it("negrito em \"Atenção\": o texto continua selecionado e o botão fica ativo", () => {
    type("Atenção: check-in às 15h");
    selectText("Atenção");
    expect(button("Negrito").props.accessibilityState).toEqual({ selected: false });

    press("Negrito");

    expect(field().props.value).toBe("**Atenção**: check-in às 15h");
    expect(selectedText()).toBe("Atenção");
    expect(toolbars()).toHaveLength(1);
    expect(button("Negrito").props.accessibilityState).toEqual({ selected: true });
    expect(button("Itálico").props.accessibilityState).toEqual({ selected: false });

    // O campo informa a seleção que recebeu; ela continua a mesma.
    select(2, 9);
    expect(field().props.selection).toBeUndefined();
    expect(button("Negrito").props.accessibilityState).toEqual({ selected: true });
  });

  it.each([
    ["Negrito", "Chegada **amanhã** cedo"],
    ["Itálico", "Chegada _amanhã_ cedo"],
    ["Tachado", "Chegada ~~amanhã~~ cedo"],
    ["Código", "Chegada `amanhã` cedo"],
  ])("%s dá o mesmo texto da marcação digitada, e é ele que vai no envio", (label, typed) => {
    type("Chegada amanhã cedo");
    selectText("amanhã");
    press(label);

    expect(field().props.value).toBe(typed);
    expect(selectedText()).toBe("amanhã");

    act(() => sendButton().props.onPress());
    expect(onSend).toHaveBeenCalledWith(typed);
  });

  it("Lista põe '- ' em cada linha selecionada e a lista fica ativa", () => {
    type("Checklist do turno:\nConferir o cofre\nRepor itens de banho");
    selectText("Conferir o cofre\nRepor itens de banho");
    press("Lista");

    expect(field().props.value).toBe("Checklist do turno:\n- Conferir o cofre\n- Repor itens de banho");
    expect(selectedText()).toBe("- Conferir o cofre\n- Repor itens de banho");
    expect(button("Lista").props.accessibilityState).toEqual({ selected: true });
  });

  it("tocar de novo no botão ativo tira o formato da seleção (032-2)", () => {
    type("Atenção: check-in às 15h");
    selectText("Atenção");
    press("Negrito");
    expect(button("Negrito").props.accessibilityState).toEqual({ selected: true });

    press("Negrito");

    expect(field().props.value).toBe("Atenção: check-in às 15h");
    expect(selectedText()).toBe("Atenção");
    expect(button("Negrito").props.accessibilityState).toEqual({ selected: false });
  });

  it("Link escreve [seleção](https://), deixa o cursor para o endereço e a barra some", () => {
    type("Veja o manual hoje");
    selectText("manual");
    press("Link");

    expect(field().props.value).toBe("Veja o [manual](https://) hoje");
    const { start, end } = field().props.selection;
    expect(start).toBe(end);
    expect(field().props.value.slice(0, start)).toBe("Veja o [manual](https://");
    expect(toolbars()).toHaveLength(0);
  });

  it("depois do envio, o campo fica vazio e sem a barra", () => {
    type("Chegada amanhã");
    selectText("amanhã");
    press("Negrito");
    act(() => sendButton().props.onPress());

    expect(field().props.value).toBe("");
    expect(toolbars()).toHaveLength(0);
  });

  it("os formatos dos botões são os seis do MVP", () => {
    expect(Object.values(FORMATS)).toEqual(["bold", "italic", "strike", "code", "list", "link"]);
  });
});

describe("dica da marcação (CHAT 32.03; 032-3, UX/UI de 2026-12-15)", () => {
  const hints = () => renderer.root.findAllByType(Text).filter((node) => node.props.children === MARKDOWN_HINT);

  it("o texto é o do frame, com o tachado de dois tis", () => {
    expect(MARKDOWN_HINT).toBe("Use **negrito**, _itálico_, ~~tachado~~, `código`, listas com - e links.");
  });

  it("aparece com o campo em foco e texto escrito, sem seleção", () => {
    expect(hints()).toHaveLength(0);

    act(() => field().props.onFocus());
    expect(hints()).toHaveLength(0);

    type("**Atenção:** check-in às _15h_");
    expect(hints()).toHaveLength(1);
  });

  it("some com texto selecionado, quando a barra aparece (CHAT 32.02)", () => {
    act(() => field().props.onFocus());
    type("Atenção: check-in às 15h");
    selectText("Atenção");

    expect(toolbars()).toHaveLength(1);
    expect(hints()).toHaveLength(0);
  });

  it("some quando o campo perde o foco e depois do envio", () => {
    act(() => field().props.onFocus());
    type("Atenção");
    act(() => field().props.onBlur());
    expect(hints()).toHaveLength(0);

    act(() => field().props.onFocus());
    act(() => sendButton().props.onPress());
    expect(hints()).toHaveLength(0);
  });
});
