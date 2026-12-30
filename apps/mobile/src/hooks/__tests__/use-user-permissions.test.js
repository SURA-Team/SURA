// Falha ao consultar as permissões é erro com nova tentativa, e não falta de
// permissão (TASK-ORG-012). Concessões com escopo valem só no alcance do
// vínculo da própria pessoa (SPEC-020, pesquisa D11; DEC-016, q6).
// O mesmo objeto a cada renderização, como no `AuthProvider`; alguns testes
// trocam o `user` para simular a retomada da sessão.
const mockAuth = { user: { roles: ["hr"] } };
jest.mock("../useAuth", () => ({ __esModule: true, default: () => mockAuth }));
jest.mock("../../services/permissions/permissions-service", () => ({
  getUserGrants: jest.fn(),
}));
jest.mock("../../services/users/users-service", () => ({
  getMyProfile: jest.fn(),
}));

const { act, create } = require("react-test-renderer");
const React = require("react");
const { grantCovers, useUserPermissionsState } = require("../useUserPermissions");
const { getUserGrants } = require("../../services/permissions/permissions-service");
const { getMyProfile } = require("../../services/users/users-service");

const OWN_PROFILE = {
  id: "user-1",
  officialLink: {
    property: { id: "property-1", name: "Sede" },
    sector: { id: "sector-reception", name: "Recepção" },
    jobTitle: { id: "jt-1", name: "Recepcionista" },
  },
};
const OWN_LINK = { propertyId: "property-1", sectorId: "sector-reception" };

function codes(...list) {
  return list.map((code) => ({ code }));
}

function renderHook() {
  const result = { current: null, rerender: null };

  function Probe() {
    result.current = useUserPermissionsState();
    return null;
  }

  let renderer;
  act(() => {
    renderer = create(React.createElement(Probe));
  });
  result.rerender = () => act(() => renderer.update(React.createElement(Probe)));

  return result;
}

async function flushPromises() {
  await act(async () => {});
}

beforeEach(() => {
  getUserGrants.mockReset();
  getMyProfile.mockReset();
  mockAuth.user = { roles: ["hr"] };
});

describe("useUserPermissionsState", () => {
  it("marca a falha da consulta como erro, sem confundir com falta de permissão", async () => {
    getUserGrants.mockRejectedValue(new Error("indisponível"));

    const result = renderHook();
    await flushPromises();

    expect(result.current).toMatchObject({
      permissions: [],
      isLoaded: true,
      hasError: true,
    });
    expect(result.current.can("users.users.read")).toBe(false);
  });

  it("`reload` consulta de novo e limpa o erro", async () => {
    getUserGrants
      .mockRejectedValueOnce(new Error("indisponível"))
      .mockResolvedValueOnce(codes("structures.properties.read"));

    const result = renderHook();
    await flushPromises();

    act(() => result.current.reload());
    expect(result.current.isLoaded).toBe(false);

    await flushPromises();

    expect(getUserGrants).toHaveBeenCalledTimes(2);
    expect(result.current).toMatchObject({
      permissions: ["structures.properties.read"],
      isLoaded: true,
      hasError: false,
    });
  });

  it("`refresh` consulta de novo sem tirar da tela o que já valia, mesmo se falhar", async () => {
    getUserGrants.mockResolvedValueOnce(codes("structures.properties.read"));
    const result = renderHook();
    await flushPromises();
    const loaded = { permissions: ["structures.properties.read"], isLoaded: true, hasError: false };

    getUserGrants.mockRejectedValueOnce(new Error("sem internet"));
    act(() => result.current.refresh());
    expect(result.current).toMatchObject(loaded);
    await flushPromises();
    expect(getUserGrants).toHaveBeenCalledTimes(2);
    expect(result.current).toMatchObject(loaded);

    getUserGrants.mockResolvedValueOnce(codes("structures.sectors.read"));
    act(() => result.current.refresh());
    await flushPromises();
    expect(result.current).toMatchObject({ ...loaded, permissions: ["structures.sectors.read"] });
  });

  it("`refresh` limpa o erro da primeira consulta, e `reload` mostra o da nova", async () => {
    getUserGrants.mockRejectedValueOnce(new Error("sem internet"));
    const result = renderHook();
    await flushPromises();
    expect(result.current.hasError).toBe(true);

    getUserGrants.mockResolvedValueOnce(codes("structures.properties.read"));
    act(() => result.current.refresh());
    await flushPromises();
    expect(result.current).toMatchObject({
      permissions: ["structures.properties.read"],
      hasError: false,
    });

    getUserGrants.mockRejectedValueOnce(new Error("sem internet"));
    act(() => result.current.reload());
    await flushPromises();
    expect(result.current).toMatchObject({ permissions: [], isLoaded: true, hasError: true });
  });

  // Revisão do sura-app#39: a retomada da sessão traz um `user` novo, com os
  // mesmos papéis, e as telas não podem recarregar nem perder uma edição.
  it("não consulta de novo nem troca a lista quando o `user` muda com os mesmos papéis", async () => {
    getUserGrants.mockResolvedValue(codes("structures.sectors.read"));

    const result = renderHook();
    await flushPromises();
    const loaded = result.current.permissions;

    mockAuth.user = { roles: ["hr"] };
    result.rerender();
    await flushPromises();

    expect(getUserGrants).toHaveBeenCalledTimes(1);
    expect(result.current.isLoaded).toBe(true);
    expect(result.current.permissions).toBe(loaded);
  });

  // TASK-AUTH-040: com os mocks desligados, a consulta é `GET /auth/me/permissions`.
  // Sem sessão, ela iria sem token e dispararia a recuperação do HTTP 401.
  it("no logout, limpa a lista na hora e não consulta sem sessão", async () => {
    getUserGrants.mockResolvedValue(codes("users.users.read"));

    const result = renderHook();
    await flushPromises();
    expect(result.current.permissions).toEqual(["users.users.read"]);

    mockAuth.user = null;
    result.rerender();
    await flushPromises();

    expect(getUserGrants).toHaveBeenCalledTimes(1);
    expect(result.current).toMatchObject({ permissions: [], isLoaded: true, hasError: false });
  });

  it("consulta de novo quando entra outro usuário com os mesmos papéis", async () => {
    getUserGrants
      .mockResolvedValueOnce(codes("users.users.read"))
      .mockResolvedValueOnce(codes("structures.sectors.read"));
    mockAuth.user = { id: "user-a", roles: ["hr"] };

    const result = renderHook();
    await flushPromises();

    mockAuth.user = { id: "user-b", roles: ["hr"] };
    result.rerender();
    expect(result.current).toMatchObject({ permissions: [], isLoaded: false });

    await flushPromises();

    expect(getUserGrants).toHaveBeenCalledTimes(2);
    expect(result.current.permissions).toEqual(["structures.sectors.read"]);
  });

  it("sem concessão com escopo, não lê o vínculo e concede para qualquer alvo", async () => {
    getUserGrants.mockResolvedValue(codes("structures.properties.update"));

    const result = renderHook();
    await flushPromises();

    expect(getMyProfile).not.toHaveBeenCalled();
    expect(result.current.can("structures.properties.update", { propertyId: "property-9" })).toBe(
      true,
    );
  });

  it("com escopo, lê o próprio vínculo e concede só dentro do alcance", async () => {
    getUserGrants.mockResolvedValue([
      { code: "users.users.read", scope: "property" },
      { code: "users.users.transfer", scope: "sector" },
    ]);
    getMyProfile.mockResolvedValue(OWN_PROFILE);
    mockAuth.user = { id: "user-1", roles: ["gerente"], email: "eu@exemplo.com" };

    const result = renderHook();
    await flushPromises();

    expect(getMyProfile).toHaveBeenCalledWith({
      roles: ["gerente"],
      userId: "user-1",
      email: "eu@exemplo.com",
    });
    const { can } = result.current;
    // Sem alvo, o servidor limita o resultado.
    expect(can("users.users.read")).toBe(true);
    expect(can("users.users.read", { propertyId: "property-1", sectorId: "sector-kitchen" })).toBe(
      true,
    );
    expect(can("users.users.read", { propertyId: "property-2" })).toBe(false);
    expect(can("users.users.transfer", OWN_LINK)).toBe(true);
    // O mesmo setor em outra propriedade fica fora (ADR-017).
    expect(
      can("users.users.transfer", { propertyId: "property-2", sectorId: "sector-reception" }),
    ).toBe(false);
    expect(result.current.permissions).toEqual(["users.users.read", "users.users.transfer"]);
  });

  // SPEC-015, research D6: o escopo do convite sai das concessões e do vínculo.
  it("expõe as concessões com o escopo e o vínculo lido", async () => {
    const grants = [{ code: "users.invitations.create", scope: "sector" }];
    getUserGrants.mockResolvedValue(grants);
    getMyProfile.mockResolvedValue(OWN_PROFILE);

    const result = renderHook();
    expect(result.current).toMatchObject({ grants: [], link: null });
    await flushPromises();

    expect(result.current.grants).toEqual(grants);
    expect(result.current.link).toEqual(OWN_LINK);

    // No logout, as concessões e o vínculo saem na hora.
    mockAuth.user = null;
    result.rerender();
    expect(result.current).toMatchObject({ grants: [], link: null });
  });

  it("sem concessão com escopo, o vínculo exposto é nulo", async () => {
    getUserGrants.mockResolvedValue(codes("users.invitations.create"));

    const result = renderHook();
    await flushPromises();

    expect(result.current.grants).toEqual(codes("users.invitations.create"));
    expect(result.current.link).toBeNull();
  });

  it("a concessão sem escopo, de outro perfil, prevalece", async () => {
    getUserGrants.mockResolvedValue([
      { code: "users.users.read", scope: "property" },
      { code: "users.users.read" },
    ]);
    getMyProfile.mockResolvedValue(OWN_PROFILE);

    const result = renderHook();
    await flushPromises();

    expect(result.current.can("users.users.read", { propertyId: "property-2" })).toBe(true);
  });

  it("com escopo e sem vínculo oficial, a concessão com escopo não vale", async () => {
    getUserGrants.mockResolvedValue([{ code: "users.users.read", scope: "property" }]);
    getMyProfile.mockResolvedValue({ id: "user-1" });

    const result = renderHook();
    await flushPromises();

    expect(result.current).toMatchObject({ permissions: [], hasError: false });
    expect(result.current.can("users.users.read")).toBe(false);
  });

  // DEC-016, q6: as concessões com escopo deixam de valer, as sem escopo
  // continuam, e a tela mostra o estado de erro.
  it("se a leitura do vínculo falhar, só as concessões sem escopo valem e o erro é exposto", async () => {
    getUserGrants.mockResolvedValue([
      { code: "users.users.read", scope: "property" },
      { code: "files.files.read" },
    ]);
    getMyProfile.mockRejectedValue(new Error("indisponível"));

    const result = renderHook();
    await flushPromises();

    expect(result.current).toMatchObject({
      permissions: ["files.files.read"],
      link: null,
      isLoaded: true,
      hasError: true,
    });
    expect(result.current.can("users.users.read")).toBe(false);
    expect(result.current.can("files.files.read")).toBe(true);
  });
});

// SPEC-012, T045 (FR-008 e pesquisa D12): `structures.history.read` aceita o
// escopo `property`. Na propriedade e no setor dela, a tela confere com o
// `propertyId`; no setor e no cargo, com o alvo vazio, que só a concessão sem
// escopo atende, como no servidor.
describe("permissão do histórico", () => {
  const { PERMISSIONS } = jest.requireActual("../../services/permissions/permissions-service");

  it("só com escopo `property`, vale na própria propriedade e em nenhum setor ou cargo", async () => {
    getUserGrants.mockResolvedValue([{ code: PERMISSIONS.HISTORY_READ, scope: "property" }]);
    getMyProfile.mockResolvedValue(OWN_PROFILE);

    const result = renderHook();
    await flushPromises();
    const { can } = result.current;

    expect(PERMISSIONS.HISTORY_READ).toBe("structures.history.read");
    expect(can(PERMISSIONS.HISTORY_READ, { propertyId: "property-1" })).toBe(true);
    expect(can(PERMISSIONS.HISTORY_READ, { propertyId: "property-2" })).toBe(false);
    expect(can(PERMISSIONS.HISTORY_READ, {})).toBe(false);
    // `permissions` e `can` sem alvo aceitam a concessão com escopo de quem tem
    // vínculo: por isso não servem à conferência de setor e de cargo.
    expect(result.current.permissions).toContain(PERMISSIONS.HISTORY_READ);
  });

  it("sem escopo, vale em qualquer propriedade, setor ou cargo", async () => {
    getUserGrants.mockResolvedValue(codes(PERMISSIONS.HISTORY_READ));

    const result = renderHook();
    await flushPromises();

    expect(result.current.can(PERMISSIONS.HISTORY_READ, { propertyId: "property-2" })).toBe(true);
    expect(result.current.can(PERMISSIONS.HISTORY_READ, {})).toBe(true);
  });
});

describe("grantCovers", () => {
  it("escopo que a interface não avalia não vale", () => {
    expect(grantCovers({ code: "x", scope: "team" }, OWN_LINK, OWN_LINK)).toBe(false);
    expect(grantCovers({ code: "x", scope: "team" }, OWN_LINK)).toBe(false);
  });

  it("alvo sem propriedade não é alcançado por escopo", () => {
    expect(grantCovers({ code: "x", scope: "property" }, OWN_LINK, {})).toBe(false);
  });
});
