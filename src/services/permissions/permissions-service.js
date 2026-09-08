const MOCK_USER_PERMISSIONS = Object.freeze([
  "structures.properties.read",
]);

// Mantem o mesmo contrato assincrono que sera usado pela API de permissoes.
export async function getUserPermissions() {
  return Promise.resolve([...MOCK_USER_PERMISSIONS]);
}
