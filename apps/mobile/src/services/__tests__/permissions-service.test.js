process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const {
  PERMISSIONS,
  getUserGrants,
  getUserPermissions,
} = require("../permissions/permissions-service");
const {
  MOCK_DEFAULT_PERMISSIONS,
} = require("../mocks/fixtures/permissions-fixtures");
const { ROLES } = require("../permissions/roles");

const CREATE_PERMISSION = "structures.properties.create";
const READ_PERMISSION = "structures.properties.read";
const UPDATE_PERMISSION = "structures.properties.update";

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
    it.each([ROLES.ADMIN, ROLES.HR])(
      "libera o cadastro para %s",
      async (role) => {
        await expect(getUserPermissions({ roles: [role] })).resolves.toContain(
          CREATE_PERMISSION,
        );
      },
    );

    it.each([ROLES.MANAGER, ROLES.EMPLOYEE])(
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
        roles: [ROLES.MANAGER, ROLES.HR],
      });

      expect(permissions).toContain(CREATE_PERMISSION);
      expect(permissions).toEqual([...new Set(permissions)]);
    });
  });

  it("só o administrador lê os colaboradores vinculados (SPEC-018)", async () => {
    const LINKS_READ_PERMISSION = "users.links.read";

    await expect(getUserPermissions({ roles: [ROLES.ADMIN] })).resolves.toContain(LINKS_READ_PERMISSION);
    for (const role of [ROLES.HR, ROLES.MANAGER, ROLES.EMPLOYEE]) {
      await expect(getUserPermissions({ roles: [role] })).resolves.not.toContain(LINKS_READ_PERMISSION);
    }
  });

  describe("reativação de usuários (SPEC-016, cenário 2.3)", () => {
    it("usa o código do contrato e chega a quem reativa, e não ao `leitor`", async () => {
      expect(PERMISSIONS.USERS_REACTIVATE).toBe("users.users.reactivate");

      for (const role of [ROLES.ADMIN, "reativador", "reativador-completo"]) {
        await expect(getUserPermissions({ roles: [role] })).resolves.toContain(
          PERMISSIONS.USERS_REACTIVATE,
        );
      }
      await expect(getUserPermissions({ roles: ["leitor"] })).resolves.toEqual([
        PERMISSIONS.USERS_READ,
      ]);
    });
  });

  describe("edição de setores", () => {
    const SECTORS_UPDATE_PERMISSION = "structures.sectors.update";

    it.each([ROLES.ADMIN, ROLES.HR])("libera para %s", async (role) => {
      await expect(getUserPermissions({ roles: [role] })).resolves.toContain(
        SECTORS_UPDATE_PERMISSION,
      );
    });

    it.each([ROLES.MANAGER, ROLES.EMPLOYEE])("não libera para %s", async (role) => {
      await expect(
        getUserPermissions({ roles: [role] }),
      ).resolves.not.toContain(SECTORS_UPDATE_PERMISSION);
    });
  });

  describe("edição de propriedades", () => {
    it.each([ROLES.ADMIN, ROLES.HR])(
      "libera a edição para %s",
      async (role) => {
        await expect(getUserPermissions({ roles: [role] })).resolves.toContain(
          UPDATE_PERMISSION,
        );
      },
    );

    it.each([ROLES.MANAGER, ROLES.EMPLOYEE])(
      "não libera a edição para %s",
      async (role) => {
        const permissions = await getUserPermissions({ roles: [role] });

        expect(permissions).toContain(READ_PERMISSION);
        expect(permissions).not.toContain(UPDATE_PERMISSION);
      },
    );
  });
});

describe("getUserGrants no mock", () => {
  it("devolve as permissões do papel como concessões sem escopo", async () => {
    const grants = await getUserGrants({ roles: [ROLES.ADMIN] });
    const permissions = await getUserPermissions({ roles: [ROLES.ADMIN] });

    expect(grants.map((grant) => grant.code)).toEqual(permissions);
    expect(grants.every((grant) => grant.scope === undefined)).toBe(true);
  });

  it("dá os responsáveis do setor na propriedade a quem altera os setores do tipo", async () => {
    const permissions = await getUserPermissions({ roles: [ROLES.HR] });

    expect(permissions).toContain("structures.propertySectorManagers.update");
  });
});
