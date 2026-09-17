/**
 * Converte o payload PascalCase de login para o modelo interno consumido pelo
 * `AuthProvider`. Compartilhado pelas implementacoes real e mockada, garantindo
 * que os dois modos produzam exatamente a mesma sessao.
 */
export function normalizeLoginResponse(data) {
  if (!data?.AccessToken) {
    throw new Error("A resposta de login não contém um token de acesso.");
  }

  return {
    accessToken: data.AccessToken,
    refreshToken: data.RefreshToken ?? null,
    tokenType: data.TokenType,
    expiresIn: data.ExpiresIn,
    refreshExpiresIn: data.RefreshExpiresIn,
    sessionExpiresAt: data.SessionExpiresAt,
    sessionExpiresIn: data.SessionExpiresIn,
    activityPromptAfter: data.ActivityPromptAfter,
    requiresActivityConfirmation: data.RequiresActivityConfirmation,
    user: data.User
      ? {
          id: data.User.Id,
          email: data.User.Email,
          // Sempre uma lista, mesmo quando o backend omite o campo: quem lê
          // permissões não precisa tratar `undefined`.
          roles: Array.isArray(data.User.Roles) ? data.User.Roles : [],
        }
      : null,
  };
}
