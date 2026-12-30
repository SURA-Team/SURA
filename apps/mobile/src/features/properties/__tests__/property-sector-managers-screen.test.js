// Edição dos responsáveis do setor na propriedade no modo API (SPEC-009, T037 e
// T056; PROP 09.14 a 09.29 e 09.48, história 2): cenários 1, 3, 5, 6 e 8, o 403, o 503 sem gravar, o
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
const { StyleSheet } = require("react-native");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const AppModal = require("@/components/ui/AppModal").default;
const PropertyManagersSheet = require("../components/PropertyManagersSheet").default;
const { takePropertySectorNotice } = require("../use-property-sector");
const Button = require("@/components/ui/Button").default;
const { ApiRequestError } = require("@/services/http/errors");
const permissionsService = require("@/services/permissions/permissions-service");
const propertySectorsService = require("@/services/property-sectors/property-sectors-service");
const EditScreen = require("../../../app/properties/[id]/sectors/[sectorId]/edit").default;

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

function sheet() {
  return renderer.root.findByType(PropertyManagersSheet);
}

/** "Adicionar responsável" abre a folha (PROP 09.15), que confirma a pessoa. */
async function addDiego() {
  await press("Adicionar responsável");
  await act(async () => {
    sheet().props.onConfirm([DIEGO]);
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

describe("edição dos responsáveis do setor no modo API (PROP 09.14 a 09.29)", () => {
  it("mostra o título, o resumo, o contador e a orientação do PROP 09.14", async () => {
    const collaborators = serve();
    await render();

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Editar responsáveis",
        "Defina quem responde pelo setor Financeiro na propriedade Sede Curitiba.",
        "Sede Curitiba • 8 colaboradores",
        "Responsáveis do setor",
        "Até 5 pessoas do setor Financeiro nesta propriedade. Uma delas é a principal.",
        "1 de 5 responsáveis",
        "Ana Souza",
      ]),
    );
    // PROP 09.14: quem já é responsável também mostra "cargo · propriedade",
    // que sai da lista de colaboradores do setor (o contrato não traz o cargo).
    expect(collaborators).toHaveBeenCalledWith("property-1", "sector-1", { page: 1, pageSize: 100 });
    expect(texts()).toContain("Analista · Sede Curitiba");
    // A edição não fala em histórico (PROP 09.14 a 09.23).
    expect(texts().some((text) => text.includes("histórico"))).toBe(false);

    act(() => renderer.unmount());
    jest.spyOn(propertySectorsService, "getPropertySector").mockResolvedValue({
      ...detail(),
      collaboratorsCount: 1,
    });
    await render();
    expect(texts()).toContain("Sede Curitiba • 1 colaborador");
  });

  it("na barra, \"Cancelar\" tem 12 de cada lado do texto, e há uma sombra leve em cima (PROP 09.14; AJUSTE-034)", async () => {
    serve();
    await render();

    const styleOf = (node) => StyleSheet.flatten(node.props.style);
    const cancel = styleOf(button("Cancelar"));
    let actions = button("Cancelar").parent;
    while (actions.type !== "View") actions = actions.parent;
    let bar = actions.parent;
    while (bar.type !== "View") bar = bar.parent;

    // 11 mais a borda de 1 do botão: 94 de largura no frame, com o texto de 70.
    expect(cancel.paddingHorizontal).toBe(11);
    expect(styleOf(button("Salvar alterações")).flex).toBe(1);
    expect(styleOf(actions).gap).toBe(12);
    expect(styleOf(bar)).toMatchObject({
      paddingHorizontal: 16,
      shadowColor: "#121A26",
      shadowOffset: { width: 0, height: -2 },
      shadowOpacity: 0.06,
      shadowRadius: 8,
    });
  });

  it("acrescenta pela folha de busca, troca o principal e salva com If-Match, voltando ao detalhe com o aviso (US2-1; PROP 09.15 e 09.23)", async () => {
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
    await press("Adicionar responsável");
    expect(sheet().props.title).toBe("Adicionar responsável");
    expect(sheet().props.searchPlaceholder).toBe("Buscar colaborador");
    expect(sheet().props.hint).toBe(
      "Só aparecem colaboradores do setor Financeiro na propriedade Sede Curitiba.",
    );
    // Quem já é responsável aparece como "Já é responsável".
    expect(sheet().props.currentIds).toEqual(["user-1"]);
    let options;
    await act(async () => {
      options = await sheet().props.onSearch("di");
    });
    // Busca de 10 em 10 entre os colaboradores do setor, com "cargo · propriedade".
    expect(search).toHaveBeenCalledWith("property-1", "sector-1", {
      page: 1,
      pageSize: 10,
      search: "di",
    });
    expect(options[1]).toEqual(
      expect.objectContaining({ id: "user-4", jobTitleName: "Analista", linkPropertyName: "Sede Curitiba" }),
    );
    expect(sheet().props.emptyState("Rafael")).toEqual({
      title: "Nenhum colaborador encontrado",
      description: "Não encontramos colaboradores do setor Financeiro para “Rafael”. Revise a busca.",
    });

    await act(async () => {
      sheet().props.onConfirm([DIEGO]);
    });
    expect(texts()).toContain("2 de 5 responsáveis");
    expect(texts()).toContain("Analista · Sede Curitiba");
    await pressRowAction("Tornar Diego Alves principal");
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
    expect(router.replace).toHaveBeenCalledWith(DETAIL_ROUTE);
    // No modo API, o histórico é da SPEC-012: o aviso não fala dele.
    expect(takePropertySectorNotice("property-1", "sector-1")).toBe("Responsáveis atualizados.");
    expect(globalThis.fetch).not.toHaveBeenCalled();
  });

  it("sem o principal e com outros restantes, exige escolher o novo antes de salvar (US2-3; PROP 09.18)", async () => {
    serve([ANA, BRUNO, CARLA]);
    const replace = replaceWith(new Error("não deve salvar"));

    await render();
    await pressRowAction("Retirar Ana Souza");

    expect(texts()).toContain("Escolha quem será o principal antes de salvar.");
    // PROP 09.18: "Salvar alterações" continua habilitado, mas não envia nada.
    expect(button("Salvar alterações").props.disabled).toBe(false);
    await press("Salvar alterações");
    expect(replace).not.toHaveBeenCalled();

    await pressRowAction("Tornar Carla Dias principal");
    expect(texts()).not.toContain("Escolha quem será o principal antes de salvar.");
    expect(button("Salvar alterações").props.disabled).toBe(false);
    expect(replace).not.toHaveBeenCalled();
  });

  it("sem ninguém, vale o responsável da propriedade (US2-4; PROP 09.19)", async () => {
    serve();
    jest.spyOn(propertySectorsService, "getPropertySector").mockResolvedValue({
      ...detail([]),
      reference: { source: "property", manager: { id: "user-9", name: "Marina Souza" } },
    });

    await render();

    expect(texts()).toContain("0 de 5 responsáveis");
    expect(texts()).toContain(
      "Sem responsável próprio, quem responde é o responsável da propriedade (Marina Souza).",
    );
  });

  it("com 5 responsáveis, não oferece outro (PROP 09.17)", async () => {
    serve(
      Array.from({ length: 5 }, (_, index) => ({
        id: `user-${index + 1}`,
        name: `Pessoa ${index + 1}`,
        primary: index === 0,
      })),
    );

    await render();

    expect(texts()).toContain("5 de 5 responsáveis");
    expect(button("Adicionar responsável").props.disabled).toBe(true);
    expect(texts()).toContain(
      "Já são 5 responsáveis, o máximo. Retire alguém para adicionar outra pessoa.",
    );
  });

  it("mostra a pessoa recusada pelo details.field, sem alterar a lista (US2-5; PROP 09.20)", async () => {
    serve();
    replaceWith(apiError(400, "VALIDATION_ERROR", { field: "managers[1].userId" }));

    await render();
    await addDiego();
    await press("Salvar alterações");

    expect(texts()).toContain("Revise os responsáveis");
    expect(texts()).toContain(
      "Diego Alves não é colaborador do setor Financeiro nesta propriedade. Nada foi alterado.",
    );
    expect(texts()).toContain("Diego Alves");
  });

  it("com 412, mostra o pop-up do PROP 09.24 e atualiza a lista (US2-6)", async () => {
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

    expect(modal().visible).toBe(true);
    expect(modal().title).toBe("Esta lista foi alterada");
    expect(modal().primaryAction.label).toBe("Atualizar a tela");

    await act(async () => {
      await modal().primaryAction.onPress();
    });

    expect(reread).toHaveBeenCalledWith("property-1", "sector-1");
    expect(texts()).toContain("Bruno Lima");
    // A edição recomeça sobre a lista relida: Diego não está mais nela.
    expect(texts()).not.toContain("Diego Alves");
  });

  it.each([
    ["sem permissão (403; PROP 09.26)", apiError(403, "FORBIDDEN"), "Sem permissão para esta ação"],
    [
      "propriedade inativa (US2-8; PROP 09.25)",
      apiError(409, "PROPERTY_ALREADY_INACTIVE"),
      "Propriedade inativa",
    ],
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

  it("com serviço indisponível (503), avisa na tela e oferece tentar de novo (PROP 09.27)", async () => {
    serve();
    const replace = replaceWith(apiError(503, "SERVICE_UNAVAILABLE"));

    await render();
    await addDiego();
    await press("Salvar alterações");

    expect(texts()).toContain("Serviço indisponível");
    expect(texts()).toContain(
      "O sistema não respondeu. Nada foi salvo. Tente novamente em alguns instantes.",
    );
    // PROP 09.27: "Tentar novamente" fica dentro do aviso.
    const retry = renderer.root.find(
      (node) =>
        node.props.accessibilityRole === "button" &&
        typeof node.props.onPress === "function" &&
        node.findAll((child) => child.props.children === "Tentar novamente").length > 0,
    );
    await act(async () => {
      await retry.props.onPress();
    });
    expect(replace).toHaveBeenCalledTimes(2);
  });

  it("sem conexão, avisa e mantém a edição na tela (PROP 09.29)", async () => {
    serve();
    replaceWith(apiError(0, "NETWORK_ERROR"));

    await render();
    await addDiego();
    await press("Salvar alterações");

    expect(texts()).toContain(
      "Sem internet. Suas mudanças continuam aqui e podem ser salvas quando a internet voltar.",
    );
    expect(texts()).toContain("Diego Alves");
  });

  it("com o setor retirado do tipo durante a edição (404), mostra o não encontrado e volta à propriedade (PROP 09.10)", async () => {
    serve();
    replaceWith(apiError(404, "SECTOR_NOT_FOUND"));

    await render();
    await addDiego();
    await press("Salvar alterações");

    expect(texts()).toContain("Setor ou propriedade não encontrados");
    expect(texts()).not.toContain("Diego Alves");
    expect(router.replace).not.toHaveBeenCalled();

    await press("Voltar à propriedade");

    expect(router.replace).toHaveBeenCalledWith("/properties/property-1");
    expect(modal().visible).toBe(false);
  });

  it("na saída com alteração não salva, pede para descartar (PROP 09.21); sem alteração, volta direto", async () => {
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
    expect(modal().primaryAction.label).toBe("Sim, descartar");
    expect(modal().secondaryAction.label).toBe("Continuar editando");
    expect(router.replace).not.toHaveBeenCalled();
  });
});
