// Edição dos responsáveis do setor na propriedade no modo API (SPEC-009, T037;
// PROP 05.1, história 2): cenários 1, 3, 5, 6 e 8, o 403, o 503 sem gravar, o
// 404 do setor retirado do tipo durante a edição, o offline sem salvar e o
// descarte na saída (casos de borda). O cenário 7 está em
// `property-sector-screen.test.js`. Nenhuma chamada de rede acontece.
process.env.EXPO_PUBLIC_USE_MOCKS = "false";
process.env.EXPO_PUBLIC_API_BASE_URL = "https://api.sura.test/";

jest.setTimeout(20000);

const mockSession = { user: { id: "user-1", roles: ["admin"] }, params: {} };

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
const AppModal = require("@/components/ui/AppModal").default;
const AutocompleteField = require("@/components/ui/AutocompleteField").default;
const Button = require("@/components/ui/Button").default;
const { ApiRequestError } = require("@/services/http/errors");
const permissionsService = require("@/services/permissions/permissions-service");
const propertiesService = require("@/services/properties/properties-service");
const propertySectorsService = require("@/services/property-sectors/property-sectors-service");
const EditScreen = require("../../../app/properties/[id]/sectors/[sectorId]/edit").default;
const PropertyDetailsScreen = require("../../../app/properties/[id]/index").default;

const PARAMS = { id: "property-1", sectorId: "sector-1", propertyName: "Sede Curitiba" };
const DETAIL_ROUTE = "/properties/property-1/sectors/sector-1?propertyName=Sede%20Curitiba";

const ANA = { id: "user-1", name: "Ana Souza", primary: true };
const BRUNO = { id: "user-2", name: "Bruno Lima", primary: false };
const CARLA = { id: "user-3", name: "Carla Dias", primary: false };
const DIEGO = {
  id: "user-4",
  name: "Diego Alves",
  sector: { id: "sector-1", name: "Financeiro" },
  jobTitle: { id: "jt-1", name: "Analista" },
};

function detail(managers = [ANA], etag = '"v3"') {
  return {
    propertyId: "property-1",
    sector: { id: "sector-1", code: "FIN", name: "Financeiro", type: "administrative" },
    link: { status: "withCollaborators", propertyType: "hotel" },
    managers,
    reference: { source: "sector", manager: { id: managers[0]?.id, name: managers[0]?.name } },
    collaboratorsCount: 8,
    jobTitles: [{ id: "jt-1", name: "Analista" }],
    etag,
  };
}

let renderer;

function serve(managers) {
  jest.spyOn(permissionsService, "getUserGrants").mockResolvedValue([]);
  jest.spyOn(propertySectorsService, "getPropertySector").mockResolvedValue(detail(managers));
  return jest
    .spyOn(propertySectorsService, "listPropertySectorCollaborators")
    .mockResolvedValue({
      items: [{ ...ANA, sector: DIEGO.sector, jobTitle: DIEGO.jobTitle }, DIEGO],
      pagination: { page: 1, pageSize: 10, totalItems: 2, totalPages: 1 },
    });
}

function replaceWith(result) {
  const spy = jest.spyOn(propertySectorsService, "replacePropertySectorManagers");
  if (result instanceof Error) spy.mockRejectedValue(result);
  else spy.mockResolvedValue(result);
  return spy;
}

async function render(Screen = EditScreen, params = PARAMS) {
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

function button(label) {
  return renderer.root.findAll((node) => node.type === Button && node.props.label === label)[0];
}

async function press(label) {
  await act(async () => {
    await button(label).props.onPress();
  });
}

async function pressRowAction(accessibilityLabel) {
  const target = renderer.root.find(
    (node) => node.props.accessibilityLabel === accessibilityLabel && typeof node.props.onPress === "function",
  );
  await act(async () => {
    target.props.onPress();
  });
}

async function addDiego() {
  await press("Adicionar novo responsável");
  const field = renderer.root.findByType(AutocompleteField);
  await act(async () => {
    field.props.onSelect(DIEGO);
  });
}

function modal() {
  return renderer.root.findByType(AppModal).props;
}

function apiError(status, code, details) {
  return new ApiRequestError("Falha.", { status, code, details });
}

beforeEach(() => {
  globalThis.fetch = jest.fn(() => {
    throw new Error("O teste não deve chamar a rede.");
  });
  router.push.mockClear();
  router.replace.mockClear();
  router.back.mockClear();
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
  delete globalThis.fetch;
});

describe("PROP 05.1 no modo API", () => {
  it("resume o setor com o singular e o plural certos", async () => {
    serve();
    await render();
    expect(texts()).toContain("Sede Curitiba • 8 colaboradores • 1 cargo");

    act(() => renderer.unmount());
    jest.spyOn(propertySectorsService, "getPropertySector").mockResolvedValue({
      ...detail(),
      collaboratorsCount: 1,
      jobTitles: [
        { id: "jt-1", name: "Analista" },
        { id: "jt-2", name: "Coordenador" },
      ],
    });
    await render();
    expect(texts()).toContain("Sede Curitiba • 1 colaborador • 2 cargos");
  });

  it("acrescenta pela busca, troca o principal e salva com If-Match (US2-1)", async () => {
    const search = serve();
    const replace = replaceWith({
      propertyId: "property-1",
      sectorId: "sector-1",
      managers: [
        { id: "user-4", name: "Diego Alves", primary: true },
        { id: "user-1", name: "Ana Souza", primary: false },
      ],
      reference: { source: "sector", manager: { id: "user-4", name: "Diego Alves" } },
      etag: '"v4"',
    });

    await render();
    await press("Adicionar novo responsável");
    const field = renderer.root.findByType(AutocompleteField);
    let options;
    await act(async () => {
      options = await field.props.onSearch("di");
    });
    // Busca de 10 em 10 entre os colaboradores do setor; quem já está não volta.
    expect(search).toHaveBeenCalledWith("property-1", "sector-1", {
      page: 1,
      pageSize: 10,
      search: "di",
    });
    expect(options.map((option) => option.id)).toEqual(["user-4"]);

    await act(async () => {
      field.props.onSelect(DIEGO);
    });
    expect(texts()).toContain("Novo responsável");
    expect(texts()).toContain("Analista");
    await pressRowAction("Tornar principal Diego Alves");
    await press("Salvar alterações");

    expect(replace).toHaveBeenCalledWith(
      "property-1",
      "sector-1",
      {
        managers: [
          { userId: "user-1", primary: false },
          { userId: "user-4", primary: true },
        ],
      },
      { etag: '"v3"', roles: ["admin"] },
    );
    expect(texts()).toContain("Alterações salvas.");
    expect(button("Salvar alterações").props.disabled).toBe(true);
    expect(globalThis.fetch).not.toHaveBeenCalled();
  });

  it("sem o principal e com outros restantes, exige escolher o novo antes de salvar (US2-3)", async () => {
    serve([ANA, BRUNO, CARLA]);
    const replace = replaceWith(new Error("não deve salvar"));

    await render();
    await pressRowAction("Remover Ana Souza");

    expect(texts()).toContain("Escolha o novo principal antes de salvar.");
    expect(button("Salvar alterações").props.disabled).toBe(true);

    await pressRowAction("Tornar principal Carla Dias");
    expect(texts()).not.toContain("Escolha o novo principal antes de salvar.");
    expect(button("Salvar alterações").props.disabled).toBe(false);
    expect(replace).not.toHaveBeenCalled();
  });

  it("com 5 responsáveis, não oferece outro", async () => {
    serve(
      Array.from({ length: 5 }, (_, index) => ({
        id: `user-${index + 1}`,
        name: `Pessoa ${index + 1}`,
        primary: index === 0,
      })),
    );

    await render();

    expect(button("Adicionar novo responsável")).toBeUndefined();
    expect(texts()).toContain("Limite de 5 responsáveis atingido.");
  });

  it("mostra a recusa de validação pelo details.field, sem alterar a lista (US2-5)", async () => {
    serve();
    replaceWith(apiError(400, "VALIDATION_ERROR", { field: "managers[1].userId" }));

    await render();
    await addDiego();
    await press("Salvar alterações");

    expect(texts()).toContain(
      "Uma das pessoas escolhidas não é colaboradora deste setor nesta propriedade. Revise a lista.",
    );
    expect(texts()).toContain("Diego Alves");
  });

  it("com 412, avisa, troca \"Salvar\" por \"Recarregar\" e relê a lista (US2-6)", async () => {
    serve();
    replaceWith(apiError(412, "PRECONDITION_FAILED"));
    const reread = jest.spyOn(propertySectorsService, "getPropertySectorManagers").mockResolvedValue({
      propertyId: "property-1",
      sectorId: "sector-1",
      managers: [BRUNO, { ...ANA, primary: false }].map((manager, index) => ({
        ...manager,
        primary: index === 0,
      })),
      reference: { source: "sector", manager: { id: BRUNO.id, name: BRUNO.name } },
      etag: '"v5"',
    });

    await render();
    await addDiego();
    await press("Salvar alterações");

    expect(texts()).toContain("Esta lista foi alterada");
    expect(button("Salvar alterações")).toBeUndefined();

    await press("Recarregar");

    expect(reread).toHaveBeenCalledWith("property-1", "sector-1");
    expect(texts()).toContain("Lista recarregada com a versão atual.");
    expect(texts()).toContain("Bruno Lima");
    // A edição recomeça sobre a lista relida: Diego não está mais nela.
    expect(texts()).not.toContain("Diego Alves");
    expect(button("Salvar alterações")).toBeDefined();
  });

  it.each([
    ["sem permissão (403)", apiError(403, "FORBIDDEN"), "Sem permissão para esta ação"],
    [
      "propriedade inativa (US2-8)",
      apiError(409, "PROPERTY_ALREADY_INACTIVE"),
      "Propriedade já inativa",
    ],
    ["serviço indisponível (503)", apiError(503, "SERVICE_UNAVAILABLE"), "Serviço indisponível"],
  ])("informa a recusa por %s, sem gravar", async (_, failure, title) => {
    serve();
    const replace = replaceWith(failure);

    await render();
    await addDiego();
    await press("Salvar alterações");

    expect(modal().visible).toBe(true);
    expect(modal().title).toBe(title);
    expect(replace).toHaveBeenCalledTimes(1);
  });

  it("sem conexão, avisa e mantém a edição na tela", async () => {
    serve();
    replaceWith(apiError(0, "NETWORK_ERROR"));

    await render();
    await addDiego();
    await press("Salvar alterações");

    expect(texts()).toContain("Sem conexão. Verifique sua internet: nada foi salvo.");
    expect(texts()).toContain("Diego Alves");
  });

  it("com o setor retirado do tipo durante a edição (404), volta ao detalhe da propriedade com a mensagem", async () => {
    serve();
    replaceWith(apiError(404, "SECTOR_NOT_FOUND"));

    await render();
    await addDiego();
    await press("Salvar alterações");

    expect(router.replace).toHaveBeenCalledWith("/properties/property-1?notice=sectorRemoved");
    act(() => renderer.unmount());

    // O detalhe da propriedade mostra a mensagem.
    process.env.EXPO_PUBLIC_USE_MOCKS = "true";
    process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";
    const record = await propertiesService.getProperty("property-1");
    process.env.EXPO_PUBLIC_USE_MOCKS = "false";
    jest.spyOn(propertiesService, "getProperty").mockResolvedValue(record);

    await render(PropertyDetailsScreen, { id: "property-1", notice: "sectorRemoved" });

    expect(texts()).toContain("Este setor não faz mais parte desta propriedade. Nada foi salvo.");
  });

  it("na saída com alteração não salva, pede para descartar; sem alteração, volta direto", async () => {
    serve();

    await render();
    await press("Cancelar");
    expect(router.replace).toHaveBeenCalledWith(DETAIL_ROUTE);
    expect(modal().visible).toBe(false);

    router.replace.mockClear();
    await addDiego();
    await press("Cancelar");

    expect(modal().visible).toBe(true);
    expect(modal().title).toBe("Descartar alterações?");
    expect(router.replace).not.toHaveBeenCalled();
  });
});
