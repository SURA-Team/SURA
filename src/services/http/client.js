import { getApiBaseUrl } from "../../config/env";
import { markAuthenticatedActivity } from "../auth/session-activity";
import { getAccessToken } from "../storage/token-storage";
import { ApiRequestError } from "./errors";

const DEFAULT_TIMEOUT_MS = 15000;

let authenticationRecoveryHandler = null;

/**
 * Registra quem recupera o acesso quando uma chamada autenticada recebe HTTP 401
 * (o `AuthProvider`). O handler devolve `true` quando há um access token novo
 * para repetir a chamada. Devolve a função que desfaz o registro.
 */
export function setAuthenticationRecoveryHandler(handler) {
  authenticationRecoveryHandler = handler;

  return () => {
    if (authenticationRecoveryHandler === handler) {
      authenticationRecoveryHandler = null;
    }
  };
}

function buildUrl(path) {
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  return `${getApiBaseUrl()}${normalizedPath}`;
}

async function parseResponse(response) {
  const responseText = await response.text();

  if (!responseText) return null;

  try {
    return JSON.parse(responseText);
  } catch {
    return null;
  }
}

/**
 * Faz a requisição à API. Com `authenticated: true`, um HTTP 401 passa pelo
 * handler de recuperação (renovação ou retomada com desbloqueio) e a chamada é
 * repetida uma única vez com o access token novo. A renovação em si
 * (`/auth/refresh`) não é autenticada e nunca passa por aqui.
 */
export async function apiRequest(path, options = {}) {
  if (!options.authenticated) return sendRequest(path, options, null);

  const accessToken = await getAccessToken();

  try {
    const data = await sendRequest(path, options, accessToken);
    markAuthenticatedActivity();
    return data;
  } catch (error) {
    if (error?.status !== 401) throw error;

    const recovered = await recoverAuthentication(accessToken);
    if (!recovered) {
      // A interface já foi levada ao login; quem chamou não deve mostrar o
      // motivo técnico.
      throw new ApiRequestError("A sessão foi encerrada.", {
        status: 401,
        code: "SESSION_ENDED",
        cause: error,
      });
    }

    const data = await sendRequest(path, options, await getAccessToken());
    markAuthenticatedActivity();
    return data;
  }
}

async function recoverAuthentication(rejectedAccessToken) {
  // Outra chamada já renovou enquanto esta estava em andamento: basta repetir.
  const currentAccessToken = await getAccessToken();
  if (currentAccessToken && currentAccessToken !== rejectedAccessToken) {
    return true;
  }

  if (!authenticationRecoveryHandler) return false;
  return authenticationRecoveryHandler();
}

async function sendRequest(
  path,
  { method = "GET", body, headers, timeoutMs = DEFAULT_TIMEOUT_MS } = {},
  accessToken,
) {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(buildUrl(path), {
      method,
      headers: {
        Accept: "application/json",
        ...(body !== undefined ? { "Content-Type": "application/json" } : {}),
        ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
        ...headers,
      },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: controller.signal,
    });
    const responseBody = await parseResponse(response);

    if (!response.ok || responseBody?.success === false) {
      const apiError = responseBody?.error;
      throw new ApiRequestError(
        apiError?.message ?? `A API respondeu com o status ${response.status}.`,
        {
          status: response.status,
          code: apiError?.code,
          details: apiError?.details,
        },
      );
    }

    return responseBody?.success === true ? responseBody.data : responseBody;
  } catch (error) {
    if (error instanceof ApiRequestError) throw error;

    const timedOut = error?.name === "AbortError";
    throw new ApiRequestError(
      timedOut
        ? "A requisição excedeu o tempo limite."
        : "Não foi possível conectar à API.",
      {
        status: 0,
        code: timedOut ? "REQUEST_TIMEOUT" : "NETWORK_ERROR",
        cause: error,
      },
    );
  } finally {
    clearTimeout(timeoutId);
  }
}
