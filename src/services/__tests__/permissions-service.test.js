process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const { getUserPermissions } = require("../permissions/permissions-service");
const {
  MOCK_USER_PERMISSIONS,
} = require("../mocks/fixtures/permissions-fixtures");

describe("getUserPermissions", () => {
  it("resolve com a lista de permissões do usuário", async () => {
    await expect(getUserPermissions()).resolves.toEqual([
      ...MOCK_USER_PERMISSIONS,
    ]);
  });

  it("inclui a permissão que libera o menu de propriedades", async () => {
    await expect(getUserPermissions()).resolves.toContain(
      "structures.properties.read",
    );
  });

  it("retorna uma cópia, protegendo a fixture de mutações da tela", async () => {
    const permissions = await getUserPermissions();
    permissions.push("permissao.injetada");

    await expect(getUserPermissions()).resolves.toEqual([
      ...MOCK_USER_PERMISSIONS,
    ]);
  });
});
