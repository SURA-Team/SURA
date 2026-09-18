export const TASK_STATUS = Object.freeze({
  PENDING: "pending",
  IN_PROGRESS: "in-progress",
  COMPLETED: "completed",
});

export const TASK_STATUS_LABELS = Object.freeze({
  [TASK_STATUS.PENDING]: "Pendente",
  [TASK_STATUS.IN_PROGRESS]: "Em andamento",
  [TASK_STATUS.COMPLETED]: "Concluída",
});

const NEXT_STATUS = {
  [TASK_STATUS.PENDING]: TASK_STATUS.IN_PROGRESS,
  [TASK_STATUS.IN_PROGRESS]: TASK_STATUS.COMPLETED,
  [TASK_STATUS.COMPLETED]: TASK_STATUS.PENDING,
};

// Dados demonstrativos locais; todos os indicadores usam esta mesma lista.
export function createInitialTasks() {
  return [
    { id: "prototype", title: "Finalizar protótipo do app", deadline: "Hoje, 14:00", priority: "Alta" },
    { id: "design-system", title: "Criar componentes do DS", deadline: "Hoje, 16:30", priority: "Alta" },
    { id: "wireframes", title: "Revisar wireframes da LP", deadline: "Amanhã, 10:00", priority: "Média" },
    { id: "feedback", title: "Revisar feedbacks", deadline: "Sex, 10:00", priority: "Média" },
  ].map((task) => ({ ...task, status: TASK_STATUS.PENDING }));
}

export function getNextTaskStatus(status) {
  return NEXT_STATUS[status] ?? TASK_STATUS.PENDING;
}

export function advanceTask(tasks, id) {
  return tasks.map((task) =>
    task.id === id ? { ...task, status: getNextTaskStatus(task.status) } : task,
  );
}

export function getTaskMetrics(tasks) {
  const pending = tasks.filter((task) => task.status === TASK_STATUS.PENDING).length;
  const inProgress = tasks.filter((task) => task.status === TASK_STATUS.IN_PROGRESS).length;
  const completed = tasks.filter((task) => task.status === TASK_STATUS.COMPLETED).length;

  return {
    pending,
    inProgress,
    completed,
    total: tasks.length,
    remaining: pending + inProgress,
    progress: tasks.length ? Math.round((completed / tasks.length) * 100) : 0,
  };
}
