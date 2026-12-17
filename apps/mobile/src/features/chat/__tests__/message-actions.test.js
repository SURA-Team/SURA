// Menu de ações da mensagem no toque longo (SPEC-034, T015; CHAT 34.01 e
// 34.02): recebe a lista de seções que cada spec preenche (plano, N15), abre
// com a mensagem escolhida e fecha pelo fundo ou ao escolher uma ação. O
// balão da conversa só liga o toque longo.
const React = require("react");
const { act, create } = require("react-test-renderer");
const { Modal, Text } = require("react-native");
const MessageActions = require("@/features/chat/components/MessageActions").default;
const MessageBubble = require("@/features/chat/components/MessageBubble").default;

const MESSAGE = Object.freeze({
  id: "m1",
  body: "Check-in do grupo da excursão às 15h.",
  createdAt: "2026-12-06T12:20:00.000Z",
  author: { id: "u1", name: "Carlos Pereira" },
});

let renderer;

function render(props) {
  act(() => {
    renderer = create(React.createElement(MessageActions, props));
  });
}

const modal = () => renderer.root.findByType(Modal);
const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);
const pressableByLabel = (label) =>
  renderer.root.find((node) => node.props.accessibilityLabel === label && typeof node.props.onPress === "function");

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
});

describe("MessageActions", () => {
  it("abre com a mensagem e mostra as seções na ordem, com a nota no fim", () => {
    const onPin = jest.fn();
    render({
      message: MESSAGE,
      onClose: jest.fn(),
      sections: [
        {
          id: "saved",
          items: [{ id: "pin", icon: "pin", label: "Fixar no topo", description: "Todos os participantes veem", onPress: onPin }],
        },
        { id: "outra", items: [{ id: "copy", icon: "file", label: "Copiar texto", onPress: jest.fn() }], note: "Nota" },
      ],
    });

    expect(modal().props.visible).toBe(true);
    expect(texts()).toEqual(["Fixar no topo", "Todos os participantes veem", "Copiar texto", "Nota"]);
  });

  it("escolher uma ação fecha o menu e entrega a mensagem à ação", () => {
    const onPin = jest.fn();
    const onClose = jest.fn();
    render({
      message: MESSAGE,
      onClose,
      sections: [{ id: "saved", items: [{ id: "pin", icon: "pin", label: "Fixar no topo", onPress: onPin }] }],
    });

    act(() => pressableByLabel("Fixar no topo").props.onPress());

    expect(onClose).toHaveBeenCalledTimes(1);
    expect(onPin).toHaveBeenCalledWith(MESSAGE);
  });

  it("o toque no fundo fecha o menu", () => {
    const onClose = jest.fn();
    render({
      message: MESSAGE,
      onClose,
      sections: [{ id: "saved", items: [{ id: "pin", icon: "pin", label: "Fixar no topo", onPress: jest.fn() }] }],
    });

    act(() => pressableByLabel("Fechar ações da mensagem").props.onPress());

    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it("o item indisponível em cinza (dimmed: false) não esmaece; sem a propriedade, esmaece (CHAT 31.11, 031-4)", () => {
    render({
      message: MESSAGE,
      onClose: jest.fn(),
      sections: [
        {
          id: "saved",
          items: [
            { id: "favorite", icon: "star-regular", label: "Favoritar", labelColor: "#6D717F", disabled: true, dimmed: false },
            { id: "pin", icon: "pin", label: "Fixar no topo", disabled: true },
          ],
        },
      ],
    });

    const opacityOf = (label) =>
      pressableByLabel(label)
        .props.style({ pressed: false })
        .filter(Boolean)
        .map((entry) => entry.opacity)
        .find((opacity) => opacity !== undefined);
    expect(opacityOf("Favoritar")).toBeUndefined();
    expect(opacityOf("Fixar no topo")).toBe(0.45);
    const label = renderer.root.findAllByType(Text).find((node) => node.props.children === "Favoritar");
    expect(label.props.style).toEqual(expect.arrayContaining([{ color: "#6D717F" }]));
  });

  it("não abre sem mensagem nem sem nenhuma ação", () => {
    render({ message: null, onClose: jest.fn(), sections: [{ id: "saved", items: [{ id: "pin", icon: "pin", label: "Fixar no topo" }] }] });
    expect(modal().props.visible).toBe(false);

    act(() => renderer.update(React.createElement(MessageActions, {
      message: MESSAGE,
      onClose: jest.fn(),
      sections: [{ id: "saved", items: [], note: "Só o dono do grupo fixa mensagens. Nos canais, quem gerencia o canal." }],
    })));
    expect(modal().props.visible).toBe(false);
  });
});

describe("MessageBubble com o toque longo", () => {
  it("o toque longo chama onLongPress; sem ele, o balão não é tocável", () => {
    const onLongPress = jest.fn();
    act(() => {
      renderer = create(React.createElement(MessageBubble, { isOwn: false, message: MESSAGE, onLongPress }));
    });

    const bubble = renderer.root.find((node) => typeof node.props.onLongPress === "function");
    act(() => bubble.props.onLongPress());
    expect(onLongPress).toHaveBeenCalledTimes(1);

    act(() => renderer.update(React.createElement(MessageBubble, { isOwn: false, message: MESSAGE })));
    expect(renderer.root.findAll((node) => typeof node.props.onLongPress === "function")).toHaveLength(0);
  });
});
