import { selectServiceImplementation } from "../service-mode";
import * as apiImplementation from "./network-service.api";
import * as mockImplementation from "./network-service.mock";

// Fachada da verificação de conexão usada pela retomada de acesso. O refresh
// token só serve ao mock, para escolher o cenário da conta; a implementação
// real o ignora e nunca o envia a lugar nenhum.
export async function isOnline({ refreshToken } = {}) {
  return selectServiceImplementation(
    apiImplementation,
    mockImplementation,
  ).isOnline({ refreshToken });
}
