import { advanceTask, createInitialTasks, getTaskMetrics, TASK_STATUS } from "@/features/home/task-model";

describe("indicadores das tarefas prioritárias", () => {
  it("começa com quatro pendentes e nenhum progresso", () => {
    expect(getTaskMetrics(createInitialTasks())).toEqual({
      pending: 4, inProgress: 0, completed: 0, total: 4, remaining: 4, progress: 0,
    });
  });

  it("alterna uma tarefa sem alterar as demais ou a lista anterior", () => {
    const initial = createInitialTasks();
    const started = advanceTask(initial, initial[0].id);
    expect(initial[0].status).toBe(TASK_STATUS.PENDING);
    expect(started[1]).toBe(initial[1]);
    expect(getTaskMetrics(started)).toMatchObject({ pending: 3, inProgress: 1, completed: 0, progress: 0 });

    const completed = advanceTask(started, initial[0].id);
    expect(getTaskMetrics(completed)).toMatchObject({ pending: 3, inProgress: 0, completed: 1, remaining: 3, progress: 25 });
    expect(advanceTask(completed, initial[0].id)).toEqual(initial);
  });

  it("conta a quarta tarefa e chega a 100% somente quando todas estão concluídas", () => {
    let tasks = createInitialTasks();
    tasks = advanceTask(advanceTask(tasks, tasks[3].id), tasks[3].id);
    expect(getTaskMetrics(tasks)).toMatchObject({ completed: 1, progress: 25 });
    for (const task of tasks.slice(0, 3)) {
      tasks = advanceTask(advanceTask(tasks, task.id), task.id);
    }
    expect(getTaskMetrics(tasks)).toEqual({ pending: 0, inProgress: 0, completed: 4, total: 4, remaining: 0, progress: 100 });
    tasks = advanceTask(tasks, tasks[3].id);
    expect(getTaskMetrics(tasks)).toMatchObject({ pending: 1, completed: 3, progress: 75 });
  });

  it("trata lista vazia e arredonda uma fração não inteira", () => {
    expect(getTaskMetrics([]).progress).toBe(0);
    const tasks = createInitialTasks().slice(0, 3);
    tasks[0].status = TASK_STATUS.COMPLETED;
    expect(getTaskMetrics(tasks).progress).toBe(33);
  });
});
