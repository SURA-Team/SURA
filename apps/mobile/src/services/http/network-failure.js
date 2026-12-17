const NETWORK_FAILURE_CODES = new Set(["NETWORK_ERROR", "REQUEST_TIMEOUT"]);

/**
 * Se o pedido falhou por falta de conexão, sem resposta do servidor. Separa
 * "Sem internet" das demais falhas, como a indisponibilidade (503), que têm
 * outro texto (SPEC-015, research D12).
 */
export function isNetworkFailure(error) {
  return error?.status === 0 || NETWORK_FAILURE_CODES.has(error?.code);
}
