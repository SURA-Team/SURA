// Telas das reações (SPEC-030, T026): a barra abaixo do balão (CHAT 30.05), a
// fileira rápida nas ações da mensagem (CHAT 30.01), o estado sem conexão
// (CHAT 30.21), a folha de quem reagiu (CHAT 30.04) e o hook que reage, troca e
// retira, com a volta ao que era na recusa.
jest.mock("@/services/chat/reactions-service", () => ({
  setMessageReaction: jest.fn(),
  removeMessageReaction: jest.fn(),
  listMessageReactions: jest.fn(),
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { Modal, Text } = require("react-native");
const MessageActions = require("@/features/chat/components/MessageActions").default;
const ReactionRow = require("@/features/chat/components/MessageActions/reaction-row").default;
const MessageBubble = require("@/features/chat/components/MessageBubble").default;
const ReactionSheet = require("@/features/chat/components/ReactionSheet").default;
const EmojiPicker = require("@/features/chat/components/EmojiPicker").default;
const { PICKER_EMOJIS } = require("@/features/chat/reaction-model");
const useMessageReactions = require("@/features/chat/useMessageReactions").default;
const service = require("@/services/chat/reactions-service");

const THUMBS = "👍";
const HEART = "❤️";

const MESSAGE = Object.freeze({
  id: "m1",
  conversationId: "c1",
  body: "Pessoal, o hóspede do 304 pediu late checkout até as 14h.",
  createdAt: "2026-12-18T12:10:00.000Z",
  author: { id: "u1", name: "Carlos Pereira" },
  reactions: [
    { emoji: THUMBS, count: 3, reactedByMe: true },
    { emoji: HEART, count: 2, reactedByMe: false },
  ],
});

let renderer;

function render(element) {
  act(() => {
    renderer = create(element);
  });
}

const texts = () =>
  renderer.root.findAllByType(Text).flatMap((node) => [].concat(node.props.children)).filter((item) => typeof item !== "object");
const byLabel = (label) =>
  renderer.root.find((node) => node.props.accessibilityLabel === label && typeof node.props.onPress === "function");
const flush = () => act(async () => {
  await Promise.resolve();
  await Promise.resolve();
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.clearAllMocks();
});

describe("ReactionBar no balão (CHAT 30.05)", () => {
  it("mostra cada emoji com a contagem; o toque reage ou retira e o toque longo abre a lista", () => {
    const onToggle = jest.fn();
    const onOpen = jest.fn();
    render(
      React.createElement(MessageBubble, {
        isOwn: false,
        message: MESSAGE,
        onOpenReactions: onOpen,
        onToggleReaction: onToggle,
        showAuthor: true,
      }),
    );

    expect(texts()).toEqual(expect.arrayContaining([THUMBS, 3, HEART, 2]));
    const mine = byLabel(`${THUMBS}, 3 pessoas, inclusive você`);
    expect(mine.props.accessibilityState).toEqual({ selected: true });

    act(() => mine.props.onPress());
    act(() => byLabel(`${HEART}, 2 pessoas`).props.onLongPress());
    expect(onToggle).toHaveBeenCalledWith(THUMBS);
    expect(onOpen).toHaveBeenCalledWith(HEART);
  });

  it("sem reações não aparece; sem onToggle o toque só abre a lista", () => {
    render(React.createElement(MessageBubble, { isOwn: true, message: { ...MESSAGE, reactions: undefined } }));
    expect(renderer.root.findAll((node) => node.props.testID === "reaction-bar")).toHaveLength(0);

    const onOpen = jest.fn();
    act(() => renderer.unmount());
    render(React.createElement(MessageBubble, { isOwn: true, message: MESSAGE, onOpenReactions: onOpen }));
    act(() => byLabel(`${HEART}, 2 pessoas`).props.onPress());
    expect(onOpen).toHaveBeenCalledWith(HEART);
  });
});

describe("Reações rápidas nas ações (CHAT 30.01 e 30.21)", () => {
  it("abre só com a fileira, destaca a própria reação e escolhe", () => {
    const onChoose = jest.fn();
    render(
      React.createElement(MessageActions, {
        header: React.createElement(ReactionRow, { mine: THUMBS, onChoose }),
        message: MESSAGE,
        onClose: jest.fn(),
        sections: [],
      }),
    );

    expect(renderer.root.findByType(Modal).props.visible).toBe(true);
    act(() => byLabel(`${THUMBS}, sua reação. Toque para retirar`).props.onPress());
    act(() => byLabel("Reagir com 🙏").props.onPress());
    expect(onChoose.mock.calls).toEqual([[THUMBS], ["🙏"]]);
  });

  it("sem conexão: fileira desabilitada, sem o '+', e o aviso no topo", () => {
    const notice = "Sem internet. Reagir, mencionar e criar tarefa voltam quando a internet voltar.";
    render(
      React.createElement(MessageActions, {
        header: React.createElement(ReactionRow, { disabled: true, mine: null, onChoose: jest.fn(), onMore: jest.fn() }),
        message: MESSAGE,
        onClose: jest.fn(),
        sections: [],
        topNotice: notice,
      }),
    );

    expect(texts()).toContain(notice);
    // O aviso não segura o toque: tocar nele também fecha o menu.
    const banner = renderer.root.find(
      (node) =>
        node.type === "View" &&
        node.props.accessibilityLiveRegion === "polite" &&
        node.findAll((child) => child.props.children === notice).length > 0,
    );
    expect(banner.props.pointerEvents).toBe("none");
    expect(byLabel(`Reagir com ${THUMBS}`).props.disabled).toBe(true);
    expect(renderer.root.findAll((node) => node.props.accessibilityLabel === "Mais emojis")).toHaveLength(0);
  });
});

describe("Seletor de emojis (T027; CHAT 30.02)", () => {
  it("o '+' da fileira chama onMore", () => {
    const onMore = jest.fn();
    render(React.createElement(ReactionRow, { mine: null, onChoose: jest.fn(), onMore }));

    act(() => byLabel("Mais emojis").props.onPress());
    expect(onMore).toHaveBeenCalled();
  });

  it("mostra a grade de 28 do frame, destaca a própria e reage fechando a folha", () => {
    const onChoose = jest.fn();
    const onClose = jest.fn();
    render(React.createElement(EmojiPicker, { message: MESSAGE, mine: THUMBS, onChoose, onClose }));

    expect(renderer.root.findByType(Modal).props.visible).toBe(true);
    expect(PICKER_EMOJIS).toHaveLength(28);
    expect(texts()).toEqual([...PICKER_EMOJIS]);
    expect(byLabel(`${THUMBS}, sua reação. Toque para retirar`).props.accessibilityState).toEqual({ selected: true });

    act(() => byLabel("Reagir com 🔑").props.onPress());
    expect(onClose).toHaveBeenCalled();
    expect(onChoose).toHaveBeenCalledWith("🔑");
  });

  it("sem mensagem, fica fechado", () => {
    render(React.createElement(EmojiPicker, { message: null, mine: null, onChoose: jest.fn(), onClose: jest.fn() }));
    expect(renderer.root.findByType(Modal).props.visible).toBe(false);
  });
});

describe("Quem reagiu (CHAT 30.04)", () => {
  it("mostra as abas e as pessoas; a linha própria diz 'Você' e retira", async () => {
    service.listMessageReactions.mockResolvedValue({
      summary: [
        { emoji: THUMBS, count: 3, reactedByMe: true },
        { emoji: HEART, count: 2, reactedByMe: false },
      ],
      items: [
        { emoji: THUMBS, user: { id: "u-me", name: "Bianca Lima", status: "active" }, reactedAt: "2026-12-18T12:11:00Z" },
        { emoji: HEART, user: { id: "u-3", name: "Lúcia Martins", status: "active" }, reactedAt: "2026-12-18T12:10:30Z" },
      ],
      nextCursor: null,
    });
    const onRemoveMine = jest.fn();
    render(
      React.createElement(ReactionSheet, {
        context: { userId: "u-me" },
        conversationId: "c1",
        message: MESSAGE,
        onClose: jest.fn(),
        onRemoveMine,
      }),
    );
    await flush();

    expect(texts()).toEqual(
      expect.arrayContaining(["Reações", "Todas · 5", `${THUMBS} 3`, `${HEART} 2`, "Você", "Lúcia Martins"]),
    );
    expect(texts()).toContain("Toque na sua reação para trocar ou retirar.");
    act(() => byLabel(`Você, ${THUMBS}`).props.onPress());
    expect(onRemoveMine).toHaveBeenCalled();

    const tabs = renderer.root.findAll(
      (node) => node.props.accessibilityRole === "tab" && typeof node.props.onPress === "function",
    );
    act(() => tabs[1].props.onPress());
    await flush();
    expect(service.listMessageReactions).toHaveBeenLastCalledWith("c1", "m1", { emoji: THUMBS }, { userId: "u-me" });
  });
});

describe("useMessageReactions", () => {
  function setup() {
    let messages = [MESSAGE];
    const patchMessage = (id, patch) => {
      messages = messages.map((item) => (item.id === id ? patch(item) : item));
      return true;
    };
    const onRefused = jest.fn();
    let hook;
    function Probe() {
      hook = useMessageReactions("c1", { userId: "u-me" }, patchMessage, { onRefused });
      return null;
    }
    render(React.createElement(Probe));

    return { current: () => messages[0], hook: () => hook, onRefused };
  }

  it("troca na hora e aplica a resposta do servidor", async () => {
    service.setMessageReaction.mockResolvedValue({
      ...MESSAGE,
      reactions: [
        { emoji: HEART, count: 3, reactedByMe: true },
        { emoji: THUMBS, count: 2, reactedByMe: false },
      ],
    });
    const { current, hook } = setup();

    await act(() => hook().toggle(MESSAGE, HEART));

    expect(service.setMessageReaction).toHaveBeenCalledWith("c1", "m1", HEART, { userId: "u-me" });
    expect(current().reactions[0]).toEqual({ emoji: HEART, count: 3, reactedByMe: true });
  });

  it("tocar de novo retira; na recusa volta ao que era e avisa a tela", async () => {
    service.removeMessageReaction.mockRejectedValue(Object.assign(new Error("só leitura"), { status: 409 }));
    const { current, hook, onRefused } = setup();

    await act(() => hook().toggle(MESSAGE, THUMBS));

    expect(service.removeMessageReaction).toHaveBeenCalledWith("c1", "m1", { userId: "u-me" });
    expect(current().reactions).toEqual(MESSAGE.reactions);
    expect(onRefused).toHaveBeenCalled();
  });
});
