// Ações da tarefa pelo papel de quem vê e falhas das alterações (SPEC-036, T038).
const {
  keepTaskPeople,
  TASK_CHANGE_FAILURE,
  taskActionsOf,
  taskChangeFailureOf,
} = require("@/features/tasks/task-actions-model");
const { ApiRequestError } = require("@/services/http/errors");

const ANA = "user-2";
const BRUNO = "user-3";
const NONE = {
  canChangeProgress: false,
  canComplete: false,
  canReopen: false,
  canEdit: false,
  canReturn: false,
  canDelete: false,
};

const taskOf = (fields = {}) => ({
  id: "t-1",
  status: "todo",
  createdById: ANA,
  assigneeId: BRUNO,
  reminder: false,
  returned: false,
  ...fields,
});
const REMINDER = { assigneeId: ANA, reminder: true };
const RETURNED = { assigneeId: undefined, returned: true };

describe("taskActionsOf", () => {
  it.each([
    ["o responsável", {}, BRUNO, { canChangeProgress: true, canComplete: true, canReturn: true }],
    ["quem criou", {}, ANA, { canComplete: true, canEdit: true }],
    [
      "quem criou o lembrete",
      REMINDER,
      ANA,
      { canChangeProgress: true, canComplete: true, canEdit: true, canDelete: true },
    ],
    ["quem criou a devolvida", RETURNED, ANA, { canComplete: true, canEdit: true }],
    ["o responsável da concluída", { status: "done" }, BRUNO, { canReopen: true }],
    ["quem criou a concluída", { status: "done" }, ANA, { canReopen: true }],
    ["quem criou a devolvida concluída", { ...RETURNED, status: "done" }, ANA, { canReopen: true }],
    [
      "quem criou o lembrete concluído",
      { ...REMINDER, status: "done" },
      ANA,
      { canReopen: true, canDelete: true },
    ],
    ["um terceiro", {}, "user-9", {}],
    // A devolvida não tem responsável: sem o id de quem vê, nada pode coincidir.
    ["ninguém identificado", RETURNED, undefined, {}],
  ])("%s", (_, fields, userId, expected) => {
    expect(taskActionsOf(taskOf(fields), userId)).toEqual({ ...NONE, ...expected });
  });

  it("em andamento, as ações são as mesmas de a fazer", () => {
    expect(taskActionsOf(taskOf({ status: "inProgress" }), BRUNO)).toEqual(
      taskActionsOf(taskOf(), BRUNO),
    );
  });
});

describe("taskChangeFailureOf", () => {
  it.each([
    [404, "TASK_NOT_FOUND", TASK_CHANGE_FAILURE.UNAVAILABLE],
    [409, "TASK_ACTION_NOT_ALLOWED", TASK_CHANGE_FAILURE.CHANGED],
    [412, "PRECONDITION_FAILED", TASK_CHANGE_FAILURE.CHANGED],
    [428, "PRECONDITION_REQUIRED", TASK_CHANGE_FAILURE.CHANGED],
    [0, "NETWORK_ERROR", TASK_CHANGE_FAILURE.OFFLINE],
    [403, "FORBIDDEN", TASK_CHANGE_FAILURE.FORBIDDEN],
    [401, "SESSION_ENDED", TASK_CHANGE_FAILURE.SESSION_ENDED],
    [503, "SERVICE_UNAVAILABLE", TASK_CHANGE_FAILURE.SERVER],
  ])("%i %s", (status, code, expected) => {
    expect(taskChangeFailureOf(new ApiRequestError("Falha.", { status, code }))).toBe(expected);
  });

  it("um erro que não é da API é falha do servidor", () => {
    expect(taskChangeFailureOf(new Error("x"))).toBe(TASK_CHANGE_FAILURE.SERVER);
  });
});

describe("keepTaskPeople", () => {
  const people = {
    createdBy: { id: ANA, name: "Ana" },
    assignee: { id: BRUNO, name: "Bruno" },
  };

  it("mantém as pessoas que a resposta da alteração não traz (D18)", () => {
    const changed = taskOf({ status: "done", version: 2 });

    expect(keepTaskPeople({ ...taskOf(), ...people }, changed)).toEqual({ ...changed, ...people });
  });

  it("não mantém a pessoa que deixou de ser a da tarefa", () => {
    const changed = taskOf({ assigneeId: "user-6" });

    expect(keepTaskPeople({ ...taskOf(), ...people }, changed)).toEqual({
      ...changed,
      createdBy: people.createdBy,
    });
  });

  it("mantém quem devolveu", () => {
    const returnInfo = { returnedById: BRUNO, reason: "Folga" };
    const previous = taskOf({
      ...RETURNED,
      returnInfo: { ...returnInfo, returnedBy: people.assignee },
    });

    expect(keepTaskPeople(previous, taskOf({ ...RETURNED, returnInfo })).returnInfo).toEqual({
      ...returnInfo,
      returnedBy: people.assignee,
    });
  });
});
