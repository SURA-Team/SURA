function optionalNumber(value) {
  return Number.isFinite(value) ? value : null;
}

// Monta a sessão interna a partir da resposta de login e de renovação (API e
// mock). A API já responde em camelCase (ADR-010): aqui só se escolhem os
// campos guardados, sem conversão de caixa.
export function parseSessionResponse(data) {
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
    // Sessão aberta com a senha temporária do convite (ADR-026, `RN-AUTH-38`):
    // fica restrita até `changePassword`. Só aparece quando é verdade.
    ...(data.passwordChangeRequired === true ? { passwordChangeRequired: true } : {}),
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
