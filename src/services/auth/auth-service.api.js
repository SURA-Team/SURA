import { apiRequest } from "../http/client";
import { normalizeLoginResponse } from "./normalize-login-response";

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
