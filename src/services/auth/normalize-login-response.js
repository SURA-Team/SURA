function optionalNumber(value) {
  return Number.isFinite(value) ? value : null;
}

/**
 * Converte a resposta de login e de renovação (`/auth/login` e `/auth/refresh`)
 * para o modelo interno consumido pelo `AuthProvider`. Compartilhado pelas
 * implementações real e mockada, garantindo que os dois modos produzam
 * exatamente a mesma sessão.
 *
 * Os campos de token seguem o camelCase do contrato (TASK-AUTH-016). A janela de
 * sessão ainda chega em PascalCase (`SessionExpiresAt` etc.) até a
 * TASK-AUTH-015; `sessionInactivityTimeout` e `sessionAbsoluteTimeout` são lidos
 * quando existirem. A renovação não devolve `user`.
 */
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
