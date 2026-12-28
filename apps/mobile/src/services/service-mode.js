import { isMockModeEnabled } from "../config/env";

/**
 * Ponto unico de escolha entre implementacao real e mockada.
 *
 * Telas, componentes, hooks e providers nunca decidem entre mock e API: eles
 * importam sempre o modulo de servico, que resolve a implementacao aqui.
 */
export function selectServiceImplementation(
  realImplementation,
  mockImplementation,
) {
  return isMockModeEnabled() ? mockImplementation : realImplementation;
}
