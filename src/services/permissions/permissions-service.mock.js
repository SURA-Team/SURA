import { mockLatency } from "../mocks/mock-latency";
import { MOCK_USER_PERMISSIONS } from "../mocks/fixtures/permissions-fixtures";

// Mantem o mesmo contrato assincrono que sera usado pela API de permissoes.
export async function getUserPermissions() {
  await mockLatency();

  return [...MOCK_USER_PERMISSIONS];
}
