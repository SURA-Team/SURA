// SPEC-011, história 4 (SET 11.02): sem o Serviço de Usuários, o número vira
// "—", nunca zero; fora do alcance, o campo não vem e nada é mostrado.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return { useFocusEffect: (effect) => useEffect(effect, [effect]) };
});
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/hooks/useDebouncedValue", () => (value) => value);
jest.mock("@/services/sectors/sectors-service", () => {
  const actual = jest.requireActual("@/services/sectors/sectors-service");
  return {
    ...actual,
    listSectorPropertyManagement: jest.fn(actual.listSectorPropertyManagement),
  };
});

const React = require("react");
const { act, create } = require("react-test-renderer");
const { setMockUsersServiceAvailable } = require("@/services/mocks/fixtures/sectors-fixtures");
const sectorsService = require("@/services/sectors/sectors-service");
const SectorUnitsCard = require("../components/SectorUnitsCard").default;

const WARNING =
  "Não foi possível mostrar o tamanho das equipes agora. Os responsáveis aparecem normalmente.";
const ROLES = ["admin"];

let renderer;

async function render() {
  await act(async () => {
    renderer = create(
      React.createElement(SectorUnitsCard, {
        roles: ROLES,
        sectorId: "sector-recepcao",
        sectorName: "Recepção",
      }),
    );
  });
  await act(async () => {});
}

function texts() {
  return renderer.root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  setMockUsersServiceAvailable(true);
});

describe("Gestão por unidade sem os números", () => {
  it("com o Serviço de Usuários fora, avisa e mostra \"—\" na equipe", async () => {
    setMockUsersServiceAvailable(false);
    await render();

    expect(texts()).toContain(WARNING);
    expect(texts()).toContain("—");
    expect(texts()).not.toContain("0 pessoas");
    // Sem o nome, o responsável continua apontado.
    expect(texts()).toContain("Indisponível");
  });

  it("sem o campo da equipe (fora do alcance), não mostra número nem aviso", async () => {
    sectorsService.listSectorPropertyManagement.mockResolvedValueOnce({
      items: [
        {
          property: { id: "property-1", name: "Hotel Central", status: "active" },
          primaryManager: { id: "user-1", name: "Ana Souza" },
        },
      ],
      pagination: { page: 1, pageSize: 10, totalItems: 1, totalPages: 1 },
    });
    await render();

    expect(texts()).toEqual(expect.arrayContaining(["Hotel Central", "Ana Souza"]));
    expect(texts()).not.toContain("Equipe");
    expect(texts()).not.toContain("—");
    expect(texts()).not.toContain(WARNING);
  });

  it("com o serviço de volta, o aviso some (cenário 4.3)", async () => {
    await render();

    expect(texts()).not.toContain(WARNING);
    expect(texts()).not.toContain("—");
  });
});
