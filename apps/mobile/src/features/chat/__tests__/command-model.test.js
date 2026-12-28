// Comando /tarefa (SPEC-030, T071 e T078; CHAT 30.20): enviar "/tarefa texto" abre a
// criação com o texto e não manda nada para a conversa (cenário 5.2); um comando
// que não existe, como /tarefas, não é enviado e o texto fica no campo (cenário 5.5).
// O aviso visual do comando inexistente espera a UX/UI.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.mock("expo-router", () => ({
  router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => false },
  useLocalSearchParams: () => ({}),
}));
jest.mock("expo-network", () => ({
  getNetworkStateAsync: jest.fn(async () => ({ isConnected: true, isInternetReachable: true })),
  addNetworkStateListener: jest.fn(() => ({ remove: jest.fn() })),
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { Text, TextInput } = require("react-native");
const Composer = require("@/features/chat/components/Composer").default;
const {
  COMMAND_TYPE,
  completeTaskCommand,
  parseCommand,
  showsTaskCommandSuggestion,
} = require("@/features/chat/command-model");

describe("modelo do comando", () => {
  it("reconhece o /tarefa com o texto depois dele", () => {
    expect(parseCommand("/tarefa Repor itens de banho do 2º andar")).toEqual({
      type: COMMAND_TYPE.TASK,
      text: "Repor itens de banho do 2º andar",
    });
    expect(parseCommand("  /Tarefa   linha 1\nlinha 2  ")).toEqual({
      type: COMMAND_TYPE.TASK,
      text: "linha 1\nlinha 2",
    });
    expect(parseCommand("/tarefa")).toEqual({ type: COMMAND_TYPE.TASK, text: "" });
  });

  it("(cenário 5.5) reconhece o comando que não existe", () => {
    expect(parseCommand("/tarefas Repor itens")).toEqual({ type: COMMAND_TYPE.UNKNOWN, name: "/tarefas" });
    expect(parseCommand("/ajuda")).toEqual({ type: COMMAND_TYPE.UNKNOWN, name: "/ajuda" });
  });

  it("deixa como texto o que não é comando", () => {
    expect(parseCommand("Repor /tarefa")).toBeNull();
    expect(parseCommand("/home/pasta")).toBeNull();
    expect(parseCommand("/ 2")).toBeNull();
    expect(parseCommand("1/2 do estoque")).toBeNull();
  });

  it("(CHAT 30.20) sugere o /tarefa enquanto a primeira palavra é o começo dele", () => {
    expect(showsTaskCommandSuggestion("/")).toBe(true);
    expect(showsTaskCommandSuggestion("/ta")).toBe(true);
    expect(showsTaskCommandSuggestion("/tarefa Repor itens")).toBe(true);
    expect(showsTaskCommandSuggestion("/tarefas")).toBe(false);
    expect(showsTaskCommandSuggestion("tarefa")).toBe(false);
    expect(completeTaskCommand("/ta")).toBe("/tarefa ");
  });
});

describe("campo de escrever com o comando", () => {
  let renderer;
  let onSend;
  let onTask;
  let onUnknown;

  beforeEach(async () => {
    onSend = jest.fn();
    onTask = jest.fn();
    onUnknown = jest.fn();
    await act(async () => {
      renderer = create(
        React.createElement(Composer, { onSend, command: { onTask, onUnknown }, context: {} }),
      );
    });
  });

  afterEach(() => {
    act(() => renderer.unmount());
  });

  const field = () => renderer.root.findByType(TextInput);
  const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children).flat();

  async function type(text) {
    await act(async () => {
      field().props.onChangeText(text);
    });
  }

  async function send() {
    await act(async () => {
      renderer.root.findByProps({ accessibilityLabel: "Enviar mensagem" }).props.onPress();
    });
  }

  it("(cenário 5.2) /tarefa abre a criação com o texto e não envia nada", async () => {
    await type("/tarefa Repor itens de banho do 2º andar");
    await send();

    expect(onTask).toHaveBeenCalledWith("Repor itens de banho do 2º andar");
    expect(onSend).not.toHaveBeenCalled();
    expect(field().props.value).toBe("");
  });

  it("(cenário 5.5) /tarefas não é enviado e o texto fica no campo", async () => {
    await type("/tarefas Repor itens");
    await send();

    expect(onSend).not.toHaveBeenCalled();
    expect(onTask).not.toHaveBeenCalled();
    expect(onUnknown).toHaveBeenCalledWith("/tarefas");
    expect(field().props.value).toBe("/tarefas Repor itens");
  });

  it("a mensagem comum segue para a conversa", async () => {
    await type("/home/pasta do relatório");
    await send();

    expect(onSend).toHaveBeenCalledWith("/home/pasta do relatório");
  });

  it("(CHAT 30.20) mostra a sugestão e o toque completa o comando", async () => {
    await type("/ta");

    expect(texts()).toEqual(
      expect.arrayContaining(["/tarefa", "Cria uma tarefa com o texto que você escrever"]),
    );
    await act(async () => {
      renderer.root.findByProps({ testID: "command-suggestion-task" }).props.onPress();
    });
    expect(field().props.value).toBe("/tarefa ");
  });

  it("sem `command`, o campo envia o texto como está", async () => {
    await act(async () => {
      renderer.update(React.createElement(Composer, { onSend, context: {} }));
    });
    await type("/tarefa Repor itens");
    await send();

    expect(onSend).toHaveBeenCalledWith("/tarefa Repor itens");
    expect(renderer.root.findAllByProps({ testID: "command-suggestion-task" })).toHaveLength(0);
  });
});
