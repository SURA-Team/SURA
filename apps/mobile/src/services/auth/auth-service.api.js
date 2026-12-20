import { apiRequest } from "../http/client";
import { getOrCreateDeviceIdentifier } from "../storage/device-identifier";
import { parseSessionResponse } from "./parse-session-response";

export async function login({ email, password }) {
  // Na web não há identificador, e o campo fica fora do corpo.
  const deviceIdentifier = await getOrCreateDeviceIdentifier();
  const data = await apiRequest("/auth/login", {
    method: "POST",
    body: {
      email: email.trim(),
      password,
      ...(deviceIdentifier ? { deviceIdentifier } : {}),
    },
  });

  return parseSessionResponse(data);
}

// Use só via `session-renewal.js`, que evita enviar o mesmo token duas vezes.
export async function refreshSession({ refreshToken }) {
  const data = await apiRequest("/auth/refresh", {
    method: "POST",
    body: { refreshToken },
  });

  return parseSessionResponse(data);
}

// Encerra no servidor a sessão do access token informado (operação `logout`).
export async function logout({ accessToken }) {
  return apiRequest("/auth/logout", {
    method: "POST",
    authenticated: true,
    accessToken,
  });
}

export async function forgotPassword({ email }) {
  return apiRequest("/auth/password/forgot", {
    method: "POST",
    body: { email: email.trim() },
  });
}

// Valida o código de seis dígitos e devolve `{ resetToken, expiresIn }`
// (ADR-014). O `resetToken` só serve para a chamada a `resetPassword`.
export async function verifyPasswordCode({ email, code }) {
  return apiRequest("/auth/password/verify-code", {
    method: "POST",
    body: { email: email.trim(), code },
  });
}

export async function changePassword({ accessToken, currentPassword, newPassword }) {
  return apiRequest("/auth/password/change", {
    method: "POST",
    authenticated: true,
    accessToken,
    body: { currentPassword, newPassword },
  });
}

export async function resetPassword({ resetToken, newPassword }) {
  return apiRequest("/auth/password/reset", {
    method: "POST",
    body: { resetToken, newPassword },
  });
}
