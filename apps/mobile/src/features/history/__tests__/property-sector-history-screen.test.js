// Histórico do setor na propriedade (SPEC-012, T038; cenário 2.6 e FR-017; PROP
// 09.30 a 09.41 e HIST 12.26): filtros, exportação, sem conexão e o acesso no
// detalhe só com a permissão naquela propriedade.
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
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));
jest.mock("@/services/files/deliver-file", () => ({ deliverFile: jest.fn() }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { StyleSheet, Text } = require("react-native");
const { router } = require("expo-router");
const Button = require("@/components/ui/Button").default;
const HistoryEventIcon = require("@/features/history/components/HistoryEventIcon").default;
const HistoryLinkRow = require("@/features/history/components/HistoryLinkRow").default;
const { deliverFile } = require("@/services/files/deliver-file");
const { ApiRequestError } = require("@/services/http/errors");
const historyService = require("@/services/history/history-service");
const permissionsService = require("@/services/permissions/permissions-service");
const propertySectorsService = require("@/services/property-sectors/property-sectors-service");
const usersService = require("@/services/users/users-service");
const HistoryRoute = require("../../../app/properties/[id]/sectors/[sectorId]/history").default;
const SectorRoute = require("../../../app/properties/[id]/sectors/[sectorId]/index").default;

const { HISTORY_READ } = permissionsService.PERMISSIONS;
const PARAMS = {
  id: "property-1",
  sectorId: "sector-1",
  propertyName: "Hotel Batel",
  propertyCity: "Curitiba",
  sectorName: "Recepção",
};
const FILE = { bytes: new Uint8Array([1, 2]), contentType: "text/csv", fileName: "historico.csv" };
const ENTRY = {
  id: "item-1",
  occurredAt: "2026-12-10T13:42:00Z",
  action: "managersChanged",
  actor: { id: "user-1", name: "Fernanda Rocha" },
  changes: [
    {
      field: "managers",
      previousValue: ["u2"],
      newValue: ["u1", "u2"],
      previousReferences: [{ id: "u2", name: "Carla Souza" }],
      newReferences: [
        { id: "u1", name: "Ana Souza" },
        { id: "u2", name: "Carla Souza" },
      ],
    },
  ],
  reason: null,
};

let renderer;
let list;
let exportFile;

function page(items, totalItems = items.length) {
  return {
    items,
    pagination: {
      page: 1,
      pageSize: 10,
      totalItems,
      totalPages: Math.max(1, Math.ceil(totalItems / 10)),
    },
  };
}

function failure(status, code, details) {
  return new ApiRequestError("falha", { status, code, details });
}

function grant(...grants) {
  jest
    .spyOn(permissionsService, "getUserGrants")
    .mockResolvedValue(grants.map((item) => (typeof item === "string" ? { code: item } : item)));
}

function linkTo(propertyId) {
  jest.spyOn(usersService, "getMyProfile").mockResolvedValue({
    id: "user-1",
    officialLink: { property: { id: propertyId }, sector: { id: "sector-1" } },
  });
}

async function render(Screen = HistoryRoute, params = PARAMS) {
  mockSession.params = params;
  await act(async () => {
    renderer = create(React.createElement(Screen));
  });
  await act(async () => {});
}

function texts() {
  return renderer.root
    .findAll((node) => typeof node.type === "string" && typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function button(label) {
  return renderer.root.findAll((node) => node.type === Button && node.props.label === label)[0];
}

function pressable(label) {
  return renderer.root.findAll(
    (node) => node.props.accessibilityLabel === label && typeof node.props.onPress === "function",
  )[0];
}

async function press(node) {
  await act(async () => {
    node.props.onPress({});
  });
  await act(async () => {});
}

async function pressText(text) {
  let node = renderer.root.findAll((item) => item.props.children === text)[0];
  while (node && typeof node.props.onPress !== "function") node = node.parent;
  await press(node);
}

beforeEach(() => {
  globalThis.fetch = jest.fn(() => {
    throw new Error("O teste não deve chamar a rede.");
  });
  router.push.mockClear();
  router.replace.mockClear();
  deliverFile.mockReset();
  deliverFile.mockResolvedValue({ fileName: "historico.csv" });
  grant(HISTORY_READ);
  list = jest.spyOn(historyService, "listPropertySectorHistory").mockResolvedValue(page([ENTRY]));
  exportFile = jest.spyOn(historyService, "exportPropertySectorHistory").mockResolvedValue(FILE);
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
  delete globalThis.fetch;
});

describe("histórico do setor na propriedade", () => {
  it("abre nos últimos 30 dias, com os itens do mesmo formato (PROP 09.30)", async () => {
    await render();

    const [propertyId, sectorId, query] = list.mock.calls[0];
    expect([propertyId, sectorId]).toEqual(["property-1", "sector-1"]);
    expect(query).toMatchObject({ page: 1, pageSize: 10, actions: [] });
    expect(query.occurredFrom).toBeTruthy();

    const shown = texts();
    expect(shown).toContain(
      "Alterações do setor Recepção na propriedade Hotel Batel — Curitiba, da mais recente para a mais antiga.",
    );
    expect(shown).toContain("Últimos 30 dias");
    expect(shown).toContain("Todas as ações");
    expect(shown).toContain("Fernanda Rocha alterou os responsáveis");
    expect(shown).not.toContain("Limpar filtros");

    await press(pressable("Ver o que mudou (1): Fernanda Rocha alterou os responsáveis"));
    expect(texts()).toContain("Ana Souza (principal), Carla Souza");
  });

  it('o filtro não tem "Entradas e saídas" nem usuário, e cada escolha vira uma pílula', async () => {
    await render();
    await press(pressable("Todas as ações"));

    const options = renderer.root
      .findAll((node) => node.props.accessibilityRole === "checkbox")
      .map((node) => node.props.accessibilityLabel);
    expect([...new Set(options)]).toEqual(["Responsáveis", "Cargos do setor"]);
    expect(texts()).toEqual(expect.arrayContaining(["PERÍODO", "TIPO DE EVENTO"]));
    expect(texts().join("\n")).not.toMatch(/entradas e saídas|usuário/i);
    // Sem contagem no botão, nada é consultado antes de aplicar (PROP 09.31).
    expect(list).toHaveBeenCalledTimes(1);

    await press(pressable("Responsáveis"));
    await press(button("Ver eventos"));
    expect(list.mock.calls[1][2].actions).toEqual(["managersChanged"]);
    expect(texts()).toContain("Limpar filtros");

    await press(pressable("Retirar Responsáveis"));
    expect(list.mock.calls[2][2].actions).toEqual([]);
    expect(texts()).toContain("Todas as ações");
  });

  it('sem eventos nos 30 dias, "Limpar filtros" abre todo o período (cenário 2.2)', async () => {
    list.mockResolvedValue(page([]));
    await render();

    expect(texts()).toContain("Nenhum evento para estes filtros");
    // Sem resultados, a exportação segue disponível (PROP 09.38).
    expect(button("Exportar CSV").props.disabled).toBe(false);

    await press(button("Limpar filtros"));
    expect(list.mock.calls[1][2].occurredFrom).toBeUndefined();
    expect(texts()).toContain("Nenhum evento ainda");
    expect(texts()).toContain("Todo o período");
    expect(button("Exportar CSV").props.disabled).toBe(true);
  });
});

describe("exportação (PROP 09.33 a 09.35)", () => {
  it("envia os filtros aplicados, sem página, e avisa ao terminar", async () => {
    let finish;
    exportFile.mockReturnValue(
      new Promise((resolve) => {
        finish = () => resolve(FILE);
      }),
    );
    await render();

    const action = button("Exportar CSV");
    await act(async () => {
      action.props.onPress();
      // Toque duplo: só um envio.
      action.props.onPress();
    });
    expect(exportFile).toHaveBeenCalledTimes(1);
    const [propertyId, sectorId, filters] = exportFile.mock.calls[0];
    expect([propertyId, sectorId]).toEqual(["property-1", "sector-1"]);
    expect(filters).toEqual({
      occurredFrom: list.mock.calls[0][2].occurredFrom,
      occurredTo: undefined,
      actions: [],
    });
    expect(texts()).toContain("Exportando…");

    await act(async () => finish());
    expect(deliverFile).toHaveBeenCalledWith(
      expect.objectContaining({
        bytes: FILE.bytes,
        fileName: "historico.csv",
        mimeType: "text/csv",
      }),
    );
    expect(texts()).toContain("Histórico exportado. O arquivo CSV foi baixado.");
    expect(texts()).toContain("Exportar CSV");
  });

  it("quem sai da tela durante a espera não recebe o arquivo", async () => {
    let finish;
    exportFile.mockReturnValue(
      new Promise((resolve) => {
        finish = () => resolve(FILE);
      }),
    );
    await render();
    await act(async () => {
      button("Exportar CSV").props.onPress();
    });
    act(() => renderer.unmount());
    await act(async () => finish());

    expect(deliverFile).not.toHaveBeenCalled();
  });

  it("a falha avisa, mantém os itens e oferece nova tentativa", async () => {
    const message = "Não foi possível exportar o histórico. Nada foi baixado.";
    exportFile.mockRejectedValueOnce(failure(500, "INTERNAL_SERVER_ERROR"));
    await render();
    await press(button("Exportar CSV"));

    expect(texts()).toContain(message);
    expect(texts()).toContain("Fernanda Rocha alterou os responsáveis");
    expect(deliverFile).not.toHaveBeenCalled();

    await pressText("Tentar novamente");
    expect(exportFile).toHaveBeenCalledTimes(2);
    expect(texts()).not.toContain(message);
    expect(deliverFile).toHaveBeenCalledTimes(1);
  });

  it("acima do limite de itens, pede um período menor", async () => {
    exportFile.mockRejectedValue(
      failure(400, "VALIDATION_ERROR", { reason: "export_limit_exceeded" }),
    );
    await render();
    await press(button("Exportar CSV"));

    expect(texts()).toContain(
      "Há eventos demais para um arquivo só. Escolha um período menor e tente novamente.",
    );
  });

  it("sem conexão, mantém os eventos e bloqueia a exportação até voltar (PROP 09.41)", async () => {
    const banner =
      "Sem internet. Você está vendo os últimos eventos carregados. Exportar volta quando a internet voltar.";
    exportFile.mockRejectedValueOnce(failure(0, "NETWORK_ERROR"));
    await render();
    await press(button("Exportar CSV"));

    expect(texts()).toContain(banner);
    expect(texts()).toContain("Fernanda Rocha alterou os responsáveis");
    expect(button("Exportar CSV").props.disabled).toBe(true);

    list.mockRejectedValueOnce(failure(0, "NETWORK_ERROR"));
    await pressText("Tentar novamente");
    expect(texts()).toContain(banner);
    expect(texts()).toContain("Fernanda Rocha alterou os responsáveis");

    await pressText("Tentar novamente");
    expect(texts()).not.toContain(banner);
    expect(button("Exportar CSV").props.disabled).toBe(false);
  });

  it.each([
    [500, "INTERNAL_SERVER_ERROR", "Não foi possível carregar o histórico"],
    [503, "SERVICE_UNAVAILABLE", "Histórico indisponível agora"],
    [0, "NETWORK_ERROR", "Sem conexão"],
  ])("sem a lista (%s %s), a exportação fica desabilitada", async (status, code, title) => {
    list.mockRejectedValue(failure(status, code));
    await render();

    expect(texts()).toContain(title);
    expect(button("Exportar CSV").props.disabled).toBe(true);
  });

  it("sem a permissão naquela propriedade, não há lista nem exportação (PROP 09.40)", async () => {
    grant({ code: HISTORY_READ, scope: "property" });
    linkTo("property-2");
    await render();

    expect(texts()).toContain("Você não tem acesso a esta área");
    expect(button("Exportar CSV")).toBeUndefined();
    expect(list).not.toHaveBeenCalled();
  });

  it("setor fora da propriedade volta à propriedade", async () => {
    list.mockRejectedValue(failure(404, "SECTOR_NOT_FOUND"));
    await render();

    expect(texts()).toContain("Setor ou propriedade não encontrados");
    expect(button("Exportar CSV")).toBeUndefined();
    await press(button("Voltar à propriedade"));
    expect(router.replace).toHaveBeenCalledWith("/properties/property-1");
  });
});

describe("acesso no detalhe do setor (HIST 12.26)", () => {
  const TITLE = "Histórico do setor nesta propriedade";

  beforeEach(() => {
    jest.spyOn(propertySectorsService, "getPropertySector").mockResolvedValue({
      propertyId: "property-1",
      sector: { id: "sector-1", code: "REC", name: "Recepção", type: "operational" },
      link: { status: "withCollaborators", propertyType: "hotel" },
      managers: [{ id: "u1", name: "Ana Souza", primary: true }],
      reference: { source: "sector", manager: { id: "u1", name: "Ana Souza" } },
      collaboratorsCount: 0,
      jobTitles: [],
      etag: '"v1"',
    });
    jest
      .spyOn(propertySectorsService, "listPropertySectorCollaborators")
      .mockResolvedValue(page([]));
    linkTo("property-1");
  });

  it("aparece com a permissão na propriedade e leva os nomes na rota", async () => {
    grant({ code: HISTORY_READ, scope: "property" });
    await render(SectorRoute);

    const row = renderer.root.findAll(
      (node) => node.type === HistoryLinkRow && node.props.title === TITLE,
    )[0];
    expect(row).toBeTruthy();
    await press(row);
    const route = router.push.mock.calls[0][0];
    expect(route).toMatch(/^\/properties\/property-1\/sectors\/sector-1\/history\?/);
    expect(new URLSearchParams(route.split("?")[1]).get("sectorName")).toBe("Recepção");
  });

  it("tem o relógio no quadrado e o título forte do frame", async () => {
    grant({ code: HISTORY_READ, scope: "property" });
    await render(SectorRoute);

    const row = renderer.root.findByType(HistoryLinkRow);
    expect(row.findByType(HistoryEventIcon).props.name).toBe("clock");
    const title = row.findAllByType(Text).find((node) => node.props.children === TITLE);
    expect(StyleSheet.flatten(title.props.style)).toMatchObject({
      fontFamily: "Inter_600SemiBold",
      fontSize: 16,
      lineHeight: 23,
    });
  });

  it.each([
    ["sem a permissão", ["structures.properties.read"], "property-1"],
    ["só com o escopo de outra propriedade", [{ code: HISTORY_READ, scope: "property" }], "property-9"],
  ])("%s, não aparece", async (_case, grants, propertyId) => {
    grant(...grants);
    await render(SectorRoute, { ...PARAMS, id: propertyId });

    expect(texts()).toContain("Detalhes do setor");
    expect(texts()).not.toContain(TITLE);
  });
});
