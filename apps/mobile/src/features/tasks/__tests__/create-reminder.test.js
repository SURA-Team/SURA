// Tela "Nova tarefa" na história 1 (SPEC-035, T044): só título salva, mostra o
// aviso flutuante e volta (cenários 1.1 e 1.5); descrição e prazo, com e sem
// hora (1.2); título vazio mantém o resto (1.3); prazo no passado (35.04); toque
// duplo; erro do servidor e falta de conexão mantêm o que foi digitado e a nova
// tentativa usa a mesma chave; sem permissão (35.21).
//
// O app usa `react-test-renderer` nos testes de tela; a React Native Testing
// Library citada na T044 não é dependência do projeto.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null };
const mockPermissions = { can: true, isLoading: false, hasError: false };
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
    can: () => mockPermissions.can,
    isLoading: mockPermissions.isLoading,
    hasError: mockPermissions.hasError,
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
const Button = require("@/components/ui/Button").default;
const StateCard = require("@/components/ui/StateCard").default;
const TextField = require("@/components/ui/TextField").default;
const TaskNoticeHost = require("@/features/tasks/components/TaskNoticeHost").default;
const { clearTaskNotice, currentTaskNotice } = require("@/features/tasks/task-notice");
const { ApiRequestError } = require("@/services/http/errors");
const { isOnline } = require("@/services/network/network-service");
const tasksService = require("@/services/tasks/tasks-service");
const { resetTasksMock } = require("@/services/tasks/tasks-service.mock");
const { forgetMyName } = require("@/services/users/my-name");
const usersService = require("@/services/users/users-service");
const NewTaskScreen = require("../../../app/tasks/new").default;

// Como na sessão, que não traz o nome: ele vem do perfil.
const ANA = Object.freeze({ id: "user-2", roles: ["employee"] });

let renderer;

async function render(user = ANA) {
  mockSession.user = user;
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

const field = (label) => renderer.root.findAll((node) => node.type === TextField && node.props.label === label)[0];
const dateField = () => renderer.root.find((node) => node.type === TextField && node.props.label === "PRAZO");
const timeField = () =>
  renderer.root.find((node) => node.type === TextField && node.props.accessibilityLabel === "Hora do prazo, HH:MM");
const button = (label) => renderer.root.findAll((node) => node.type === Button && node.props.label === label)[0];

async function type(target, value) {
  await act(async () => {
    target.props.onChangeText(value);
  });
}

async function press(label) {
  await act(async () => {
    await button(label).props.onPress();
  });
}

function pad(value) {
  return String(value).padStart(2, "0");
}

function dateText(date) {
  return `${pad(date.getDate())}/${pad(date.getMonth() + 1)}/${date.getFullYear()}`;
}

beforeEach(() => {
  jest.restoreAllMocks();
  resetTasksMock();
  forgetMyName();
  clearTaskNotice();
  mockKeySequence = 0;
  Object.assign(mockPermissions, { can: true, isLoading: false, hasError: false });
  isOnline.mockImplementation(async () => true);
  router.back.mockClear();
});

afterEach(() => {
  act(() => renderer?.unmount());
});

describe("criar o lembrete", () => {
  it("o avatar de \"Eu (lembrete)\" tem as iniciais de quem entrou (AJUSTE-033)", async () => {
    jest.spyOn(usersService, "getMyProfile").mockResolvedValue({ id: ANA.id, name: "Ana Souza" });
    await render();

    expect(texts()).toEqual(expect.arrayContaining(["AS", "Eu (lembrete)"]));
  });

  it("sem o nome, o avatar de quem cria usa as iniciais de \"Eu\"", async () => {
    jest.spyOn(usersService, "getMyProfile").mockRejectedValue(new Error("fora do ar"));
    await render();

    expect(texts()).toEqual(expect.arrayContaining(["E", "Eu (lembrete)"]));
  });

  it("(cenários 1.1 e 1.5) só com título salva, mostra o aviso e volta", async () => {
    const spy = jest.spyOn(tasksService, "createTask");
    await render();

    expect(texts()).toEqual(expect.arrayContaining(["Nova tarefa", "Eu (lembrete)", "Só você vê"]));
    await type(field("TÍTULO"), "Conferir o estoque de amenities");
    await press("Criar lembrete");

    expect(spy).toHaveBeenCalledWith(
      { title: "Conferir o estoque de amenities" },
      "chave-1",
      { roles: ANA.roles, userId: ANA.id },
    );
    await expect(spy.mock.results[0].value).resolves.toMatchObject({
      reminder: true,
      assigneeId: ANA.id,
      status: "todo",
    });
    expect(currentTaskNotice()).toBe("Lembrete criado.");
    expect(router.back).toHaveBeenCalledTimes(1);
  });

  it("o aviso flutuante aparece por cima da navegação", async () => {
    let host;
    await act(async () => {
      host = create(React.createElement(TaskNoticeHost));
    });
    await render();
    await type(field("TÍTULO"), "Repor toalhas");
    await press("Criar lembrete");

    expect(host.root.findAllByType(Text).map((node) => node.props.children)).toContain(
      "Lembrete criado.",
    );
    act(() => host.unmount());
  });

  it.each([
    ["13:00", { dueDate: "2099-12-05", dueTime: "13:00" }],
    ["", { dueDate: "2099-12-05" }],
  ])("(cenário 1.2) envia descrição e prazo, com hora %j", async (time, due) => {
    const spy = jest.spyOn(tasksService, "createTask");
    await render();

    await type(field("TÍTULO"), "Revisar a escala");
    await type(field("DESCRIÇÃO"), "Folgas de dezembro");
    await type(dateField(), "05122099");
    await type(timeField(), time.replace(":", ""));
    expect(dateField().props.value).toBe("05/12/2099");
    await press("Criar lembrete");

    expect(spy.mock.calls[0][0]).toEqual({
      title: "Revisar a escala",
      description: "Folgas de dezembro",
      ...due,
    });
  });

  it("o título é de uma linha: a quebra vira espaço", async () => {
    await render();

    await type(field("TÍTULO"), "Conferir\no cofre");

    expect(field("TÍTULO").props.value).toBe("Conferir o cofre");
  });
});

describe("validação no campo", () => {
  it("(cenário 1.3) título vazio mostra o aviso no campo e mantém descrição e prazo", async () => {
    const spy = jest.spyOn(tasksService, "createTask");
    await render();

    await type(field("TÍTULO"), "   ");
    await type(field("DESCRIÇÃO"), "Folgas de dezembro");
    await type(dateField(), "05122099");
    await press("Criar lembrete");

    expect(spy).not.toHaveBeenCalled();
    expect(field("TÍTULO").props.error).toBe("Digite um título para a tarefa.");
    expect(field("DESCRIÇÃO").props.value).toBe("Folgas de dezembro");
    expect(dateField().props.value).toBe("05/12/2099");
  });

  it.each([
    ["31022026", "", "dueDate", "Data inválida. Use DD/MM/AAAA."],
    ["05122099", "2400", "dueTime", "Hora inválida. Use HH:MM."],
    ["", "1400", "dueTime", "Informe a data do prazo para usar a hora."],
  ])("recusa data %s com hora %s", async (date, time, target, message) => {
    const spy = jest.spyOn(tasksService, "createTask");
    await render();

    await type(field("TÍTULO"), "Abrir o caixa");
    await type(dateField(), date);
    await type(timeField(), time);
    await press("Criar lembrete");

    expect(spy).not.toHaveBeenCalled();
    const fieldWithError = target === "dueDate" ? dateField() : timeField();
    expect(fieldWithError.props.error).toBe(message);
  });

  it("hora fica acinzentada até haver data (frame 35.01)", async () => {
    await render();

    expect(timeField().props.disabled).toBe(true);

    await type(dateField(), "05122099");

    expect(timeField().props.disabled).toBe(false);
  });
});

describe("prazo no passado (frame 35.04)", () => {
  const pastDue = "Esse prazo já passou. A tarefa vai ser criada como atrasada.";

  it("data de ontem mostra o aviso e salva normalmente", async () => {
    const spy = jest.spyOn(tasksService, "createTask");
    const yesterday = new Date();
    yesterday.setDate(yesterday.getDate() - 1);
    await render();

    await type(field("TÍTULO"), "Registrar a troca de turno de ontem");
    await type(dateField(), dateText(yesterday));
    expect(texts()).toContain(pastDue);
    await press("Criar lembrete");

    expect(spy).toHaveBeenCalledTimes(1);
    await expect(spy.mock.results[0].value).resolves.toMatchObject({ overdue: true });
  });

  it("hoje com hora que já passou mostra o aviso; hoje sem hora não", async () => {
    const now = new Date();
    await render();
    await type(dateField(), dateText(now));

    expect(texts()).not.toContain(pastDue);

    // À meia-noite em ponto ainda não existe hora passada no dia.
    if (now.getHours() === 0 && now.getMinutes() === 0) return;
    await type(timeField(), "0000");
    expect(texts()).toContain(pastDue);
  });
});

describe("envio", () => {
  it("toque duplo em salvar chama createTask uma vez", async () => {
    let finish;
    const spy = jest
      .spyOn(tasksService, "createTask")
      .mockImplementation(() => new Promise((resolve) => (finish = resolve)));
    await render();
    await type(field("TÍTULO"), "Repor toalhas");

    await act(async () => {
      button("Criar lembrete").props.onPress();
      button("Criar lembrete").props.onPress();
    });
    expect(button("Criar lembrete").props.loading).toBe(true);
    await act(async () => finish({ id: "t-1" }));

    expect(spy).toHaveBeenCalledTimes(1);
  });

  it("erro do servidor mantém o formulário e a nova tentativa usa a mesma chave", async () => {
    const spy = jest
      .spyOn(tasksService, "createTask")
      .mockRejectedValueOnce(new ApiRequestError("x", { status: 503, code: "SERVICE_UNAVAILABLE" }));
    await render();
    await type(field("TÍTULO"), "Repor toalhas");
    await type(field("DESCRIÇÃO"), "Andar 2");

    await press("Criar lembrete");

    expect(texts()).toContain("Não foi possível criar a tarefa. O que você preencheu continua aqui.");
    expect(field("TÍTULO").props.value).toBe("Repor toalhas");
    expect(field("DESCRIÇÃO").props.value).toBe("Andar 2");
    expect(router.back).not.toHaveBeenCalled();

    await press("Tentar novamente");

    expect(spy).toHaveBeenCalledTimes(2);
    expect(spy.mock.calls[1][1]).toBe(spy.mock.calls[0][1]);
    expect(router.back).toHaveBeenCalledTimes(1);
  });

  it("sem conexão ao abrir, criar fica indisponível com o aviso", async () => {
    isOnline.mockImplementation(async () => false);
    await render();

    expect(texts()).toContain(
      "Sem internet. Você pode continuar preenchendo. Criar volta quando a internet voltar.",
    );
    expect(button("Criar lembrete").props.disabled).toBe(true);
  });

  it("falta de conexão ao salvar mantém o que foi digitado e a nova tentativa usa a mesma chave", async () => {
    const spy = jest
      .spyOn(tasksService, "createTask")
      .mockRejectedValueOnce(new ApiRequestError("x", { status: 0, code: "NETWORK_ERROR" }));
    await render();
    await type(field("TÍTULO"), "Repor toalhas");
    isOnline.mockImplementation(async () => false);

    await press("Criar lembrete");

    expect(button("Criar lembrete").props.disabled).toBe(true);
    expect(field("TÍTULO").props.value).toBe("Repor toalhas");

    // A conexão volta: a próxima conferência libera o botão.
    isOnline.mockImplementation(async () => true);
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 3200));
    });
    expect(button("Criar lembrete").props.disabled).toBe(false);
    await press("Criar lembrete");

    expect(spy).toHaveBeenCalledTimes(2);
    expect(spy.mock.calls[1][1]).toBe(spy.mock.calls[0][1]);
  });

  it("o 400 do servidor volta ao campo", async () => {
    jest.spyOn(tasksService, "createTask").mockRejectedValueOnce(
      new ApiRequestError("x", {
        status: 400,
        code: "VALIDATION_ERROR",
        details: { field: "title", reason: "required" },
      }),
    );
    await render();
    await type(field("TÍTULO"), "Repor toalhas");

    await press("Criar lembrete");

    expect(field("TÍTULO").props.error).toBe("Digite um título para a tarefa.");
  });
});

describe("sem permissão (frame 35.21)", () => {
  const forbiddenTitle = "Você não pode criar tarefas";

  it("sem tasks.tasks.create, mostra o aviso de acesso negado sem o formulário", async () => {
    mockPermissions.can = false;
    await render();

    expect(renderer.root.findByType(StateCard).props.title).toBe(forbiddenTitle);
    expect(renderer.root.findAllByType(TextField)).toHaveLength(0);
  });

  it("o 403 do servidor mostra o mesmo aviso", async () => {
    jest.spyOn(tasksService, "createTask").mockRejectedValueOnce(
      new ApiRequestError("x", {
        status: 403,
        code: "FORBIDDEN",
        details: { requiredPermission: "tasks.tasks.create" },
      }),
    );
    await render();
    await type(field("TÍTULO"), "Repor toalhas");

    await press("Criar lembrete");

    expect(renderer.root.findByType(StateCard).props.title).toBe(forbiddenTitle);
  });
});
