function optionalNumber(value) {
  return Number.isFinite(value) ? value : null;
}

// Converte a resposta de login e de renovação para a sessão interna (API e
// mock). Tokens em camelCase; os campos de sessão em PascalCase ainda vêm
// assim até a TASK-AUTH-015.
export function normalizeLoginResponse(data) {
  if (!data?.accessToken) {
    throw new Error("A resposta de login não contém um token de acesso.");
  }

  return {
    accessToken: data.accessToken,
    refreshToken: data.refreshToken ?? null,
    tokenType: data.tokenType,
    expiresIn: data.expiresIn,
    refreshExpiresIn: data.refreshExpiresIn,
    sessionInactivityTimeout: optionalNumber(data.sessionInactivityTimeout),
    sessionAbsoluteTimeout: optionalNumber(data.sessionAbsoluteTimeout),
    sessionExpiresAt: data.SessionExpiresAt,
    sessionExpiresIn: data.SessionExpiresIn,
    activityPromptAfter: data.ActivityPromptAfter,
    requiresActivityConfirmation: data.RequiresActivityConfirmation,
    user: data.user
      ? {
          id: data.user.id,
          email: data.user.email,
          // Sempre uma lista, mesmo quando o backend omite o campo: quem lê
          // permissões não precisa tratar `undefined`.
          roles: Array.isArray(data.user.roles) ? data.user.roles : [],
        }
      : null,
  };
}
