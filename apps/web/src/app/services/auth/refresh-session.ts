import type { ApiErrorResponse, ApiSuccessResponse, LoginResponseData } from "./login";

export type RefreshSessionRequestPayload = {
  RefreshToken: string;
};

export class RefreshSessionRequestError extends Error {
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
    this.name = "RefreshSessionRequestError";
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

export async function refreshSession(
  payload: RefreshSessionRequestPayload,
): Promise<ApiSuccessResponse<LoginResponseData>> {
  let response: Response;

  try {
    response = await fetch(buildAuthUrl("/auth/refresh"), {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    });
  } catch {
    throw new RefreshSessionRequestError(
      "Nao foi possivel renovar a sessao autenticada.",
      0,
    );
  }

  let responseBody:
    | ApiSuccessResponse<LoginResponseData>
    | ApiErrorResponse
    | null = null;

  try {
    responseBody = (await response.json()) as
      | ApiSuccessResponse<LoginResponseData>
      | ApiErrorResponse;
  } catch {
    responseBody = null;
  }

  if (!response.ok || !responseBody?.success) {
    const errorMessage =
      responseBody && "error" in responseBody
        ? responseBody.error.message
        : "Nao foi possivel renovar a autenticacao.";
    const errorCode =
      responseBody && "error" in responseBody ? responseBody.error.code : undefined;
    const errorDetails =
      responseBody && "error" in responseBody ? responseBody.error.details : undefined;

    throw new RefreshSessionRequestError(
      errorMessage,
      response.status,
      errorCode,
      errorDetails,
    );
  }

  return responseBody;
}
