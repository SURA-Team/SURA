// Atribuir a um colega na tela "Nova tarefa" (SPEC-035, história 2, T064): a
// escolha mostra os colegas com nome, foto e cargo e "Eu (lembrete)" no topo
// (cenário 2.1); escolher um colega envia `assigneeId` (2.2); escolher "Eu" não
// envia (2.5); lista vazia mostra o estado vazio com a opção do lembrete (2.7);
// erro ao carregar mostra "Tentar novamente"; o 400 `assignee_not_eligible`
// mantém o formulário e reabre a escolha; prazo no passado é aceito (2.8).
//
// Contas das fixtures do Chat: user-2 (Carlos Menezes) e os colegas ativos da
// property-4, como user-3 (Fernanda Lima, Governanta).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null };
let mockKeySequence = 0;

jest.mock("expo-router", () => ({
  router: { back: jest.fn(), replace: jest.fn(), canGoBack: () => true },
  useLocalSearchParams: () => ({}),
}));
jest.mock("expo-crypto", () => ({
  randomUUID: jest.fn(() => {
    mockKeySequence += 1;
    return `chave-${mockKeySequence}`;
  }),
}));
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));
jest.mock("@/hooks/useUserPermissions", () => ({
  usePermissionsState: () => ({
    can: () => true,
    isLoading: false,
    hasError: false,
    reload: jest.fn(),
  }),
}));
jest.mock("@/services/network/network-service", () => ({
  isOnline: jest.fn(async () => true),
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const { Text } = require("react-native");
const Avatar = require("@/components/ui/Avatar").default;
const Button = require("@/components/ui/Button").default;
const SearchField = require("@/components/ui/SearchField").default;
const StateCard = require("@/components/ui/StateCard").default;
const TextField = require("@/components/ui/TextField").default;
const ColleagueRow = require("@/features/chat/components/ColleagueRow").default;
const { clearTaskNotice, currentTaskNotice } = require("@/features/tasks/task-notice");
const { ApiRequestError } = require("@/services/http/errors");
const tasksService = require("@/services/tasks/tasks-service");
const {
  resetTasksMock,
  setTasksMockScenario,
  TASKS_MOCK_SCENARIOS,
} = require("@/services/tasks/tasks-service.mock");
const NewTaskScreen = require("../../../app/tasks/new").default;

const CARLOS = Object.freeze({ id: "user-2", name: "Carlos Menezes", roles: ["employee"] });

let renderer;

async function render() {
  mockSession.user = CARLOS;
  await act(async () => {
    renderer = create(React.createElement(NewTaskScreen));
  });
}

const texts = () =>
  renderer.root
    .findAllByType(Text)
    .map((node) => node.props.children)
    .flat()
    .filter((value) => typeof value === "string");

const pressables = (label) =>
  renderer.root.findAll((node) => node.props.accessibilityLabel === label && node.props.onPress);
const field = (label) =>
  renderer.root.findAll((node) => node.type === TextField && node.props.label === label)[0];
const rows = () => renderer.root.findAllByType(ColleagueRow);
const row = (name) => rows().find((node) => node.props.profile.name === name);
const stateCard = () => renderer.root.findAllByType(StateCard)[0];

async function act$(callback) {
  await act(async () => {
    await callback();
  });
}

async function openPicker() {
  await act$(() => pressables("Trocar o responsável")[0].props.onPress());
}

async function choose(name) {
  await act$(() => row(name).props.onPress());
}

async function chooseSelf() {
  await act$(() => pressables("Eu (lembrete), Só você vê · vira um lembrete")[0].props.onPress());
}

async function type(target, value) {
  await act$(() => target.props.onChangeText(value));
}

async function save(label) {
  const target = renderer.root.findAll((node) => node.type === Button && node.props.label === label)[0];
  await act$(() => target.props.onPress());
}

beforeEach(() => {
  jest.restoreAllMocks();
  resetTasksMock();
  clearTaskNotice();
  mockKeySequence = 0;
  router.back.mockClear();
});

afterEach(() => {
  act(() => renderer?.unmount());
});

describe("escolha do responsável", () => {
  it("(cenário 2.1) mostra Eu (lembrete) no topo e os colegas com nome e cargo", async () => {
    await render();
    await openPicker();

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Escolher responsável",
        "Eu (lembrete)",
        "Só você vê · vira um lembrete",
        "Aparecem só colegas ativos da sua propriedade.",
      ]),
    );
    const names = rows().map((node) => node.props.profile.name);
    expect(names).toContain("Fernanda Lima");
    expect(names).not.toContain("Carlos Menezes");
    expect(row("Fernanda Lima").props.profile.jobTitle).toEqual({ name: "Governanta" });
    expect(texts()).toContain(`COLEGAS · ${names.length}`);
  });

  it("mostra a foto quando o servidor devolve photoUrl", async () => {
    const url = "https://arquivos.exemplo/assinada/abc";
    jest.spyOn(tasksService, "listAssigneeOptions").mockResolvedValue({
      items: [{ id: "user-3", name: "Fernanda Lima", jobTitleName: "Governanta", photoUrl: url }],
      pagination: { page: 1, pageSize: 50, totalItems: 1, totalPages: 1 },
    });
    await render();
    await openPicker();

    const avatars = row("Fernanda Lima").findAllByType(Avatar);
    expect(avatars[0].props.uri).toBe(url);
  });

  it("busca pelo nome depois do atraso", async () => {
    const spy = jest.spyOn(tasksService, "listAssigneeOptions");
    await render();
    await openPicker();

    await type(renderer.root.findByType(SearchField), "fern");
    await act$(() => new Promise((resolve) => setTimeout(resolve, 350)));

    expect(spy).toHaveBeenLastCalledWith(
      expect.objectContaining({ search: "fern", page: 1 }),
      expect.anything(),
    );
    expect(rows().map((node) => node.props.profile.name)).toEqual(["Fernanda Lima"]);
    expect(texts()).toContain("RESULTADOS · 1");
  });

  it("(cenário 2.7) lista vazia mostra o estado vazio, que escolhe o lembrete", async () => {
    setTasksMockScenario(TASKS_MOCK_SCENARIOS.EMPTY);
    await render();
    await openPicker();

    expect(stateCard().props.title).toBe("Nenhum colega ativo na propriedade");
    expect(stateCard().props.description).toBe("Você ainda pode criar um lembrete só seu.");
    await act$(() => stateCard().props.action.onPress());

    expect(texts()).toEqual(expect.arrayContaining(["Nova tarefa", "Eu (lembrete)"]));
  });

  it("erro ao carregar mostra Tentar novamente, que carrega de novo", async () => {
    setTasksMockScenario(TASKS_MOCK_SCENARIOS.ERROR);
    await render();
    await openPicker();

    expect(stateCard().props.title).toBe("Não foi possível carregar os colegas");
    expect(stateCard().props.action.label).toBe("Tentar novamente");

    setTasksMockScenario(null);
    await act$(() => stateCard().props.action.onPress());
    expect(rows().length).toBeGreaterThan(0);
  });

  it("Voltar fecha a escolha sem mudar o responsável", async () => {
    await render();
    await openPicker();
    await act$(() => pressables("Voltar")[0].props.onPress());

    expect(texts()).toEqual(expect.arrayContaining(["Nova tarefa", "Eu (lembrete)"]));
  });
});

describe("criar com responsável", () => {
  it("(cenário 2.2) escolher um colega e salvar envia o assigneeId", async () => {
    const spy = jest.spyOn(tasksService, "createTask");
    await render();
    await type(field("TÍTULO"), "Trocar lâmpada do quarto 204");
    await openPicker();
    await choose("Fernanda Lima");

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Fernanda Lima",
        "Governanta",
        "Só você e Fernanda Lima veem esta tarefa.",
      ]),
    );
    await save("Criar tarefa");

    expect(spy.mock.calls[0][0]).toEqual({
      title: "Trocar lâmpada do quarto 204",
      assigneeId: "user-3",
    });
    expect(currentTaskNotice()).toBe("Tarefa enviada para Fernanda Lima.");
    expect(router.back).toHaveBeenCalled();
  });

  it("(cenário 2.5) voltar para Eu (lembrete) não envia o assigneeId", async () => {
    const spy = jest.spyOn(tasksService, "createTask");
    await render();
    await type(field("TÍTULO"), "Ligar para o fornecedor");
    await openPicker();
    await choose("Fernanda Lima");
    await openPicker();
    await chooseSelf();
    await save("Criar lembrete");

    expect(spy.mock.calls[0][0]).toEqual({ title: "Ligar para o fornecedor" });
  });

  it("(cenário 2.8) prazo no passado é aceito com colega", async () => {
    const spy = jest.spyOn(tasksService, "createTask");
    await render();
    await type(field("TÍTULO"), "Consertar o chuveiro do 207");
    await type(field("PRAZO"), "01012020");
    await openPicker();
    await choose("Fernanda Lima");
    await save("Criar tarefa");

    expect(spy.mock.calls[0][0]).toMatchObject({ dueDate: "2020-01-01", assigneeId: "user-3" });
    expect(router.back).toHaveBeenCalled();
  });

  it("o 400 assignee_not_eligible mantém o formulário e reabre a escolha com o aviso", async () => {
    jest.spyOn(tasksService, "createTask").mockRejectedValueOnce(
      new ApiRequestError("Um ou mais campos são inválidos.", {
        status: 400,
        code: "VALIDATION_ERROR",
        details: { field: "assigneeId", reason: "assignee_not_eligible" },
      }),
    );
    await render();
    await type(field("TÍTULO"), "Repor toalhas");
    await openPicker();
    await choose("Fernanda Lima");
    await save("Criar tarefa");

    const notice = "Essa pessoa não pode mais receber a tarefa. Escolha outro colega.";
    expect(texts()).toEqual(expect.arrayContaining(["Escolher responsável", notice]));
    expect(router.back).not.toHaveBeenCalled();

    await chooseSelf();
    expect(field("TÍTULO").props.value).toBe("Repor toalhas");
    expect(texts()).not.toContain(notice);
  });
});
