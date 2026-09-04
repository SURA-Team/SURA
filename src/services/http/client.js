import { getApiBaseUrl } from "../../config/env";
import { getAccessToken } from "../storage/token-storage";
import { ApiRequestError } from "./errors";

const DEFAULT_TIMEOUT_MS = 15000;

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

export async function apiRequest(
  path,
  {
    method = "GET",
    body,
    headers,
    authenticated = false,
    timeoutMs = DEFAULT_TIMEOUT_MS,
  } = {},
) {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const accessToken = authenticated ? await getAccessToken() : null;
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
