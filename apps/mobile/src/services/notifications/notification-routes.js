// Rotas do aplicativo abertas pelos avisos (SPEC-040 e SPEC-037). Ficam num arquivo à
// parte para o sino do cabeçalho não carregar os serviços dos módulos.

export const NOTIFICATION_ROUTES = Object.freeze({
  CENTER: "/notifications",
  UNAVAILABLE: "/notifications/unavailable",
  PROFILE_PHOTO: "/notifications/profile-photo",
  FILE: "/files/[id]",
  REJECTED_FILE: "/files/rejected",
  // Tarefas (SPEC-037): o detalhe, a tarefa indisponível (TAR 37.05) e Minhas tarefas.
  TASK: "/tasks/[id]",
  TASK_UNAVAILABLE: "/tasks/unavailable",
  MY_TASKS: "/tasks",
  EMERGENCY_ACCESS: "/files/folders/[id]/emergency-detail",
  CONVERSATION: "/chat/[id]",
});
