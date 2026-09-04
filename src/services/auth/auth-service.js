import { apiRequest } from "../http/client";

function normalizeLoginResponse(data) {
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
        }
      : null,
  };
}

export async function login({ email, password }) {
  const data = await apiRequest("/auth/login", {
    method: "POST",
    body: {
      Email: email.trim(),
      Password: password,
    },
  });

  return normalizeLoginResponse(data);
}

export async function forgotPassword({ email }) {
  return apiRequest("/auth/password/forgot", {
    method: "POST",
    body: { Email: email.trim() },
  });
}

export async function resetPassword({ resetToken, newPassword }) {
  return apiRequest("/auth/password/reset", {
    method: "POST",
    body: {
      ResetToken: resetToken,
      NewPassword: newPassword,
    },
  });
}
