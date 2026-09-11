process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const { getUserPermissions } = require("../permissions/permissions-service");
const {
  MOCK_DEFAULT_PERMISSIONS,
} = require("../mocks/fixtures/permissions-fixtures");
const { MOCK_ROLES } = require("../mocks/fixtures/auth-fixtures");

const CREATE_PERMISSION = "structures.properties.create";
const READ_PERMISSION = "structures.properties.read";

describe("getUserPermissions", () => {
  it("resolve com as permissões do perfil comum quando não há papel", async () => {
    await expect(getUserPermissions()).resolves.toEqual([
      ...MOCK_DEFAULT_PERMISSIONS,
    ]);
  });

  it("inclui a permissão que libera o menu de propriedades", async () => {
    await expect(getUserPermissions()).resolves.toContain(READ_PERMISSION);
  });

  it("retorna uma cópia, protegendo a fixture de mutações da tela", async () => {
    const permissions = await getUserPermissions();
    permissions.push("permissao.injetada");

    await expect(getUserPermissions()).resolves.toEqual([
      ...MOCK_DEFAULT_PERMISSIONS,
    ]);
  });

  describe("cadastro de propriedades", () => {
    it.each([MOCK_ROLES.ADMIN, MOCK_ROLES.HR])(
      "libera o cadastro para %s",
      async (role) => {
        await expect(getUserPermissions({ roles: [role] })).resolves.toContain(
          CREATE_PERMISSION,
        );
      },
    );

    it.each([MOCK_ROLES.MANAGER, MOCK_ROLES.EMPLOYEE])(
      "não libera o cadastro para %s",
      async (role) => {
        const permissions = await getUserPermissions({ roles: [role] });

        expect(permissions).toContain(READ_PERMISSION);
        expect(permissions).not.toContain(CREATE_PERMISSION);
      },
    );

    it("ignora papéis desconhecidos", async () => {
      await expect(
        getUserPermissions({ roles: ["papel-inexistente"] }),
      ).resolves.toEqual([]);
    });

    it("soma as permissões de todos os papéis, sem repetir", async () => {
      const permissions = await getUserPermissions({
        roles: [MOCK_ROLES.MANAGER, MOCK_ROLES.HR],
      });

      expect(permissions).toContain(CREATE_PERMISSION);
      expect(permissions).toEqual([...new Set(permissions)]);
    });
  });
});
