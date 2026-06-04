export type LoginRequestPayload = {
  Email: string;
  Password: string;
};

export type LoginUser = {
  Id: string;
  Email: string;
};

export type LoginResponseData = {
  AccessToken: string;
  RefreshToken: string;
  TokenType: string;
  ExpiresIn: number;
  RefreshExpiresIn: number;
  SessionExpiresAt: string;
  SessionExpiresIn: number;
  ActivityPromptAfter: number;
  RequiresActivityConfirmation: boolean;
  User?: LoginUser | null;
};

export type ApiSuccessResponse<TData> = {
  success: true;
  data: TData;
};

export type ApiErrorContent = {
  code: string;
  message: string;
  details: Record<string, unknown>;
};

export type ApiErrorResponse = {
  success: false;
  error: ApiErrorContent;
};

export class LoginRequestError extends Error {
  readonly status: number;
  readonly code?: string;

  constructor(message: string, status: number, code?: string) {
    super(message);
    this.name = "LoginRequestError";
    this.status = status;
    this.code = code;
  }
}

function buildAuthUrl(path: string) {
  const baseUrl = import.meta.env.VITE_API_BASE_URL;

  if (!baseUrl) {
    throw new Error("VITE_API_BASE_URL is not defined.");
  }

  return new URL(path, baseUrl).toString();
}

export async function login(
  payload: LoginRequestPayload,
): Promise<ApiSuccessResponse<LoginResponseData>> {
  const response = await fetch(buildAuthUrl("/auth/login"), {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  const responseBody = (await response.json()) as
    | ApiSuccessResponse<LoginResponseData>
    | ApiErrorResponse;

  if (!response.ok || !responseBody.success) {
    const errorMessage =
      "error" in responseBody
        ? responseBody.error.message
        : "Nao foi possivel autenticar com as credenciais informadas.";
    const errorCode = "error" in responseBody ? responseBody.error.code : undefined;

    throw new LoginRequestError(errorMessage, response.status, errorCode);
  }

  return responseBody;
}
