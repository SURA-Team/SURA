import { API_PATH_PREFIX, getApiBaseUrl } from "../../config/env";
import { markAuthenticatedActivity } from "../auth/session-activity";
import { getAccessToken } from "../storage/token-storage";
import { ApiRequestError } from "./errors";

const DEFAULT_TIMEOUT_MS = 15000;

let authenticationRecoveryHandler = null;
let sessionEndedHandler = null;

// Registra quem recupera o acesso após um HTTP 401. O handler devolve `true`
// quando há token novo para repetir a chamada.
export function setAuthenticationRecoveryHandler(handler) {
  authenticationRecoveryHandler = handler;

  return () => {
    if (authenticationRecoveryHandler === handler) {
      authenticationRecoveryHandler = null;
    }
  };
}

// Registra quem encerra a sessão quando a chamada repetida após a recuperação
// também recebe HTTP 401.
export function setSessionEndedHandler(handler) {
  sessionEndedHandler = handler;

  return () => {
    if (sessionEndedHandler === handler) {
      sessionEndedHandler = null;
    }
  };
}

function sessionEndedError(cause) {
  return new ApiRequestError("A sessão foi encerrada.", {
    status: 401,
    code: "SESSION_ENDED",
    cause,
  });
}

function buildUrl(path) {
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  return `${getApiBaseUrl()}${API_PATH_PREFIX}${normalizedPath}`;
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

// Em chamada autenticada, um HTTP 401 tenta recuperar o acesso e repete a
// chamada uma vez.
export async function apiRequest(path, options = {}) {
  if (!options.authenticated) return sendRequest(path, options, null);

  // Token informado por quem chama (logout): sem recuperação no HTTP 401.
  if (options.accessToken) {
    return sendRequest(path, options, options.accessToken);
  }

  const accessToken = await getAccessToken();

  try {
    const data = await sendRequest(path, options, accessToken);
    markAuthenticatedActivity();
    return data;
  } catch (error) {
    if (error?.status !== 401) throw error;

    const recovered = await recoverAuthentication(accessToken);
    // O app já foi para o login; a tela não deve mostrar outro erro.
    if (!recovered) throw sessionEndedError(error);

    try {
      const data = await sendRequest(path, options, await getAccessToken());
      markAuthenticatedActivity();
      return data;
    } catch (retryError) {
      if (retryError?.status !== 401) throw retryError;

      // Sem nova recuperação, para não repetir a renovação em ciclo.
      await sessionEndedHandler?.();
      throw sessionEndedError(retryError);
    }
  }
}

async function recoverAuthentication(rejectedAccessToken) {
  // Outra chamada já renovou: basta repetir.
  const currentAccessToken = await getAccessToken();
  if (currentAccessToken && currentAccessToken !== rejectedAccessToken) {
    return true;
  }

  if (!authenticationRecoveryHandler) return false;
  return authenticationRecoveryHandler();
}

// `filename="..."` ou `filename*=UTF-8''...` de `Content-Disposition`.
export function fileNameFromContentDisposition(header) {
  if (!header) return null;

  const encoded = /filename\*\s*=\s*(?:UTF-8|utf-8)''([^;]+)/.exec(header);
  if (encoded) {
    try {
      return decodeURIComponent(encoded[1].trim());
    } catch {
      // Cai no `filename` simples.
    }
  }

  const plain = /filename\s*=\s*"([^"]*)"|filename\s*=\s*([^;]+)/.exec(header);
  const name = (plain?.[1] ?? plain?.[2] ?? "").trim();

  return name || null;
}

// Resposta de sucesso que é o próprio arquivo, sem envelope (ADR-018). Os bytes
// vêm crus, e não por `response.text()`, que descartaria a marca de ordem de
// byte que faz o Excel em português ler os acentos.
async function readFileResponse(response) {
  const buffer = await response.arrayBuffer();

  return {
    bytes: new Uint8Array(buffer),
    contentType: response.headers?.get?.("Content-Type") ?? null,
    fileName: fileNameFromContentDisposition(
      response.headers?.get?.("Content-Disposition"),
    ),
  };
}

// `Retry-After` em segundos inteiros, como os contratos o descrevem (ex.:
// `USER_CPF_ATTEMPTS_EXCEEDED`, ADR-057). Ausente ou em outro formato fica de fora.
function retryAfterSecondsOf(response) {
  const value = response.headers?.get?.("Retry-After");
  if (!value || !/^\d+$/.test(value.trim())) return undefined;

  return Number(value.trim());
}

// `withEtag: true` devolve `{ data, etag }` em vez de só `data`, para as
// operações com controle otimista de concorrência (ADR-017), que reenviam o
// `ETag` da leitura em `If-Match`.
//
// `withWarnings: true` devolve `{ data, warnings }`, para as respostas com
// avisos no nível de topo do envelope, como o `TransferEnvelope` do
// `transferUser` (SPEC-013). Sem avisos, `warnings` é a lista vazia.
//
// `withEffects: true` acrescenta `effects`, dos envelopes das operações que
// cancelam convites (`CompletedOperationEffects`; SPEC-010, D19 e D25). Sem o
// campo na resposta, é `{ cancelledInvitationsCount: 0 }`.
//
// As três opções podem ser combinadas: cada uma acrescenta o seu campo a `data`.
//
// `responseType: "file"` devolve `{ bytes, contentType, fileName }` no sucesso,
// para os downloads autenticados (ADR-018). O erro continua no envelope JSON.
async function sendRequest(
  path,
  {
    method = "GET",
    body,
    headers,
    timeoutMs = DEFAULT_TIMEOUT_MS,
    withEtag = false,
    withWarnings = false,
    withEffects = false,
    responseType = "json",
    accept,
  } = {},
  accessToken,
) {
  const isFile = responseType === "file";
  // Fora do try: URL base ausente ou inválida é erro de configuração, e não
  // deve aparecer como falha de conexão.
  const url = buildUrl(path);
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(url, {
      method,
      headers: {
        Accept: accept ?? "application/json",
        ...(body !== undefined ? { "Content-Type": "application/json" } : {}),
        ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
        ...headers,
      },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: controller.signal,
    });

    if (isFile && response.ok) return await readFileResponse(response);

    const responseBody = await parseResponse(response);

    if (!response.ok || responseBody?.success === false) {
      const apiError = responseBody?.error;
      throw new ApiRequestError(
        apiError?.message ?? `A API respondeu com o status ${response.status}.`,
        {
          status: response.status,
          code: apiError?.code,
          details: apiError?.details,
          retryAfterSeconds: retryAfterSecondsOf(response),
        },
      );
    }

    const data =
      responseBody?.success === true ? responseBody.data : responseBody;

    if (!withEtag && !withWarnings && !withEffects) return data;

    return {
      data,
      ...(withEtag ? { etag: response.headers?.get?.("ETag") ?? null } : {}),
      ...(withWarnings
        ? { warnings: Array.isArray(responseBody?.warnings) ? responseBody.warnings : [] }
        : {}),
      ...(withEffects
        ? { effects: { cancelledInvitationsCount: 0, ...responseBody?.effects } }
        : {}),
    };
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
