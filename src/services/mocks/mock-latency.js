import { getMockLatencyMs } from "../../config/env";

// Multiplicador aplicado ao cenario de timeout, para que a espera seja bem mais
// longa que a latencia normal sem tornar os testes lentos.
const TIMEOUT_LATENCY_FACTOR = 8;

function wait(delayMs) {
  if (!delayMs) return Promise.resolve();

  return new Promise((resolve) => {
    setTimeout(resolve, delayMs);
  });
}

/**
 * Latencia artificial dos mocks. Sem espera quando a configuracao e zero, o que
 * mantem os testes automatizados rapidos.
 */
export function mockLatency(overrideMs) {
  return wait(overrideMs ?? getMockLatencyMs());
}

/** Espera longa usada apenas pelo cenario deterministico de timeout. */
export function mockTimeoutLatency() {
  return wait(getMockLatencyMs() * TIMEOUT_LATENCY_FACTOR);
}
