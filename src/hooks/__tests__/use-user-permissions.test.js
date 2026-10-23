// Falha ao consultar as permissões é erro com nova tentativa, e não falta de
// permissão (TASK-ORG-012).
// O mesmo objeto a cada renderização, como no `AuthProvider`; o último teste
// troca o `user` para simular a retomada da sessão.
const mockAuth = { user: { roles: ["hr"] } };
jest.mock("../useAuth", () => ({ __esModule: true, default: () => mockAuth }));
jest.mock("../../services/permissions/permissions-service", () => ({
  getUserPermissions: jest.fn(),
}));

const { act, create } = require("react-test-renderer");
const React = require("react");
const { useUserPermissionsState } = require("../useUserPermissions");
const { getUserPermissions } = require("../../services/permissions/permissions-service");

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
  getUserPermissions.mockReset();
  mockAuth.user = { roles: ["hr"] };
});

describe("useUserPermissionsState", () => {
  it("marca a falha da consulta como erro, sem confundir com falta de permissão", async () => {
    getUserPermissions.mockRejectedValue(new Error("indisponível"));

    const result = renderHook();
    await flushPromises();

    expect(result.current).toMatchObject({
      permissions: [],
      isLoaded: true,
      hasError: true,
    });
  });

  it("`reload` consulta de novo e limpa o erro", async () => {
    getUserPermissions
      .mockRejectedValueOnce(new Error("indisponível"))
      .mockResolvedValueOnce(["structures.properties.read"]);

    const result = renderHook();
    await flushPromises();

    act(() => result.current.reload());
    expect(result.current.isLoaded).toBe(false);

    await flushPromises();

    expect(getUserPermissions).toHaveBeenCalledTimes(2);
    expect(result.current).toMatchObject({
      permissions: ["structures.properties.read"],
      isLoaded: true,
      hasError: false,
    });
  });

  // Revisão do sura-app#39: a retomada da sessão traz um `user` novo, com os
  // mesmos papéis, e as telas não podem recarregar nem perder uma edição.
  it("não consulta de novo nem troca a lista quando o `user` muda com os mesmos papéis", async () => {
    getUserPermissions.mockResolvedValue(["structures.sectors.read"]);

    const result = renderHook();
    await flushPromises();
    const loaded = result.current.permissions;

    mockAuth.user = { roles: ["hr"] };
    result.rerender();
    await flushPromises();

    expect(getUserPermissions).toHaveBeenCalledTimes(1);
    expect(result.current.isLoaded).toBe(true);
    expect(result.current.permissions).toBe(loaded);
  });

  // TASK-AUTH-040: com os mocks desligados, a consulta é `GET /auth/me/permissions`.
  // Sem sessão, ela iria sem token e dispararia a recuperação do HTTP 401.
  it("no logout, limpa a lista na hora e não consulta sem sessão", async () => {
    getUserPermissions.mockResolvedValue(["users.users.read"]);

    const result = renderHook();
    await flushPromises();
    expect(result.current.permissions).toEqual(["users.users.read"]);

    mockAuth.user = null;
    result.rerender();
    await flushPromises();

    expect(getUserPermissions).toHaveBeenCalledTimes(1);
    expect(result.current).toMatchObject({ permissions: [], isLoaded: true, hasError: false });
  });

  it("consulta de novo quando entra outro usuário com os mesmos papéis", async () => {
    getUserPermissions
      .mockResolvedValueOnce(["users.users.read"])
      .mockResolvedValueOnce(["structures.sectors.read"]);
    mockAuth.user = { id: "user-a", roles: ["hr"] };

    const result = renderHook();
    await flushPromises();

    mockAuth.user = { id: "user-b", roles: ["hr"] };
    result.rerender();
    expect(result.current).toMatchObject({ permissions: [], isLoaded: false });

    await flushPromises();

    expect(getUserPermissions).toHaveBeenCalledTimes(2);
    expect(result.current.permissions).toEqual(["structures.sectors.read"]);
  });
});
