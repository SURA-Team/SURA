// Criar tarefa pelo Chat (SPEC-030, T087 e T088; cenários 5.1, 5.2 e 5.7; CHAT 30.01, 30.16 e
// 30.17): a ação "Criar tarefa" abre `/tasks/new` com o texto e a origem da
// mensagem; o /tarefa abre só com o texto; ao salvar, a criação pede o aviso
// "Fulano criou a tarefa X" na conversa (`publishTaskNotice`), que fica gravado uma
// vez só, e mostra "Tarefa “X” criada." com "Ver tarefa". O lembrete, que só quem
// criou pode ver (ADR-047, item 4), não gera aviso (cenário 5.7). Tudo sobre os mocks
// de cliente do Chat e de Tarefas.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(30000);

const mockSession = { user: null };
const mockParams = {};

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => true },
    useFocusEffect: (effect) => useEffect(effect, [effect]),
    useLocalSearchParams: () => mockParams,
  };
});
jest.mock("expo-crypto", () => ({ randomUUID: jest.fn(() => "chave-chat-030") }));
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));
jest.mock("@/services/network/network-service", () => ({ isOnline: jest.fn(async () => true) }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const Button = require("@/components/ui/Button").default;
const ColleagueRow = require("@/features/chat/components/ColleagueRow").default;
const Composer = require("@/features/chat/components/Composer").default;
const MessageActions = require("@/features/chat/components/MessageActions").default;
const MessageArea = require("@/features/chat/components/MessageArea").default;
const { CREATE_TASK_ACTION } = require("@/features/chat/components/MessageActions/reply-section");
const { clearTaskNotice, currentTaskNoticeDetails } = require("@/features/tasks/task-notice");
const chat = require("@/services/chat/chat-service.mock");
const taskNotices = require("@/services/chat/task-notices-service");
const { createTask, resetTasksMock } = require("@/services/tasks/tasks-service.mock");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const ConversationScreen = require("../../../app/chat/[id]/index").default;
const NewTaskScreen = require("../../../app/tasks/new").default;

const account = MOCK_ACCOUNTS.find((item) => item.email === "admin@sura.test");
const ADMIN = Object.freeze({ id: account.id, roles: [...account.roles] });
const ADMIN_CONTEXT = Object.freeze({ roles: ADMIN.roles, userId: ADMIN.id });
const MESSAGE = "Pessoal, o hóspede do 304 pediu late checkout até as 14h.";

let renderer;
let sequence = 0;

async function send(body) {
  sequence += 1;
  return chat.sendMessage(
    IDS.group,
    { clientMessageId: `00000000-0000-4000-9030-${String(sequence).padStart(12, "0")}`, body },
    ADMIN_CONTEXT,
  );
}

async function renderScreen(Screen, params) {
  mockSession.user = ADMIN;
  Object.keys(mockParams).forEach((key) => delete mockParams[key]);
  Object.assign(mockParams, params);
  await act(async () => {
    renderer = create(React.createElement(Screen));
  });
}

function chooseAction(message, itemId) {
  act(() => renderer.root.findByType(MessageArea).props.onLongPressMessage(message));
  const item = renderer.root
    .findByType(MessageActions)
    .props.sections.flatMap((section) => section.items)
    .find((entry) => entry.id === itemId);
  act(() => item.onPress(message));
  return item;
}

/** Sem escolher um colega, o responsável é quem cria, e a tarefa é um lembrete. */
async function chooseColleague() {
  const [change] = renderer.root.findAll(
    (node) => node.props.accessibilityLabel === "Trocar o responsável" && node.props.onPress,
  );
  await act(async () => change.props.onPress());
  await act(async () => renderer.root.findAllByType(ColleagueRow)[0].props.onPress());
}

async function save(label = "Criar tarefa") {
  const action = renderer.root.find((node) => node.type === Button && node.props.label === label);
  await act(async () => {
    await action.props.onPress();
  });
  // O aviso na conversa sai depois da volta, sem segurar a tela.
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 0));
  });
}

async function noticesIn(conversationId) {
  const { items } = await chat.listConversationMessages(conversationId, {}, ADMIN_CONTEXT);
  return items.filter((item) => item.kind === "taskCreated");
}

beforeEach(() => {
  chat.resetChatMock();
  resetTasksMock();
  clearTaskNotice();
  jest.clearAllMocks();
});

afterEach(() => {
  act(() => renderer?.unmount());
  jest.restoreAllMocks();
});

it("(cenário 5.1) a ação abre a criação com o texto e a origem da mensagem", async () => {
  const message = await send(MESSAGE);
  await renderScreen(ConversationScreen, { id: IDS.group });

  const item = chooseAction(message, "create-task");

  expect(item).toMatchObject({ label: CREATE_TASK_ACTION.label, description: CREATE_TASK_ACTION.description });
  expect(router.push).toHaveBeenCalledWith({
    pathname: "/tasks/new",
    params: { text: MESSAGE, conversationId: IDS.group, messageId: message.id },
  });
});

it("(cenário 5.1) salvar cria a tarefa com a origem e publica o aviso na conversa", async () => {
  const message = await send(MESSAGE);
  const spy = jest.spyOn(taskNotices, "publishTaskNotice");
  await renderScreen(NewTaskScreen, { text: MESSAGE, conversationId: IDS.group, messageId: message.id });

  await chooseColleague();
  await save();

  const [[conversationId, taskId]] = spy.mock.calls;
  expect(conversationId).toBe(IDS.group);
  const [notice] = await noticesIn(IDS.group);
  expect(notice).toMatchObject({ author: { id: ADMIN.id }, task: { taskId, title: MESSAGE } });
  expect(notice).not.toHaveProperty("body");
  // CHAT 30.17: a confirmação com o título e "Ver tarefa".
  const shown = currentTaskNoticeDetails();
  expect(shown.message).toBe(`Tarefa “${MESSAGE}” criada.`);
  expect(shown.action.label).toBe("Ver tarefa");
  shown.action.onPress();
  expect(router.push).toHaveBeenCalledWith(`/tasks/${taskId}`);
  expect(router.back).toHaveBeenCalledTimes(1);
});

it("(cenário 5.2) o /tarefa abre a criação só com o texto e, ao salvar, avisa na conversa", async () => {
  await renderScreen(ConversationScreen, { id: IDS.group });
  await act(async () => {
    renderer.root.findByType(Composer).props.command.onTask("Repor itens de banho do 2º andar");
  });
  expect(router.push).toHaveBeenCalledWith({
    pathname: "/tasks/new",
    params: { text: "Repor itens de banho do 2º andar", conversationId: IDS.group },
  });
  act(() => renderer.unmount());

  await renderScreen(NewTaskScreen, { text: "Repor itens de banho do 2º andar", conversationId: IDS.group });
  await chooseColleague();
  await save();

  const notices = await noticesIn(IDS.group);
  expect(notices).toHaveLength(1);
  expect(notices[0].task.title).toBe("Repor itens de banho do 2º andar");
});

it.each([
  ["pela ação na mensagem", { messageId: "msg-42" }],
  ["pelo /tarefa", {}],
])("(cenário 5.7) o lembrete criado %s não avisa na conversa", async (_, origin) => {
  const publish = jest.spyOn(taskNotices, "publishTaskNotice");
  await renderScreen(NewTaskScreen, { text: "Comprar o presente", conversationId: IDS.group, ...origin });

  await save("Criar lembrete");

  expect(publish).not.toHaveBeenCalled();
  expect(await noticesIn(IDS.group)).toHaveLength(0);
  // Quem criou continua com a confirmação e volta para a conversa.
  expect(currentTaskNoticeDetails().message).toBe("Tarefa “Comprar o presente” criada.");
  expect(router.back).toHaveBeenCalledTimes(1);
});

it("(cenário 5.7) o aviso de um lembrete é recusado, mesmo se for pedido", async () => {
  const reminder = await createTask({ title: "Comprar o presente" }, "chave-lembrete", ADMIN_CONTEXT);

  await expect(
    taskNotices.publishTaskNotice(IDS.group, reminder.id, ADMIN_CONTEXT),
  ).rejects.toMatchObject({ status: 404, code: "TASK_NOT_FOUND" });

  expect(await noticesIn(IDS.group)).toHaveLength(0);
});

it("o aviso sai uma vez só para a mesma tarefa", async () => {
  await renderScreen(NewTaskScreen, { text: "Conferir o frigobar", conversationId: IDS.group });
  await chooseColleague();
  await save();
  const [first] = await noticesIn(IDS.group);

  const again = await taskNotices.publishTaskNotice(IDS.group, first.task.taskId, ADMIN_CONTEXT);

  expect(again.id).toBe(first.id);
  expect(await noticesIn(IDS.group)).toHaveLength(1);
});

it("fora do Chat, a criação não publica aviso", async () => {
  const spy = jest.spyOn(taskNotices, "publishTaskNotice");
  await renderScreen(NewTaskScreen, {});
  await act(async () => {
    renderer.root
      .find((node) => node.props?.label === "TÍTULO" && typeof node.props.onChangeText === "function")
      .props.onChangeText("Lembrete solto");
  });
  await save("Criar lembrete");

  expect(spy).not.toHaveBeenCalled();
});
