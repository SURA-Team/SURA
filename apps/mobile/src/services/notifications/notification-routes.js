// Rotas do aplicativo abertas pelos avisos (SPEC-040). Ficam num arquivo à
// parte para o sino do cabeçalho não carregar os serviços dos módulos.

export const NOTIFICATION_ROUTES = Object.freeze({
  CENTER: "/notifications",
  UNAVAILABLE: "/notifications/unavailable",
  PROFILE_PHOTO: "/notifications/profile-photo",
  FILE: "/files/[id]",
  REJECTED_FILE: "/files/rejected",
  EMERGENCY_ACCESS: "/files/folders/[id]/emergency-detail",
  CONVERSATION: "/chat/[id]",
});
