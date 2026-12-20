// Menções no campo de escrever (SPEC-030, T034; cenários 2.1, 2.4 e 2.5; CHAT
// 30.06, 30.07 e 30.09): ao digitar `@`, a lista mostra só quem participa;
// `@todos` aparece em grupo e no canal de quem publica, e no canal de quem não
// publica a nota toma o lugar; quem não participa não aparece. Escolher
// insere `@Nome` e o envio leva `mentions` no formato do contrato.
jest.mock("@/services/chat/chat-service", () => ({
  ...jest.requireActual("@/services/chat/chat-service"),
  listConversationParticipants: jest.fn(),
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { Text, TextInput } = require("react-native");
const Composer = require("@/features/chat/components/Composer").default;
const {
  MENTION_EMPTY_TEXT,
  MENTION_EVERYONE_BLOCKED_TEXT,
} = require("@/features/chat/components/MentionList");
const service = require("@/services/chat/chat-service");

const PARTICIPANTS = [
  { profile: { id: "u-voce", name: "Bia Lima" }, role: "owner", canPublish: true, joinedAt: "2026-12-01T00:00:00Z" },
  {
    profile: { id: "u-ana", name: "Ana Souza", jobTitle: { id: "j1", name: "Recepcionista" } },
    role: "member",
    canPublish: true,
    joinedAt: "2026-12-01T00:00:00Z",
  },
  { profile: { id: "u-bruno", name: "Bruno Alves" }, role: "member", canPublish: true, joinedAt: "2026-12-01T00:00:00Z" },
  { profile: { id: "u-carlos", name: "Carlos Pereira" }, role: "member", canPublish: true, joinedAt: "2026-12-01T00:00:00Z" },
];

let renderer;
let onSend;

function render(mention) {
  onSend = jest.fn(() => true);
  act(() => {
    renderer = create(
      React.createElement(Composer, {
        context: { userId: "u-voce" },
        mention: { conversationId: "c1", viewerId: "u-voce", ...mention },
        onSend,
      }),
    );
  });
}

beforeEach(() => {
  service.listConversationParticipants.mockResolvedValue({
    items: PARTICIPANTS,
    pagination: { page: 1, pageSize: 100, totalItems: 4, totalPages: 1 },
  });
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.clearAllMocks();
});

const field = () => renderer.root.findByType(TextInput);
const texts = () =>
  renderer.root
    .findAllByType(Text)
    .flatMap((node) => [].concat(node.props.children))
    .filter((item) => typeof item === "string");
const mentionButtons = () =>
  renderer.root
    .findAll(
      (node) =>
        typeof node.props.accessibilityLabel === "string" &&
        node.props.accessibilityLabel.startsWith("Mencionar") &&
        typeof node.props.onPress === "function",
    )
    .map((node) => node.props.accessibilityLabel);

async function type(text) {
  act(() => field().props.onChangeText(text));
  act(() => field().props.onSelectionChange({ nativeEvent: { selection: { start: text.length, end: text.length } } }));
  await act(async () => {
    await Promise.resolve();
    await Promise.resolve();
  });
}

function choose(labelStart) {
  const node = renderer.root.find(
    (item) =>
      typeof item.props.accessibilityLabel === "string" &&
      item.props.accessibilityLabel.startsWith(labelStart) &&
      typeof item.props.onPress === "function",
  );
  act(() => node.props.onPress());
}

describe("lista de menções (CHAT 30.06)", () => {
  it("no grupo, `@` mostra quem participa, menos quem escreve, e `@todos` (cenário 2.1)", async () => {
    render({ conversationType: "group", canPublish: true });

    await type("Valeu, @");

    expect(mentionButtons()).toEqual([
      "Mencionar Ana Souza, Recepcionista",
      "Mencionar Bruno Alves",
      "Mencionar Carlos Pereira",
      "Mencionar todos. Notifica os 4 participantes do grupo",
    ]);
    expect(service.listConversationParticipants).toHaveBeenCalledWith(
      "c1",
      { page: 1, pageSize: 100 },
      { userId: "u-voce" },
    );
  });

  it("filtra pelo nome, sem acento e sem caixa", async () => {
    render({ conversationType: "group", canPublish: true });

    await type("Valeu, @an");

    expect(mentionButtons()).toEqual([
      "Mencionar Ana Souza, Recepcionista",
      "Mencionar todos. Notifica os 4 participantes do grupo",
    ]);
  });

  it("sem `@` antes do cursor, a lista não aparece e nada é pedido", async () => {
    render({ conversationType: "group", canPublish: true });

    await type("email@sura");

    expect(mentionButtons()).toEqual([]);
    expect(service.listConversationParticipants).not.toHaveBeenCalled();
  });

  it("escolher insere `@Nome` e o envio leva a menção em pontos de código (cenário 2.2)", async () => {
    render({ conversationType: "group", canPublish: true });
    await type("👍 Valeu, @An");

    choose("Mencionar Ana Souza");
    expect(field().props.value).toBe("👍 Valeu, @Ana Souza ");
    act(() => field().props.onChangeText("👍 Valeu, @Ana Souza confere?"));
    act(() => renderer.root.findByProps({ accessibilityLabel: "Enviar mensagem" }).props.onPress());

    expect(onSend).toHaveBeenCalledWith("👍 Valeu, @Ana Souza confere?", {
      mentions: [{ type: "user", userId: "u-ana", offset: 9, length: 10 }],
    });
  });

  it("mexer no trecho da menção a tira do envio", async () => {
    render({ conversationType: "group", canPublish: true });
    await type("@Br");
    choose("Mencionar Bruno");
    act(() => field().props.onChangeText("@Bruno Alvez "));
    act(() => renderer.root.findByProps({ accessibilityLabel: "Enviar mensagem" }).props.onPress());

    expect(onSend).toHaveBeenCalledWith("@Bruno Alvez ");
  });

  it("`@todos` no grupo vai como `everyone` (cenário 2.3)", async () => {
    render({ conversationType: "group", canPublish: false });
    await type("@to");
    choose("Mencionar todos");
    act(() => renderer.root.findByProps({ accessibilityLabel: "Enviar mensagem" }).props.onPress());

    expect(onSend).toHaveBeenCalledWith("@todos ", {
      mentions: [{ type: "everyone", offset: 0, length: 6 }],
    });
  });
});

describe("canal e conversa 1 pra 1", () => {
  it("no canal, quem publica vê `@todos`", async () => {
    render({ conversationType: "channel", canPublish: true });
    await type("@");

    expect(mentionButtons()).toContain("Mencionar todos. Notifica os 4 participantes do canal");
  });

  it("no canal, sem publicar, `@todos` não aparece e a nota toma o lugar (cenário 2.4; CHAT 30.09)", async () => {
    render({ conversationType: "channel", canPublish: false });
    await type("@");

    expect(mentionButtons().some((label) => label.startsWith("Mencionar todos"))).toBe(false);
    expect(texts()).toContain(MENTION_EVERYONE_BLOCKED_TEXT);
  });

  it("na conversa 1 pra 1, nunca há `@todos` nem a nota", async () => {
    render({ conversationType: "direct", canPublish: true });
    await type("@");

    expect(mentionButtons()).toEqual([
      "Mencionar Ana Souza, Recepcionista",
      "Mencionar Bruno Alves",
      "Mencionar Carlos Pereira",
    ]);
    expect(texts()).not.toContain(MENTION_EVERYONE_BLOCKED_TEXT);
  });
});

describe("quem não participa (CHAT 30.07)", () => {
  it("não aparece na lista, e a lista vazia explica (cenário 2.5)", async () => {
    render({ conversationType: "group", canPublish: true });
    await type("@Rafa");

    expect(mentionButtons()).toEqual([]);
    expect(texts()).toContain(MENTION_EMPTY_TEXT);
  });

  it("o texto com `@` sem escolher vai sem menção", async () => {
    render({ conversationType: "group", canPublish: true });
    await type("@Rafa ");
    act(() => renderer.root.findByProps({ accessibilityLabel: "Enviar mensagem" }).props.onPress());

    expect(onSend).toHaveBeenCalledWith("@Rafa ");
  });
});

describe("sem conexão (CHAT 30.21)", () => {
  it("a lista não abre", async () => {
    onSend = jest.fn(() => true);
    act(() => {
      renderer = create(
        React.createElement(Composer, {
          context: { userId: "u-voce" },
          isOffline: true,
          mention: { conversationId: "c1", viewerId: "u-voce", conversationType: "group", canPublish: true },
          onSend,
        }),
      );
    });
    await type("@");

    expect(mentionButtons()).toEqual([]);
    expect(service.listConversationParticipants).not.toHaveBeenCalled();
  });
});
