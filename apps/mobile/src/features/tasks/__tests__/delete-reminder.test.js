// Excluir o lembrete (SPEC-036, T068; frames TAR 36.25 e 36.26), sobre o mock: os
// cenários 5.1 a 5.3, a recusa (404 e 412) e a falta de conexão. A guarda do histórico
// (5.1) e a recusa na API (5.3) são do servidor (T063 e T064).
const {
  act,
  ANA,
  apiError,
  BRUNO,
  button,
  buttons,
  CHANGED_MESSAGE,
  contextOf,
  createTask,
  detailPath,
  editElsewhere,
  goOffline,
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
  UNAVAILABLE_MESSAGE,
} = require("../test-support/task-screens");
const AppModal = require("@/components/ui/AppModal").default;
const { currentTaskNotice, currentTaskNoticeDetails } = require("@/features/tasks/task-notice");

jest.setTimeout(20000);

const CONFIRM = "Sim, excluir";

let deleteTask;

const isConfirming = () => screen().findByType(AppModal).props.visible;

/** Abre o detalhe do lembrete de Ana com a confirmação. */
async function openConfirmation(task) {
  await render(ANA, ["/tasks", detailPath(task)]);
  await press(button("Excluir"));
}

beforeEach(() => {
  setUp();
  deleteTask = jest.spyOn(tasksService, "deleteTask");
});

afterEach(tearDown);

it("(cenário 5.1) confirmar exclui, avisa, e o lembrete sai de Lembretes", async () => {
  const task = await createTask({ title: "Comprar pilhas" });
  await createTask({ title: "Organizar a escala" });
  await render(ANA);
  await press(pressable("Lembretes"));
  await press(pressable("Comprar pilhas"));
  expect(buttons().map((node) => node.props.label)).toEqual([
    "Concluir lembrete",
    "Editar",
    "Excluir",
  ]);

  await press(button("Excluir"));
  expect(texts()).toEqual(
    expect.arrayContaining([
      "Excluir este lembrete?",
      "Ele sai das suas tarefas e não volta. Para tarefas de colegas, use concluir ou devolver.",
    ]),
  );
  expect(deleteTask).not.toHaveBeenCalled();
  await press(button(CONFIRM));

  expect(deleteTask).toHaveBeenCalledTimes(1);
  expect(deleteTask).toHaveBeenCalledWith(task.id, task.version, contextOf(ANA));
  expect(path()).toBe("/tasks");
  expect(titles()).toEqual(["Organizar a escala"]);
  expect(currentTaskNoticeDetails()).toMatchObject({
    message: "Lembrete excluído.",
    bottom: 89,
    isProminent: true,
  });
});

it("(cenário 5.1) o lembrete concluído também pode ser excluído (FR-010)", async () => {
  const task = await createTask({ title: "Comprar pilhas" });
  await tasksMock.changeTaskStatus(task.id, "done", task.version, contextOf(ANA));
  await render(ANA, ["/tasks", detailPath(task)]);
  expect(buttons().map((node) => node.props.label)).toEqual(["Reabrir", "Excluir"]);

  await press(button("Excluir"));
  await press(button(CONFIRM));

  expect(path()).toBe("/tasks");
  expect(currentTaskNotice()).toBe("Lembrete excluído.");
});

it("(cenário 5.2) cancelar não chama nada, e o lembrete continua", async () => {
  const task = await createTask({ title: "Comprar pilhas" });
  await openConfirmation(task);
  expect(isConfirming()).toBe(true);

  await press(button("Cancelar"));

  expect(isConfirming()).toBe(false);
  expect(deleteTask).not.toHaveBeenCalled();
  expect(path()).toBe(detailPath(task));
  expect(texts()).toContain("Comprar pilhas");
});

it("(cenário 5.3) na tarefa atribuída e na devolvida não há Excluir", async () => {
  const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
  for (const user of [ANA, BRUNO]) {
    await render(user, ["/tasks", detailPath(task)]);
    expect(button("Concluir tarefa")).toBeDefined();
    expect(button("Excluir")).toBeUndefined();
  }

  await tasksMock.returnTask(task.id, "Folga", task.version, contextOf(BRUNO));
  await render(ANA, ["/tasks", detailPath(task)]);
  expect(button("Atribuir a outra pessoa")).toBeDefined();
  expect(button("Excluir")).toBeUndefined();
});

it("enquanto exclui, o toque duplo não repete, e cancelar fica indisponível", async () => {
  await openConfirmation(await createTask({ title: "Comprar pilhas" }));
  let finish;
  deleteTask.mockImplementation(() => new Promise((resolve) => (finish = resolve)));

  const { onPress } = button(CONFIRM).props;
  await act(async () => {
    onPress();
    onPress();
  });

  expect(deleteTask).toHaveBeenCalledTimes(1);
  expect(button(CONFIRM).props).toMatchObject({ loading: true, loadingLabel: "Excluindo…" });
  expect(button("Cancelar").props.disabled).toBe(true);

  await act(async () => finish());
  expect(path()).toBe("/tasks");
});

it("412 fecha a confirmação e mostra o lembrete atualizado, com o aviso", async () => {
  const task = await createTask({ title: "Comprar pilhas" });
  await openConfirmation(task);
  await editElsewhere(task, { title: "Comprar pilhas AA" });

  await press(button(CONFIRM));

  expect(isConfirming()).toBe(false);
  expect(path()).toBe(detailPath(task));
  expect(texts()).toEqual(expect.arrayContaining(["Comprar pilhas AA", CHANGED_MESSAGE]));
});

it("404 avisa que não está mais disponível e volta para a lista", async () => {
  const task = await createTask({ title: "Comprar pilhas" });
  await openConfirmation(task);
  await tasksMock.deleteTask(task.id, task.version, contextOf(ANA));

  await press(button(CONFIRM));

  expect(path()).toBe("/tasks");
  expect(currentTaskNotice()).toBe(UNAVAILABLE_MESSAGE);
});

it("sem conexão, nada é excluído, e Excluir fica indisponível com o aviso", async () => {
  const task = await createTask({ title: "Comprar pilhas" });
  await openConfirmation(task);
  goOffline();
  deleteTask.mockRejectedValueOnce(apiError(0, "NETWORK_ERROR"));

  await press(button(CONFIRM));

  expect(isConfirming()).toBe(false);
  expect(path()).toBe(detailPath(task));
  expect(button("Excluir").props.disabled).toBe(true);
  expect(texts()).toContain(
    "Sem internet. Concluir, mudar o status, editar e excluir voltam quando a internet voltar.",
  );
});

it("a falha do servidor avisa e deixa tentar de novo", async () => {
  await openConfirmation(await createTask({ title: "Comprar pilhas" }));
  deleteTask.mockRejectedValueOnce(apiError(503, "SERVICE_UNAVAILABLE"));

  await press(button(CONFIRM));

  expect(isConfirming()).toBe(false);
  expect(currentTaskNotice()).toBe("Não foi possível excluir o lembrete. Tente novamente.");

  await press(button("Excluir"));
  await press(button(CONFIRM));
  expect(path()).toBe("/tasks");
});
