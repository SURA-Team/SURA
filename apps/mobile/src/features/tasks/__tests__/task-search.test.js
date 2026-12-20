// Busca de tarefas no aplicativo (SPEC-039, T010 e T025; frames TAR 39.01 a 39.09,
// 39.11 e 39.12), sobre o mock: a entrada por Minhas tarefas, a orientação sem
// chamar (1.3), os resultados com o destaque e os grupos (1.1, 1.2 e 1.4), o toque
// que abre o detalhe (1.6), o vazio (1.7), a página seguinte (1.8), a falha, a falta
// de conexão e os filtros de status, responsável e prazo (3.1 a 3.7).
const {
  act,
  ANA,
  apiError,
  BRUNO,
  changeNetwork,
  contextOf,
  createTask,
  goOffline,
  input,
  path,
  press,
  pressable,
  pressHardwareBack,
  render,
  screen,
  setUp,
  tasksService,
  tearDown,
  texts,
  type,
} = require("../test-support/task-screens");
const { FlatList, StyleSheet, Text } = require("react-native");
const Button = require("@/components/ui/Button").default;
const TaskSearchItem = require("@/features/tasks/components/TaskSearchItem").default;
const { TASK_SEARCH_DEBOUNCE_MS } = require("@/features/tasks/search/task-search-model");

jest.setTimeout(30000);

const FIELD = "Buscar no título ou na descrição";
const SEARCH = "/tasks/search";

beforeEach(setUp);
afterEach(tearDown);

/** Espera a pausa da digitação e deixa a resposta do mock chegar. */
async function waitSearch() {
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, TASK_SEARCH_DEBOUNCE_MS + 50));
  });
}

async function search(text) {
  await type(FIELD, text);
  await waitSearch();
}

const results = () => screen().findAllByType(TaskSearchItem);
const resultTitles = () => results().map((node) => node.props.item.title);
const buttonLabeled = (label) =>
  screen()
    .findAllByType(Button)
    .find((node) => node.props.label === label);

/** O texto de um `Text` com partes, como o título com o termo em negrito. */
function textOf(node) {
  const { children } = node.props;
  if (typeof children === "string") return children;

  return [children]
    .flat()
    .map((child) => (typeof child === "string" ? child : child?.props?.children ?? ""))
    .join("");
}

async function done(task, author = ANA) {
  return tasksService.changeTaskStatus(task.id, "done", task.version, contextOf(author));
}

describe("entrada e estados sem resultado", () => {
  it("o campo de Minhas tarefas abre a busca, que começa orientando, sem chamar (TAR 36.01 e 39.01)", async () => {
    const spy = jest.spyOn(tasksService, "searchTasks");
    await render(ANA);

    await press(pressable("Buscar tarefas"));

    expect(path()).toBe(SEARCH);
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Buscar tarefas",
        "Em tudo o que você pode ver, até nas tarefas concluídas antigas.",
        "Busque pelo título ou pela descrição",
        "Digite pelo menos 2 letras ou use um filtro. Maiúsculas e acentos não fazem diferença.",
        "Status",
        "Responsável",
        "Prazo",
      ]),
    );
    expect(input(FIELD).props.autoFocus).toBe(true);
    await waitSearch();
    expect(spy).not.toHaveBeenCalled();
  });

  it("cenário 1.3: uma letra só mostra a orientação e não chama o servidor (TAR 39.06)", async () => {
    const spy = jest.spyOn(tasksService, "searchTasks");
    await render(ANA, [SEARCH]);

    await search("l");

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Digite pelo menos 2 letras",
        "Ou escolha um filtro para buscar sem texto.",
      ]),
    );
    expect(spy).not.toHaveBeenCalled();
  });

  it("um emoji é um caractere só, como no servidor: orienta, sem chamar", async () => {
    const spy = jest.spyOn(tasksService, "searchTasks");
    await render(ANA, [SEARCH]);

    await search("😀");

    expect(texts()).toContain("Digite pelo menos 2 letras");
    expect(spy).not.toHaveBeenCalled();
  });

  it("a falha mostra o aviso com nova tentativa (TAR 39.11)", async () => {
    await createTask({ title: "Trocar lâmpada" });
    const spy = jest
      .spyOn(tasksService, "searchTasks")
      .mockRejectedValueOnce(apiError(503, "SERVICE_UNAVAILABLE"));
    await render(ANA, [SEARCH]);

    await search("lampada");

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Não foi possível buscar agora",
        "Confira sua internet e tente novamente.",
      ]),
    );
    spy.mockRestore();
    await press(buttonLabeled("Tentar novamente"));
    expect(resultTitles()).toEqual(["Trocar lâmpada"]);
  });

  it("sem conexão, a busca fica indisponível, com o aviso (TAR 39.12)", async () => {
    goOffline();
    const spy = jest.spyOn(tasksService, "searchTasks");
    await render(ANA, [SEARCH]);
    await waitSearch();

    expect(texts()).toContain("Sem internet. A busca volta quando a internet voltar.");
    expect(input(FIELD).props.editable).toBe(false);
    expect(pressable("Filtro Status").props.disabled).toBe(true);
    expect(spy).not.toHaveBeenCalled();
  });

  it("sem a permissão de leitura, a tela mostra o acesso negado", async () => {
    const { PERMISSIONS } = require("@/services/permissions/permissions-service");
    // As permissões do apoio vêm de `setUp`; aqui, sem a de leitura.
    jest.spyOn(require("@/hooks/useUserPermissions"), "usePermissionsState").mockReturnValue({
      can: (permission) => permission !== PERMISSIONS.TASKS_READ,
      isLoading: false,
      hasError: false,
      reload: () => {},
    });
    await render(ANA, [SEARCH]);

    expect(texts()).toContain("Você não pode ver tarefas");
    expect(screen().findAll((node) => node.props.accessibilityLabel === FIELD)).toHaveLength(0);
  });
});

describe("resultados", () => {
  it("cenários 1.1, 1.2 e 1.4: o termo sem acento acha, com destaque, abertas antes das concluídas (TAR 39.04)", async () => {
    const received = await createTask(
      { title: "Trocar lâmpada do quarto 204", assigneeId: ANA.id, dueDate: "2099-01-02" },
      BRUNO,
    );
    await createTask({ title: "Comprar lâmpadas para o estoque", dueDate: "2099-01-01" });
    const old = await createTask({ title: "Trocar lâmpada da recepção", assigneeId: BRUNO.id });
    await done(old);
    await createTask({ title: "Repor toalhas" });
    await render(ANA, [SEARCH]);

    await search("LAMPADA");

    expect(resultTitles()).toEqual([
      "Comprar lâmpadas para o estoque",
      "Trocar lâmpada do quarto 204",
      "Trocar lâmpada da recepção",
    ]);
    expect(texts()).toEqual(
      expect.arrayContaining([
        "3 tarefas",
        "Abertas primeiro",
        "ABERTAS · 2",
        "CONCLUÍDAS · 1",
        "Lembrete",
        "Recebida",
        "Enviada",
        "Concluída",
        "A busca procura no título e na descrição, inclusive em tarefas concluídas há mais de 30 dias.",
      ]),
    );
    const title = results()[1].findAllByType(Text)[0];
    expect(textOf(title)).toBe(received.title);
    expect(title.findAllByType(Text).map((node) => node.props.children)).toContain("lâmpada");
  });

  it("cenário 1.6: o resultado abre o detalhe da tarefa", async () => {
    const task = await createTask({ title: "Trocar lâmpada" });
    await render(ANA, [SEARCH]);
    await search("lampada");

    await press(results()[0].findByProps({ accessibilityRole: "button" }));

    expect(path()).toBe(`/tasks/${task.id}`);
  });

  it("cenário 1.7: sem resultado, o vazio diz o que foi buscado (TAR 39.05)", async () => {
    await createTask({ title: "Trocar lâmpada" });
    await render(ANA, [SEARCH]);

    await search("reembolso");

    expect(texts()).toEqual(
      expect.arrayContaining(["Nenhuma tarefa encontrada", "Não há tarefas com “reembolso”."]),
    );
    expect(buttonLabeled("Limpar filtros")).toBeUndefined();
  });

  it("cenário 1.8: rolar traz a página seguinte, sem repetir", async () => {
    for (let index = 0; index < 52; index += 1) {
      await createTask({ title: `Vistoria ${index}` });
    }
    await render(ANA, [SEARCH]);
    await search("vistoria");
    // A lista é virtualizada: conta os itens que ela recebeu, e não os montados.
    const listed = () =>
      screen()
        .findByType(FlatList)
        .props.data.filter((row) => row.item)
        .map((row) => row.item.id);
    expect(listed()).toHaveLength(50);
    expect(texts()).toContain("52 tarefas");

    await act(async () => {
      await screen().findByType(FlatList).props.onEndReached();
    });

    expect(listed()).toHaveLength(52);
    expect(new Set(listed()).size).toBe(52);
  });
});

describe("quando algo muda com a busca aberta", () => {
  const listed = () =>
    screen()
      .findByType(FlatList)
      .props.data.filter((row) => row.item)
      .map((row) => row.item.title);
  const reachEnd = () =>
    act(async () => {
      await screen().findByType(FlatList).props.onEndReached();
    });
  const pagesOf = (spy) => spy.mock.calls.map(([params]) => params.page);

  async function createMany(count) {
    for (let index = 0; index < count; index += 1) {
      await createTask({ title: `Vistoria ${index}` });
    }
  }

  it("na volta do detalhe, a tarefa devolvida sai e a concluída aparece como concluída", async () => {
    const returned = await createTask({ title: "Lâmpada do 204", assigneeId: ANA.id }, BRUNO);
    const finished = await createTask({ title: "Lâmpada do 305" });
    await render(ANA, [SEARCH]);
    await search("lampada");
    expect(resultTitles()).toHaveLength(2);

    await press(results()[0].findByProps({ accessibilityRole: "button" }));
    await tasksService.returnTask(returned.id, "Folga", returned.version, contextOf(ANA));
    await done(finished);
    await pressHardwareBack();

    expect(path()).toBe(SEARCH);
    expect(resultTitles()).toEqual(["Lâmpada do 305"]);
    expect(texts()).toContain("Concluída");
  });

  it("na volta do detalhe, as páginas já carregadas continuam na lista", async () => {
    await createMany(102);
    const spy = jest.spyOn(tasksService, "searchTasks");
    await render(ANA, [SEARCH]);
    await search("vistoria");
    await reachEnd();
    expect(listed()).toHaveLength(100);

    await press(results()[0].findByProps({ accessibilityRole: "button" }));
    spy.mockClear();
    await pressHardwareBack();

    expect(pagesOf(spy)).toEqual([1, 2]);
    expect(listed()).toHaveLength(100);
    await reachEnd();
    expect(listed()).toHaveLength(102);
  });

  it("se a recarga da volta falha, a lista fica, com o aviso, e a nova tentativa traz as páginas", async () => {
    await createMany(102);
    const spy = jest.spyOn(tasksService, "searchTasks");
    await render(ANA, [SEARCH]);
    await search("vistoria");
    await reachEnd();
    await press(results()[0].findByProps({ accessibilityRole: "button" }));
    spy.mockRejectedValueOnce(apiError(503, "SERVICE_UNAVAILABLE"));

    await pressHardwareBack();

    expect(listed()).toHaveLength(100);
    expect(texts()).toContain("Não foi possível atualizar a busca.");
    expect(texts()).not.toContain("Não foi possível buscar agora");
    // Rolar não busca por cima de uma lista que pode estar velha.
    spy.mockClear();
    await reachEnd();
    expect(spy).not.toHaveBeenCalled();
    // O aviso também está no fim, para quem voltou no meio da lista.
    const footer = screen().findByType(FlatList).props.ListFooterComponent;
    expect(footer.props.children.props.message).toBe("Não foi possível atualizar a busca.");

    await press(buttonLabeled("Tentar novamente"));
    await waitSearch();
    expect(pagesOf(spy)).toEqual([1, 2, 3]);
    expect(listed()).toHaveLength(102);
    expect(texts()).not.toContain("Não foi possível atualizar a busca.");
  });

  it("se a recarga da volta é recusada, os resultados saem da tela", async () => {
    await createTask({ title: "Trocar lâmpada" });
    const spy = jest.spyOn(tasksService, "searchTasks");
    await render(ANA, [SEARCH]);
    await search("lampada");
    await press(results()[0].findByProps({ accessibilityRole: "button" }));
    spy.mockRejectedValueOnce(apiError(403, "FORBIDDEN"));

    await pressHardwareBack();

    expect(listed()).toEqual([]);
    expect(texts()).toContain("Você não pode ver tarefas");
  });

  it("se a rede cai na volta, as páginas são recarregadas quando ela volta", async () => {
    await createMany(102);
    const spy = jest.spyOn(tasksService, "searchTasks");
    await render(ANA, [SEARCH]);
    await search("vistoria");
    await reachEnd();
    await press(results()[0].findByProps({ accessibilityRole: "button" }));
    goOffline();
    spy.mockRejectedValueOnce(apiError(0, "NETWORK_ERROR"));
    await pressHardwareBack();
    expect(texts()).toContain("Sem internet. A busca volta quando a internet voltar.");
    spy.mockClear();

    await changeNetwork(true);

    expect(pagesOf(spy)).toEqual([1, 2]);
    expect(listed()).toHaveLength(100);
  });

  it("a página pedida durante a recarga vem depois dela", async () => {
    await createMany(52);
    await render(ANA, [SEARCH]);
    await search("vistoria");
    await press(results()[0].findByProps({ accessibilityRole: "button" }));
    const real = tasksService.searchTasks;
    let release;
    const gate = new Promise((resolve) => {
      release = resolve;
    });
    jest.spyOn(tasksService, "searchTasks").mockImplementationOnce(async (...args) => {
      await gate;
      return real(...args);
    });
    await pressHardwareBack();

    await reachEnd();
    expect(listed()).toHaveLength(50);
    await act(async () => release());
    await waitSearch();

    expect(listed()).toHaveLength(52);
  });

  it("com o aparelho na rede e o servidor fora, a falha fica na tela e não se repete sozinha", async () => {
    await createTask({ title: "Trocar lâmpada" });
    const spy = jest
      .spyOn(tasksService, "searchTasks")
      .mockRejectedValue(apiError(0, "NETWORK_ERROR"));
    await render(ANA, [SEARCH]);

    await search("lampada");
    await waitSearch();

    expect(texts()).toContain("Não foi possível buscar agora");
    expect(texts()).not.toContain("Sem internet. A busca volta quando a internet voltar.");
    expect(input(FIELD).props.editable).toBe(true);
    expect(spy).toHaveBeenCalledTimes(1);
  });

  it("a falha da página seguinte mantém os itens, com nova tentativa", async () => {
    await createMany(52);
    const spy = jest.spyOn(tasksService, "searchTasks");
    await render(ANA, [SEARCH]);
    await search("vistoria");
    spy.mockRejectedValueOnce(apiError(0, "NETWORK_ERROR"));

    await reachEnd();
    await waitSearch();

    expect(pagesOf(spy)).toEqual([1, 2]);
    expect(listed()).toHaveLength(50);
    await press(buttonLabeled("Tentar novamente"));
    expect(listed()).toHaveLength(52);
  });

  it("quando a internet volta, os resultados voltam, com as páginas, numa recarga só", async () => {
    await createMany(102);
    const spy = jest.spyOn(tasksService, "searchTasks");
    await render(ANA, [SEARCH]);
    await search("vistoria");
    await reachEnd();
    spy.mockClear();

    await changeNetwork(false);
    expect(listed()).toEqual([]);
    expect(texts()).toContain("Sem internet. A busca volta quando a internet voltar.");
    expect(spy).not.toHaveBeenCalled();

    await changeNetwork(true);
    expect(listed()).toHaveLength(100);
    expect(pagesOf(spy)).toEqual([1, 2]);
  });
});

describe("filtros", () => {
  async function openFilters() {
    await press(pressable("Filtro Status"));
  }

  it("o voltar do Android na escolha do responsável volta aos filtros, com o rascunho e o texto", async () => {
    await createTask({ title: "Trocar lâmpada" });
    await render(ANA, ["/tasks", SEARCH]);
    await search("lampada");
    await openFilters();
    await press(pressable("A fazer"));
    await press(pressable("Responsável: Todas as pessoas"));
    await waitSearch();
    expect(texts()).toContain("Filtrar por responsável");

    await pressHardwareBack();

    expect(path()).toBe(SEARCH);
    expect(texts()).toContain("Filtros");
    expect(pressable("A fazer").props.accessibilityState.checked).toBe(true);
    expect(input(FIELD).props.value).toBe("lampada");

    await press(buttonLabeled("Aplicar filtros"));
    await pressHardwareBack();
    expect(path()).toBe("/tasks");
  });

  it("cenários 3.1 e 3.6: só o status, sem texto, busca; o chip mostra o valor e o retira (TAR 39.07 e 39.09)", async () => {
    const todo = await createTask({ title: "Repor toalhas" });
    const finished = await createTask({ title: "Repor sabonetes" });
    await done(finished);
    await render(ANA, [SEARCH]);

    await openFilters();
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Filtros",
        "STATUS",
        "RESPONSÁVEL",
        "PRAZO",
        "Escolha uma opção rápida ou um período de datas.",
      ]),
    );
    await press(pressable("A fazer"));
    await press(buttonLabeled("Aplicar filtros"));
    await waitSearch();

    expect(resultTitles()).toEqual([todo.title]);
    expect(texts()).toEqual(expect.arrayContaining(["1 tarefa", "Limpar filtros"]));
    expect(pressable("Filtro Status: A fazer")).toBeDefined();

    await press(pressable("Retirar A fazer"));
    await waitSearch();
    expect(texts()).toContain("Busque pelo título ou pela descrição");
  });

  it("sem conexão, o filtro já escolhido também esmaece e não responde (TAR 39.12)", async () => {
    await createTask({ title: "Vistoria" });
    await render(ANA, [SEARCH]);
    await openFilters();
    await press(pressable("A fazer"));
    await press(buttonLabeled("Aplicar filtros"));
    await waitSearch();
    const opacityOfChip = () => {
      let node = pressable("Filtro Status: A fazer").parent;
      while (StyleSheet.flatten(node.props.style)?.borderRadius !== 999) node = node.parent;
      return StyleSheet.flatten(node.props.style).opacity;
    };
    expect(opacityOfChip()).toBeUndefined();

    await changeNetwork(false);

    expect(opacityOfChip()).toBe(0.5);
    for (const label of ["Filtro Status: A fazer", "Retirar A fazer"]) {
      expect(pressable(label).props.disabled).toBe(true);
      expect(pressable(label).props.accessibilityState).toEqual({ disabled: true });
    }
  });

  it("cenário 3.2: a pessoa escolhida em tela própria filtra a busca (TAR 39.08)", async () => {
    await createTask({ title: "Vistoria para o Bruno", assigneeId: BRUNO.id });
    await createTask({ title: "Vistoria minha" });
    await render(ANA, [SEARCH]);

    await openFilters();
    await press(pressable("Responsável: Todas as pessoas"));
    await waitSearch();
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Filtrar por responsável",
        "Só pessoas responsáveis por tarefas que você pode ver.",
        "Você",
        "Seus lembretes e tarefas recebidas",
      ]),
    );
    const bruno = screen().findAll(
      (node) => node.props.accessibilityRole === "radio" && node.props.onPress,
    )[1];
    const brunoName = bruno.props.accessibilityLabel.split(",")[0];
    await press(bruno);
    expect(pressable(`Responsável: ${brunoName}`)).toBeDefined();

    await press(buttonLabeled("Aplicar filtros"));
    await waitSearch();

    expect(resultTitles()).toEqual(["Vistoria para o Bruno"]);
    expect(pressable(`Filtro Responsável: ${brunoName}`)).toBeDefined();
  });

  it("cenário 3.5: o período inválido não é aplicado, e o válido vira chip", async () => {
    const spy = jest.spyOn(tasksService, "searchTasks");
    await render(ANA, [SEARCH]);

    await openFilters();
    await type("Prazo a partir de, DD/MM/AAAA", "12122099");
    await type("Prazo até, DD/MM/AAAA", "10122099");
    expect(texts()).toContain("A data final não pode ser antes da inicial.");
    expect(buttonLabeled("Aplicar filtros").props.disabled).toBe(true);
    // O leitor de tela diz qual dos dois corrigir.
    const spoken = (label) => {
      const { accessibilityHint, accessibilityState } = input(label).props;
      return [accessibilityState.invalid, accessibilityHint];
    };
    expect(spoken("Prazo a partir de, DD/MM/AAAA")).toEqual([false, undefined]);
    expect(spoken("Prazo até, DD/MM/AAAA")).toEqual([
      true,
      "A data final não pode ser antes da inicial.",
    ]);

    await type("Prazo até, DD/MM/AAAA", "15122099");
    expect(spoken("Prazo até, DD/MM/AAAA")).toEqual([false, undefined]);
    await press(buttonLabeled("Aplicar filtros"));
    await waitSearch();

    expect(pressable("Filtro Prazo: 12/12 a 15/12")).toBeDefined();
    expect(spy.mock.calls.at(-1)[0]).toMatchObject({
      dueFrom: "2099-12-12",
      dueTo: "2099-12-15",
    });
    expect(spy.mock.calls.at(-1)[0]).not.toHaveProperty("due");
  });

  it("cenário 3.7: filtros sem resultado mostram o vazio com Limpar filtros", async () => {
    await createTask({ title: "Repor toalhas" });
    await render(ANA, [SEARCH]);
    await openFilters();
    await press(pressable("Devolvida"));
    await press(buttonLabeled("Aplicar filtros"));
    await search("toalhas");

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Nenhuma tarefa encontrada",
        "Não há tarefas com “toalhas” no status Devolvida.",
      ]),
    );

    await press(buttonLabeled("Limpar filtros"));
    await waitSearch();
    expect(resultTitles()).toEqual(["Repor toalhas"]);
  });
});

describe("filtro de status no mock", () => {
  it("A fazer não traz a devolvida, que é opção própria (spec.md, Devolvida)", async () => {
    const { tasksMock } = require("../test-support/task-screens");
    const todo = await createTask({ title: "Repor sabonetes", assigneeId: BRUNO.id });
    const returned = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await tasksMock.returnTask(returned.id, "Folga", returned.version, contextOf(BRUNO));

    const idsOf = async (status) =>
      (await tasksMock.searchTasks({ status }, contextOf(ANA))).items.map((item) => item.id).sort();

    expect(await idsOf(["todo"])).toEqual([todo.id]);
    expect(await idsOf(["returned"])).toEqual([returned.id]);
    expect(await idsOf(["todo", "returned"])).toEqual([todo.id, returned.id].sort());
  });
});
