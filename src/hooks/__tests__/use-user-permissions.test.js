// Falha ao consultar as permissões é erro com nova tentativa, e não falta de
// permissão (TASK-ORG-012).
// Mesmo usuário a cada renderização, como no `AuthProvider`: `roles` novo a
// cada chamada repetiria a consulta sem parar.
jest.mock("../useAuth", () => {
  const auth = { user: { roles: ["hr"] } };
  return { __esModule: true, default: () => auth };
});
jest.mock("../../services/permissions/permissions-service", () => ({
  getUserPermissions: jest.fn(),
}));

const { act, create } = require("react-test-renderer");
const React = require("react");
const { useUserPermissionsState } = require("../useUserPermissions");
const { getUserPermissions } = require("../../services/permissions/permissions-service");

function renderHook() {
  const result = { current: null };

  function Probe() {
    result.current = useUserPermissionsState();
    return null;
  }

  act(() => {
    create(React.createElement(Probe));
  });

  return result;
}

async function flushPromises() {
  await act(async () => {});
}

beforeEach(() => {
  getUserPermissions.mockReset();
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
});
