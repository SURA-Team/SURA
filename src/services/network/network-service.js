import { selectServiceImplementation } from "../service-mode";
import * as apiImplementation from "./network-service.api";
import * as mockImplementation from "./network-service.mock";

// O refresh token só é usado pelo mock, para achar a conta; a versão real o
// ignora.
export async function isOnline({ refreshToken } = {}) {
  return selectServiceImplementation(
    apiImplementation,
    mockImplementation,
  ).isOnline({ refreshToken });
}
