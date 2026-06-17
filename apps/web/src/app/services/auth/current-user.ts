import type { ApiErrorResponse, ApiSuccessResponse } from "./login";

export type CurrentUserResponseData = {
  User: {
    Id: string;
    Roles: string[];
  };
  Session: {
    SessionId: string;
    SessionExpiresAt: string;
    SessionExpiresIn: number;
    ActivityPromptAfter: number;
    RequiresActivityConfirmation: boolean;
  };
};

export class CurrentUserRequestError extends Error {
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
    this.name = "CurrentUserRequestError";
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

export async function getCurrentUser(
  accessToken: string,
  tokenType = "Bearer",
): Promise<ApiSuccessResponse<CurrentUserResponseData>> {
  let response: Response;

  try {
    response = await fetch(buildAuthUrl("/auth/me"), {
      method: "GET",
      headers: {
        Authorization: `${tokenType} ${accessToken}`,
        "Content-Type": "application/json",
      },
    });
  } catch {
    throw new CurrentUserRequestError(
      "Nao foi possivel validar o usuario autenticado.",
      0,
    );
  }

  let responseBody:
    | ApiSuccessResponse<CurrentUserResponseData>
    | ApiErrorResponse
    | null = null;

  try {
    responseBody = (await response.json()) as
      | ApiSuccessResponse<CurrentUserResponseData>
      | ApiErrorResponse;
  } catch {
    responseBody = null;
  }

  if (!response.ok || !responseBody?.success) {
    const errorMessage =
      responseBody && "error" in responseBody
        ? responseBody.error.message
        : "Nao foi possivel validar a autenticacao.";
    const errorCode =
      responseBody && "error" in responseBody ? responseBody.error.code : undefined;
    const errorDetails =
      responseBody && "error" in responseBody ? responseBody.error.details : undefined;

    throw new CurrentUserRequestError(
      errorMessage,
      response.status,
      errorCode,
      errorDetails,
    );
  }

  return responseBody;
}
