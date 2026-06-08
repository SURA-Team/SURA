import type { ApiErrorResponse, ApiSuccessResponse } from "./login";

export type ResetPasswordRequestPayload = {
  ResetToken: string;
  NewPassword: string;
};

export type ResetPasswordResponseData = {
  Message: string;
};

export class ResetPasswordRequestError extends Error {
  readonly status: number;
  readonly code?: string;
  readonly details?: Record<string, unknown>;

  constructor(
    message: string,
    status: number,
    code?: string,
    details?: Record<string, unknown>,
  ) {
    super(message);
    this.name = "ResetPasswordRequestError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

function buildAuthUrl(path: string) {
  const baseUrl = import.meta.env.VITE_API_BASE_URL;

  if (!baseUrl) {
    throw new Error("VITE_API_BASE_URL is not defined.");
  }

  return new URL(path, baseUrl).toString();
}

export async function resetPassword(
  payload: ResetPasswordRequestPayload,
): Promise<ApiSuccessResponse<ResetPasswordResponseData>> {
  let response: Response;

  try {
    response = await fetch(buildAuthUrl("/auth/password/reset"), {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    });
  } catch {
    throw new ResetPasswordRequestError(
      "Nao foi possivel realizar a requisicao de redefinicao de senha.",
      0,
    );
  }

  let responseBody:
    | ApiSuccessResponse<ResetPasswordResponseData>
    | ApiErrorResponse
    | null = null;

  try {
    responseBody = (await response.json()) as
      | ApiSuccessResponse<ResetPasswordResponseData>
      | ApiErrorResponse;
  } catch {
    responseBody = null;
  }

  if (!response.ok || !responseBody?.success) {
    const errorMessage =
      responseBody && "error" in responseBody
        ? responseBody.error.message
        : "Nao foi possivel redefinir a senha.";
    const errorCode =
      responseBody && "error" in responseBody ? responseBody.error.code : undefined;
    const errorDetails =
      responseBody && "error" in responseBody ? responseBody.error.details : undefined;

    throw new ResetPasswordRequestError(
      errorMessage,
      response.status,
      errorCode,
      errorDetails,
    );
  }

  return responseBody;
}
