const TRUTHY_VALUES = new Set(["1", "true", "yes", "on"]);
const FALSY_VALUES = new Set(["", "0", "false", "no", "off", "undefined", "null"]);

// Prefixo de todas as rotas da API (ADR-012, TASK-AUTH-024). Fica so aqui: os
// servicos chamam caminhos sem ele, e EXPO_PUBLIC_API_BASE_URL leva so o host.
export const API_PATH_PREFIX = "/api/v1";

const DEFAULT_MOCK_LATENCY_MS = 250;
const MAX_MOCK_LATENCY_MS = 10000;

// As variaveis EXPO_PUBLIC_* sao substituidas literalmente pelo Metro durante o
// bundle, entao cada uma precisa ser lida com notacao de ponto em process.env.
function readFlag(rawValue, { fallback = false } = {}) {
  const normalized = String(rawValue ?? "")
    .trim()
    .toLowerCase();

  if (TRUTHY_VALUES.has(normalized)) return true;
  if (FALSY_VALUES.has(normalized)) return false;

  return fallback;
}

/**
 * Indica se o aplicativo deve usar a camada de mocks local em vez da API real.
 * Qualquer valor nao reconhecido e tratado como `false` para evitar que um erro
 * de digitacao desligue silenciosamente a integracao real.
 */
export function isMockModeEnabled() {
  return readFlag(process.env.EXPO_PUBLIC_USE_MOCKS, { fallback: false });
}

/**
 * Latencia artificial aplicada pelos mocks, em milissegundos. Mantem os estados
 * de loading testaveis sem tornar a navegacao lenta.
 */
export function getMockLatencyMs() {
  const parsed = Number.parseInt(
    String(process.env.EXPO_PUBLIC_MOCK_LATENCY_MS ?? "").trim(),
    10,
  );

  if (!Number.isFinite(parsed) || parsed < 0) return DEFAULT_MOCK_LATENCY_MS;

  return Math.min(parsed, MAX_MOCK_LATENCY_MS);
}

/**
 * URL base da API real. Nao e exigida quando o modo mock esta habilitado, pois
 * nenhuma requisicao HTTP chega a ser montada nesse cenario.
 */
export function getApiBaseUrl() {
  const rawApiBaseUrl = process.env.EXPO_PUBLIC_API_BASE_URL?.trim();

  if (!rawApiBaseUrl) {
    throw new Error(
      "EXPO_PUBLIC_API_BASE_URL não foi configurada. Consulte o arquivo .env.example.",
    );
  }

  if (!/^https?:\/\//i.test(rawApiBaseUrl)) {
    throw new Error(
      "EXPO_PUBLIC_API_BASE_URL deve começar com http:// ou https://.",
    );
  }

  // Com caminho (por exemplo, /api/v1), o prefixo sairia duplicado.
  if (!/^https?:\/\/[^/?#]+\/*$/i.test(rawApiBaseUrl)) {
    throw new Error(
      `EXPO_PUBLIC_API_BASE_URL deve ter só o endereço do servidor, sem caminho: o app acrescenta ${API_PATH_PREFIX}.`,
    );
  }

  return rawApiBaseUrl.replace(/\/+$/, "");
}
