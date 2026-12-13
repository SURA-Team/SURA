// "Ver todos" do setor na propriedade e os setores no detalhe da propriedade,
// no modo API (SPEC-009, T025; história 1, cenários 3 e 6): 10 por página com
// "Mostrar mais", o toque no setor abre o PROP 05, "+n setores" mostra os
// demais na mesma tela, e os setores `withoutCollaborators` ficam ocultos (ou
// todos aparecem, quando o campo não vem). Nenhuma chamada de rede acontece.
process.env.EXPO_PUBLIC_USE_MOCKS = "false";
process.env.EXPO_PUBLIC_API_BASE_URL = "https://api.sura.test/";

jest.setTimeout(20000);

const mockSession = { user: { id: "user-1", roles: ["manager"] }, params: {} };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => false },
    useFocusEffect: (effect) => useEffect(effect, [effect]),
    useLocalSearchParams: () => mockSession.params,
  };
});
jest.mock("expo-image", () => ({ Image: "ExpoImage" }));
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/components/layout/KeyboardAwareScrollView", () => {
  const { View } = require("react-native");
  return ({ children }) => require("react").createElement(View, null, children);
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const Button = require("@/components/ui/Button").default;
const Chip = require("@/components/ui/Chip").default;
const permissionsService = require("@/services/permissions/permissions-service");
const propertiesService = require("@/services/properties/properties-service");
const propertySectorsService = require("@/services/property-sectors/property-sectors-service");
const CollaboratorsScreen =
  require("../../../app/properties/[id]/sectors/[sectorId]/collaborators").default;
const PropertyDetailsScreen = require("../../../app/properties/[id]/index").default;

const { PERMISSIONS } = permissionsService;
const TOTAL = 23;

let renderer;

function person(index) {
  return {
    id: `user-${index}`,
    name: `Pessoa ${index}`,
    sector: { id: "sector-1", name: "Financeiro" },
    jobTitle: { id: "jt-1", name: "Analista" },
  };
}

function servePages() {
  return jest
    .spyOn(propertySectorsService, "listPropertySectorCollaborators")
    .mockImplementation(async (_, __, { page, pageSize }) => {
      const start = (page - 1) * pageSize;
      const count = Math.max(0, Math.min(pageSize, TOTAL - start));
      return {
        items: Array.from({ length: count }, (_item, index) => person(start + index + 1)),
        pagination: { page, pageSize, totalItems: TOTAL, totalPages: Math.ceil(TOTAL / pageSize) },
      };
    });
}

async function render(Screen, params) {
  mockSession.params = params;
  await act(async () => {
    renderer = create(React.createElement(Screen));
  });
  await act(async () => {});
}

function texts() {
  return renderer.root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function buttonStartingWith(prefix) {
  return renderer.root.findAll(
    (node) => node.type === Button && String(node.props.label).startsWith(prefix),
  )[0];
}

function chipLabels() {
  return renderer.root.findAllByType(Chip).map((chip) => chip.props.label);
}

beforeEach(() => {
  globalThis.fetch = jest.fn(() => {
    throw new Error("O teste não deve chamar a rede.");
  });
  router.push.mockClear();
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
  delete globalThis.fetch;
});

describe("\"Ver todos\" (US1-3)", () => {
  it("pagina de 10 em 10 com \"Mostrar mais\", até a última página", async () => {
    const list = servePages();

    await render(CollaboratorsScreen, { id: "property-1", sectorId: "sector-1" });

    expect(texts()).toContain("Mostrando 10 de 23 colaboradores");
    expect(texts()).toContain("Pessoa 10");
    expect(texts()).not.toContain("Pessoa 11");
    expect(list).toHaveBeenLastCalledWith("property-1", "sector-1", { page: 1, pageSize: 10 });

    await act(async () => {
      await buttonStartingWith("Mostrar mais").props.onPress();
    });
    expect(list).toHaveBeenLastCalledWith("property-1", "sector-1", { page: 2, pageSize: 10 });
    expect(texts()).toContain("Mostrando 20 de 23 colaboradores");
    expect(buttonStartingWith("Mostrar mais").props.label).toBe("Mostrar mais 3");

    await act(async () => {
      await buttonStartingWith("Mostrar mais").props.onPress();
    });
    expect(texts()).toContain("Mostrando 23 de 23 colaboradores");
    expect(texts()).toContain("Pessoa 23");
    expect(buttonStartingWith("Mostrar mais")).toBeUndefined();
    expect(globalThis.fetch).not.toHaveBeenCalled();
  });
  it("tem o título com o setor, a propriedade, a contagem e \"cargo · propriedade\" (PROP 09.05)", async () => {
    servePages();

    await render(CollaboratorsScreen, {
      id: "property-1",
      sectorId: "sector-1",
      propertyName: "Sede Curitiba",
      sectorName: "Financeiro",
    });

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Colaboradores do setor Financeiro",
        "Sede Curitiba",
        "23 colaboradores",
        "Analista · Sede Curitiba",
      ]),
    );
  });

  it("sem internet ao carregar mais, mantém a lista com a faixa do PROP 09.47", async () => {
    const list = servePages();
    await render(CollaboratorsScreen, { id: "property-1", sectorId: "sector-1" });
    list.mockRejectedValueOnce(Object.assign(new Error("sem rede"), { status: 0 }));

    await act(async () => {
      await buttonStartingWith("Mostrar mais").props.onPress();
    });

    expect(texts()).toContain("Sem internet. Você está vendo os últimos dados carregados.");
    expect(texts()).toContain("Pessoa 10");
  });

  it("com erro ao carregar, mostra o estado do PROP 09.44", async () => {
    jest
      .spyOn(propertySectorsService, "listPropertySectorCollaborators")
      .mockRejectedValue(Object.assign(new Error("falha"), { status: 500, code: "INTERNAL_ERROR" }));

    await render(CollaboratorsScreen, { id: "property-1", sectorId: "sector-1" });

    expect(texts()).toContain("Não foi possível carregar os colaboradores");
    expect(texts()).toContain("Confira sua internet e tente novamente.");
  });
});

describe("setores no detalhe da propriedade (US1-6)", () => {
  let baseRecord;

  beforeAll(async () => {
    // Uma propriedade do mock, com os setores trocados em cada teste.
    process.env.EXPO_PUBLIC_USE_MOCKS = "true";
    process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";
    baseRecord = await propertiesService.getProperty("property-1");
    process.env.EXPO_PUBLIC_USE_MOCKS = "false";
  });

  function serveProperty(sectors) {
    jest
      .spyOn(permissionsService, "getUserGrants")
      .mockResolvedValue([{ code: PERMISSIONS.PROPERTIES_READ }]);
    jest
      .spyOn(propertiesService, "getProperty")
      .mockResolvedValue({ ...baseRecord, property: { ...baseRecord.property, sectors } });
  }

  it("o toque no setor abre o PROP 05 no modo API, com o nome da propriedade", async () => {
    serveProperty([
      { id: "sector-1", name: "Financeiro", linkStatus: "withCollaborators" },
      { id: "sector-2", name: "Cozinha", linkStatus: "withCollaborators" },
    ]);

    await render(PropertyDetailsScreen, { id: "property-1" });
    const chip = renderer.root.findAllByType(Chip).find((item) => item.props.label === "Financeiro");
    await act(async () => {
      chip.props.onPress();
    });

    expect(router.push).toHaveBeenCalledWith(
      `/properties/property-1/sectors/sector-1?propertyName=${encodeURIComponent(baseRecord.property.name)}&propertyCity=${encodeURIComponent(baseRecord.property.city)}`,
    );
  });

  it("\"+n setores\" mostra os demais na própria tela, também abrindo o PROP 05", async () => {
    serveProperty(
      // O detalhe mostra 5 setores em chips (PROP 05.12, SPEC-005).
      ["A", "B", "C", "D", "E", "F", "G"].map((letter) => ({
        id: `sector-${letter}`,
        name: `Setor ${letter}`,
        linkStatus: "withCollaborators",
      })),
    );

    await render(PropertyDetailsScreen, { id: "property-1" });
    expect(chipLabels()).toContain("+2 setores");
    expect(chipLabels()).not.toContain("Setor G");

    const more = renderer.root.findAllByType(Chip).find((item) => item.props.label === "+2 setores");
    await act(async () => {
      more.props.onPress();
    });

    expect(chipLabels()).toContain("Setor G");
    expect(router.push).not.toHaveBeenCalled();
    const last = renderer.root.findAllByType(Chip).find((item) => item.props.label === "Setor G");
    await act(async () => {
      last.props.onPress();
    });
    expect(router.push.mock.calls[0][0]).toMatch(/^\/properties\/property-1\/sectors\/sector-G\?/);
  });

  it("oculta os setores sem colaboradores (DOC-068, q5)", async () => {
    serveProperty([
      { id: "sector-1", name: "Financeiro", linkStatus: "withCollaborators" },
      { id: "sector-2", name: "Cozinha", linkStatus: "withoutCollaborators" },
    ]);

    await render(PropertyDetailsScreen, { id: "property-1" });

    expect(chipLabels()).toContain("Financeiro");
    expect(chipLabels()).not.toContain("Cozinha");
  });

  it("sem `linkStatus` (Serviço de Usuários fora), mostra todos os setores", async () => {
    serveProperty([
      { id: "sector-1", name: "Financeiro" },
      { id: "sector-2", name: "Cozinha" },
    ]);

    await render(PropertyDetailsScreen, { id: "property-1" });

    expect(chipLabels()).toEqual(expect.arrayContaining(["Financeiro", "Cozinha"]));
  });
});
