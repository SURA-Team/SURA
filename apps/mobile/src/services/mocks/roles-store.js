import { MOCK_ROLES, seedPermissionsOf } from "./fixtures/roles-fixtures";

// Perfis vigentes no mock de cliente (ADR-021), com as permissões das fixtures
// mais as gravadas na execução atual por `replaceRolePermissions`. O estado vive
// só em memória.

const permissionsByRole = new Map();

function permissionsOf(code) {
  return permissionsByRole.get(code) ?? seedPermissionsOf(code);
}

/** Perfis no formato `Role`, com as permissões vigentes. */
export function allRoleRecords() {
  return MOCK_ROLES.map((role) => ({
    ...role,
    permissions: role.protected ? [] : permissionsOf(role.code).map((item) => ({ ...item })),
  }));
}

export function findRoleRecord(code) {
  return allRoleRecords().find((role) => role.code === code);
}

export function saveRolePermissions(code, permissions) {
  permissionsByRole.set(
    code,
    permissions.map((item) => (item.scope ? { code: item.code, scope: item.scope } : { code: item.code })),
  );
}

/** Volta ao estado das fixtures. Usado pelos testes. */
export function resetRoles() {
  permissionsByRole.clear();
}
