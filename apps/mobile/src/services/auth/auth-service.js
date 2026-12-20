import { selectServiceImplementation } from "../service-mode";
import * as apiImplementation from "./auth-service.api";
import * as mockImplementation from "./auth-service.mock";

// Fachada publica do servico de autenticacao. As telas e o `AuthProvider`
// importam sempre este modulo; a escolha entre API real e mock acontece aqui.
function implementation() {
  return selectServiceImplementation(apiImplementation, mockImplementation);
}

export async function login({ email, password }) {
  return implementation().login({ email, password });
}

export async function refreshSession({ refreshToken }) {
  return implementation().refreshSession({ refreshToken });
}

export async function logout({ accessToken }) {
  return implementation().logout({ accessToken });
}

export async function forgotPassword({ email }) {
  return implementation().forgotPassword({ email });
}

// Redefinição em três etapas (ADR-014): `forgotPassword`, `verifyPasswordCode`
// e `resetPassword`.
export async function verifyPasswordCode({ email, code }) {
  return implementation().verifyPasswordCode({ email, code });
}

export async function resetPassword({ resetToken, newPassword }) {
  return implementation().resetPassword({ resetToken, newPassword });
}

// Alteração de senha autenticada (`changePassword`). No primeiro acesso, a
// senha temporária vai em `currentPassword` (FEAT-AUTH-009).
export async function changePassword({ accessToken, currentPassword, newPassword }) {
  return implementation().changePassword({ accessToken, currentPassword, newPassword });
}
