// Devolver a tarefa recebida (SPEC-036, T061; frames TAR 36.21 a 36.24), sobre o mock:
// os cenários 4.1 a 4.5 e 4.7, a recusa (404 e 412) e a falta de conexão. O 4.6, do
// histórico, é do servidor (T054).
const {
  act,
  ANA,
  apiError,
  badgeLabel,
  BRUNO,
  button,
  buttons,
  CHANGED_MESSAGE,
  contextOf,
  createTask,
  detailPath,
  editElsewhere,
  goOffline,
  input,
  items,
  OTHER_ID,
  path,
  press,
  pressable,
  render,
  screen,
  setUp,
  tasksMock,
  tasksService,
  tearDown,
  texts,
  titles,
  type,
  UNAVAILABLE_MESSAGE,
} = require("../test-support/task-screens");
const { StyleSheet, Text } = require("react-native");
const AssigneePicker = require("@/features/tasks/components/AssigneePicker").default;
const ReturnTaskSheet = require("@/features/tasks/components/ReturnTaskSheet").default;
const { currentTaskNotice, currentTaskNoticeDetails } = require("@/features/tasks/task-notice");
const { rememberedTask } = require("@/features/tasks/task-cache");
const { fontVariants } = require("@/theme");

jest.setTimeout(20000);

const REASON = "Estou sem escada no turno da noite.";
const REQUIRED = "Escreva o motivo para devolver.";
const OPEN = "Devolver a quem criou";
const CONFIRM = "Devolver tarefa";

let returnTask;

const isSheetOpen = () => screen().findAllByType(ReturnTaskSheet).length > 0;

const createReceived = () => createTask({ title: "Trocar lâmpada", assigneeId: BRUNO.id });

/** Uma tarefa de Ana que Bruno devolveu fora da tela. */
async function createReturned() {
  const task = await createReceived();
  await tasksMock.returnTask(task.id, REASON, task.version, contextOf(BRUNO));

  return tasksMock.getTask(task.id, contextOf(ANA));
}

/** Abre o detalhe de Bruno com a folha e o motivo digitado. */
async function openSheet(task, reason = REASON) {
  await render(BRUNO, ["/tasks", detailPath(task)]);
  await press(button(OPEN));
  if (reason) await type("MOTIVO", reason);
}

beforeEach(() => {
  setUp();
  returnTask = jest.spyOn(tasksService, "returnTask");
});

afterEach(tearDown);

describe("devolver, na conta do responsável", () => {
  it("(cenário 4.1) com motivo, avisa, volta para a lista e sai de Recebidas", async () => {
    const task = await createReceived();
    const { name } = (await tasksMock.getTask(task.id, contextOf(BRUNO))).createdBy;
    await render(BRUNO);
    expect(titles()).toEqual(["Trocar lâmpada"]);
    await press(pressable("Trocar lâmpada"));
    await press(button(OPEN));
    expect(texts()).toEqual(
      expect.arrayContaining([
        `Devolver a ${name}`,
        `A tarefa volta para quem criou e sai da sua lista. ${name} vai ver o motivo.`,
        "MOTIVO",
      ]),
    );

    await type("MOTIVO", `  ${REASON}  `);
    await press(button(CONFIRM));

    expect(returnTask).toHaveBeenCalledTimes(1);
    expect(returnTask).toHaveBeenCalledWith(task.id, REASON, task.version, contextOf(BRUNO));
    expect(path()).toBe("/tasks");
    expect(titles()).toEqual([]);
    // Sem internet, o aviso antigo dela não abre mais os últimos dados (SPEC-037, TAR 37.06).
    expect(rememberedTask(BRUNO.id, task.id)).toBeNull();
    // TAR 36.23: acima da barra "Nova tarefa", com o destaque do aviso das tarefas.
    expect(currentTaskNoticeDetails()).toMatchObject({
      message: `Tarefa devolvida para ${name}.`,
      bottom: 89,
      isProminent: true,
    });
  });

  it("os botões da folha usam a letra do frame (TAR 36.21)", async () => {
    await openSheet(await createReceived());

    for (const label of [CONFIRM, "Cancelar"]) {
      expect(StyleSheet.flatten(button(label).findByType(Text).props.style)).toMatchObject({
        ...fontVariants.inter.semiBold,
        fontSize: 16,
        lineHeight: 20,
      });
    }
  });

  it.each([
    ["vazio", ""],
    ["só com espaços", "   "],
  ])("(cenário 4.2) motivo %s mostra o aviso no campo, sem chamada", async (_, reason) => {
    const task = await createReceived();
    await openSheet(task, reason);

    await press(button(CONFIRM));

    expect(returnTask).not.toHaveBeenCalled();
    expect(texts()).toContain(REQUIRED);
    expect(input("MOTIVO").props.accessibilityState.invalid).toBe(true);
    expect(path()).toBe(detailPath(task));

    await type("MOTIVO", REASON);
    expect(texts()).not.toContain(REQUIRED);
  });

  it("(cenário 4.2) o 400 do servidor também aparece no campo", async () => {
    await openSheet(await createReceived());
    returnTask.mockRejectedValueOnce(
      apiError(400, "VALIDATION_ERROR", { field: "reason", reason: "required" }),
    );

    await press(button(CONFIRM));

    expect(texts()).toContain(REQUIRED);
    expect(input("MOTIVO").props.value).toBe(REASON);
  });

  it("(cenário 4.7) no lembrete não há Devolver", async () => {
    const task = await createTask({ title: "Comprar pilhas" });
    await render(ANA, ["/tasks", detailPath(task)]);

    expect(texts()).toContain("Lembrete · só você vê");
    expect(button(OPEN)).toBeUndefined();
  });

  it("quem criou não vê Devolver, nem o responsável da concluída", async () => {
    const task = await createReceived();
    await render(ANA, ["/tasks", detailPath(task)]);
    expect(button(OPEN)).toBeUndefined();

    await render(BRUNO, ["/tasks", detailPath(task)]);
    expect(button(OPEN)).toBeDefined();
    await press(button("Concluir tarefa"));
    expect(button(OPEN)).toBeUndefined();
  });

  it("cancelar e tocar fora fecham a folha, e a nova abertura começa sem motivo", async () => {
    await openSheet(await createReceived());
    await press(button("Cancelar"));
    expect(isSheetOpen()).toBe(false);

    await press(button(OPEN));
    expect(input("MOTIVO").props.value).toBe("");
    await press(pressable("Fechar"));
    expect(isSheetOpen()).toBe(false);
    expect(returnTask).not.toHaveBeenCalled();
  });

  it("enquanto envia, tudo fica indisponível, e o toque duplo não repete", async () => {
    await openSheet(await createReceived());
    let finish;
    returnTask.mockImplementation(() => new Promise((resolve) => (finish = resolve)));

    const { onPress } = button(CONFIRM).props;
    await act(async () => {
      onPress();
      onPress();
    });

    expect(returnTask).toHaveBeenCalledTimes(1);
    expect(button("Devolvendo…").props.disabled).toBe(true);
    expect(button("Cancelar").props.disabled).toBe(true);
    expect(input("MOTIVO").props.editable).toBe(false);
    // Sair não desfaz a devolução: a folha espera a resposta.
    await press(pressable("Fechar"));
    expect(isSheetOpen()).toBe(true);

    await act(async () => finish());
    expect(path()).toBe("/tasks");
  });

  it("412 fecha a folha e mostra a tarefa atualizada, com o aviso (TAR 36.15)", async () => {
    const task = await createReceived();
    await openSheet(task);
    await editElsewhere(task, { title: "Trocar duas lâmpadas" });

    await press(button(CONFIRM));

    expect(isSheetOpen()).toBe(false);
    expect(path()).toBe(detailPath(task));
    expect(texts()).toEqual(expect.arrayContaining(["Trocar duas lâmpadas", CHANGED_MESSAGE]));

    // A nova tentativa parte da versão nova.
    await press(button(OPEN));
    await type("MOTIVO", REASON);
    await press(button(CONFIRM));
    expect(path()).toBe("/tasks");
  });

  it("404 avisa que a tarefa não está disponível e volta para a lista", async () => {
    const task = await createReceived();
    await openSheet(task);
    await editElsewhere(task, { assigneeId: OTHER_ID });

    await press(button(CONFIRM));

    expect(path()).toBe("/tasks");
    expect(currentTaskNotice()).toBe(UNAVAILABLE_MESSAGE);
  });

  it("sem conexão, devolver fica indisponível com o aviso, e o motivo continua", async () => {
    await openSheet(await createReceived());
    goOffline();
    returnTask.mockRejectedValueOnce(apiError(0, "NETWORK_ERROR"));

    await press(button(CONFIRM));

    expect(button(CONFIRM).props.disabled).toBe(true);
    expect(input("MOTIVO").props.value).toBe(REASON);
    expect(texts()).toContain(
      "Sem internet. Devolver volta quando a internet voltar. O motivo continua aqui.",
    );

    // TAR 36.16: a barra do detalhe também fica indisponível.
    await press(button("Cancelar"));
    expect(button(OPEN).props.disabled).toBe(true);
    expect(texts()).toContain(
      "Sem internet. Concluir, mudar o status e devolver voltam quando a internet voltar.",
    );
  });

  it("a falha do servidor mantém o motivo e aceita nova tentativa", async () => {
    await openSheet(await createReceived());
    returnTask.mockRejectedValueOnce(apiError(503, "SERVICE_UNAVAILABLE"));

    await press(button(CONFIRM));

    expect(texts()).toContain(
      "Não foi possível devolver a tarefa. O motivo continua aqui. Tente novamente.",
    );
    expect(input("MOTIVO").props.value).toBe(REASON);

    await press(button(CONFIRM));
    expect(path()).toBe("/tasks");
  });

  it("sem o nome de quem criou, a folha e o aviso dizem quem criou", async () => {
    const task = await createReceived();
    jest
      .spyOn(tasksService, "getTask")
      .mockResolvedValue({ ...task, assignee: undefined, createdBy: undefined });
    await openSheet(task);
    expect(texts()).toContain(
      "A tarefa volta para quem criou e sai da sua lista. Quem criou vai ver o motivo.",
    );

    await press(button(CONFIRM));
    expect(currentTaskNotice()).toBe("Tarefa devolvida para quem criou.");
  });
});

describe("devolvida, na conta de quem criou", () => {
  it("(cenário 4.1) aparece em Enviadas com a marca, e o detalhe mostra o motivo", async () => {
    const task = await createReturned();
    const { name } = task.returnInfo.returnedBy;
    await render(ANA);
    await press(pressable("Enviadas"));
    expect(titles()).toEqual(["Trocar lâmpada"]);
    expect(texts()).toEqual(expect.arrayContaining(["Devolvida", `Devolvida por ${name}`]));

    await press(pressable("Trocar lâmpada"));

    expect(badgeLabel()).toBe("Devolvida");
    expect(texts()).toEqual(
      expect.arrayContaining(["Enviada", "Sem responsável", `${name} devolveu: “${REASON}”`]),
    );
    expect(texts().some((text) => / · Devolvida hoje às \d\d:\d\d$/.test(text))).toBe(true);
    // TAR 36.24: as duas ações, nesta ordem, sem Editar.
    expect(buttons().map((node) => node.props.label)).toEqual([
      "Atribuir a outra pessoa",
      "Concluir tarefa",
    ]);
  });

  it("(cenário 4.3) atribuir a outro colega abre a escolha e tira a marca", async () => {
    const task = await createReturned();
    await render(ANA);
    await press(pressable("Enviadas"));
    await press(pressable("Trocar lâmpada"));

    await press(button("Atribuir a outra pessoa"));
    const picker = screen().findByType(AssigneePicker);
    expect(picker.props.hasNoSelection).toBe(true);
    const { items: options } = await tasksService.listAssigneeOptions({}, contextOf(ANA));
    const other = options.find((option) => option.id === OTHER_ID);
    await act(async () => picker.props.onSelect(other));
    await press(button("Salvar alterações"));

    expect(path()).toBe(detailPath(task));
    expect(badgeLabel()).toBe("A fazer");
    expect(texts()).toContain(other.name);
    expect(texts().some((text) => text.includes(REASON))).toBe(false);
    expect(button("Atribuir a outra pessoa")).toBeUndefined();
    expect(button("Editar")).toBeDefined();

    await press(pressable("Voltar"));
    expect(items()[0].props.item.returned).toBe(false);
    expect(texts()).toContain(`Para ${other.name}`);
    expect(texts()).not.toContain("Devolvida");
  });

  it("(cenário 4.4) escolher a si mesmo transforma a devolvida em lembrete", async () => {
    const task = await createReturned();
    await render(ANA, ["/tasks", detailPath(task)]);

    await press(button("Atribuir a outra pessoa"));
    await act(async () => screen().findByType(AssigneePicker).props.onSelect(null));
    await press(button("Salvar alterações"));

    expect(texts()).toContain("Lembrete · só você vê");
    expect(texts().some((text) => text.includes(REASON))).toBe(false);
  });

  it("voltar da escolha sem escolher não muda a tarefa", async () => {
    const task = await createReturned();
    const updateTask = jest.spyOn(tasksService, "updateTask");
    await render(ANA, ["/tasks", detailPath(task)]);

    await press(button("Atribuir a outra pessoa"));
    await press(pressable("Voltar"));
    expect(texts()).toContain("Sem responsável");
    await press(button("Salvar alterações"));

    expect(updateTask).not.toHaveBeenCalled();
    expect(badgeLabel()).toBe("Devolvida");
  });

  it("(cenário 4.5) concluída sem atribuir, segue marcada, e o detalhe só tem Reabrir", async () => {
    const task = await createReturned();
    const note = `${task.returnInfo.returnedBy.name} devolveu: “${REASON}”`;
    await render(ANA);
    await press(pressable("Enviadas"));
    await press(pressable("Trocar lâmpada"));

    await press(button("Concluir tarefa"));

    expect(badgeLabel()).toBe("Concluída");
    expect(texts()).toContain(note);
    expect(buttons().map((node) => node.props.label)).toEqual(["Reabrir"]);

    await press(pressable("Voltar"));
    expect(titles()).toEqual([]);
    await press(pressable("Concluídas"));
    expect(titles()).toEqual(["Trocar lâmpada"]);
    expect(badgeLabel()).toBe("Devolvida");
  });

  it("offline, atribuir e concluir ficam indisponíveis", async () => {
    const task = await createReturned();
    await render(ANA, ["/tasks", detailPath(task)]);
    goOffline();
    jest
      .spyOn(tasksService, "changeTaskStatus")
      .mockRejectedValueOnce(apiError(0, "NETWORK_ERROR"));

    await press(button("Concluir tarefa"));

    expect(texts()).toContain("Sem internet. Concluir e atribuir voltam quando a internet voltar.");
    expect(button("Atribuir a outra pessoa").props.disabled).toBe(true);
    expect(button("Concluir tarefa").props.disabled).toBe(true);
  });
});
