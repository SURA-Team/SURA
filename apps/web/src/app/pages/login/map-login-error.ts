import type { InputState } from "../../components/ui/input/input";
import { LoginRequestError } from "../../services/auth/login";

export type LoginAlertVariant = "danger" | "warning";

export type LoginAlertState = {
  inputState: Extract<InputState, "error" | "warning">;
  message: string;
  variant: LoginAlertVariant;
};

const INVALID_CREDENTIALS_MESSAGE = "Usuario ou senha invalidos.";
const INACTIVE_USER_MESSAGE =
  "Este usuario nao possui acesso ativo ao sistema. Verificar o status do cadastro com o suporte.";
const UNEXPECTED_ERROR_MESSAGE =
  "Nao foi possivel realizar o login. Tente novamente em instantes.";

const INACTIVE_ERROR_PATTERNS = [
  "inactive",
  "blocked",
  "disabled",
  "not active",
  "access inactive",
  "sem acesso ativo",
  "nao possui acesso ativo",
  "usuario inativo",
  "usuário inativo",
];

const INVALID_CREDENTIALS_PATTERNS = [
  "invalid credentials",
  "invalid email or password",
  "invalid password",
  "authentication_failed",
  "auth_login_failed",
  "credenciais",
  "autenticar",
];

function normalizeErrorText(value?: string) {
  return value?.trim().toLowerCase() ?? "";
}

function isInactiveUserError(error: LoginRequestError) {
  const status = error.status;
  const code = normalizeErrorText(error.code);
  const message = normalizeErrorText(error.message);
  const combined = `${code} ${message}`;

  if (status === 403) {
    return true;
  }

  return INACTIVE_ERROR_PATTERNS.some((pattern) => combined.includes(pattern));
}

function isInvalidCredentialsError(error: LoginRequestError) {
  const status = error.status;
  const code = normalizeErrorText(error.code);
  const message = normalizeErrorText(error.message);
  const combined = `${code} ${message}`;

  if (status === 400 || status === 401) {
    return true;
  }

  return INVALID_CREDENTIALS_PATTERNS.some((pattern) => combined.includes(pattern));
}

export function mapLoginErrorToAlert(error: unknown): LoginAlertState {
  if (error instanceof LoginRequestError) {
    if (isInactiveUserError(error)) {
      return {
        inputState: "warning",
        message: INACTIVE_USER_MESSAGE,
        variant: "warning",
      };
    }

    if (isInvalidCredentialsError(error)) {
      return {
        inputState: "error",
        message: INVALID_CREDENTIALS_MESSAGE,
        variant: "danger",
      };
    }
  }

  return {
    inputState: "error",
    message: UNEXPECTED_ERROR_MESSAGE,
    variant: "danger",
  };
}
