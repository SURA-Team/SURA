import { apiRequest } from "../http/client";
import { getOrCreateDeviceIdentifier } from "../storage/device-identifier";
import { normalizeLoginResponse } from "./normalize-login-response";

export async function login({ email, password }) {
  // A Auth API é o único destino do identificador (TASK-AUTH-019). Na web ele
  // não existe, e o campo fica fora do corpo.
  const deviceIdentifier = await getOrCreateDeviceIdentifier();
  const data = await apiRequest("/auth/login", {
    method: "POST",
    body: {
      email: email.trim(),
      password,
      ...(deviceIdentifier ? { deviceIdentifier } : {}),
    },
  });

  return normalizeLoginResponse(data);
}

/**
 * Troca o refresh token por um par novo. O servidor invalida o token enviado
 * assim que o aceita (ADR-005, "Renovação"); chame apenas por
 * `session-renewal.js`, que impede duas renovações com o mesmo token.
 */
export async function refreshSession({ refreshToken }) {
  const data = await apiRequest("/auth/refresh", {
    method: "POST",
    body: { refreshToken },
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
