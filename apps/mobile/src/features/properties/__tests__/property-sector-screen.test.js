// Detalhe do setor na propriedade no modo API (SPEC-009, T024; PROP 05,
// história 1): os cenários 1, 2, 4 e 5, o 503, o offline e a ausência de
// "Inativar" e "Exportar dados" (FR-006 e SC-005). O acesso ao histórico só
// aparece com a permissão (SPEC-012).
// O serviço é substituído na fachada: nenhuma chamada de rede acontece.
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
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));

const React = require("react");
const { StyleSheet } = require("react-native");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const Button = require("@/components/ui/Button").default;
const { ApiRequestError } = require("@/services/http/errors");
const permissionsService = require("@/services/permissions/permissions-service");
const propertySectorsService = require("@/services/property-sectors/property-sectors-service");
const StatusBadge = require("@/components/ui/StatusBadge").default;
const PropertySectorScreen = require("../../../app/properties/[id]/sectors/[sectorId]/index").default;

const { PERMISSIONS } = permissionsService;
const PARAMS = { id: "property-1", sectorId: "sector-1", propertyName: "Sede Curitiba" };

const DETAIL = Object.freeze({
  propertyId: "property-1",
  sector: { id: "sector-1", code: "FIN", name: "Financeiro", type: "administrative" },
  link: { status: "withCollaborators", propertyType: "hotel" },
  managers: [
    { id: "user-2", name: "Bruno Lima", primary: false },
    { id: "user-1", name: "Ana Souza", primary: true },
  ],
  reference: { source: "sector", manager: { id: "user-1", name: "Ana Souza" } },
  collaboratorsCount: 7,
  jobTitles: [
    { id: "jt-1", code: "ANALISTA", name: "Analista", status: "active" },
    { id: "jt-2", code: "COORDENADOR", name: "Coordenador", status: "active" },
  ],
  etag: '"v3"',
});

function person(index) {
  return {
    id: `user-${index}`,
    name: `Pessoa ${index}`,
    sector: { id: "sector-1", name: "Financeiro" },
    jobTitle: { id: "jt-1", name: "Analista" },
  };
}

function collaboratorsPage(count, totalItems) {
  return {
    items: Array.from({ length: count }, (_, index) => person(index + 1)),
    pagination: { page: 1, pageSize: 5, totalItems, totalPages: Math.ceil(totalItems / 5) || 1 },
  };
}

let renderer;

function grant(...codes) {
  jest
    .spyOn(permissionsService, "getUserGrants")
    .mockResolvedValue(codes.map((code) => ({ code })));
}

function serve({ detail = DETAIL, team = collaboratorsPage(5, 7) } = {}) {
  const getSector = jest.spyOn(propertySectorsService, "getPropertySector");
  if (detail instanceof Error) getSector.mockRejectedValue(detail);
  else getSector.mockResolvedValue(detail);

  return jest.spyOn(propertySectorsService, "listPropertySectorCollaborators").mockResolvedValue(team);
}

async function render(params = PARAMS) {
  mockSession.params = params;
  await act(async () => {
    renderer = create(React.createElement(PropertySectorScreen));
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

/** Medidas do selo da situação e do texto dele. */
function badgeStyles() {
  const { style, textStyle, ...props } = renderer.root.findByType(StatusBadge).props;
  return { ...props, style: StyleSheet.flatten(style), textStyle: StyleSheet.flatten(textStyle) };
}

const FRAME_BADGE = Object.freeze({
  style: { minHeight: 0, paddingHorizontal: 8, paddingVertical: 2, borderRadius: 999 },
  textStyle: { fontSize: 11, lineHeight: 16 },
});

beforeEach(() => {
  globalThis.fetch = jest.fn(() => {
    throw new Error("O teste não deve chamar a rede.");
  });
  router.push.mockClear();
  router.replace.mockClear();
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
  delete globalThis.fetch;
});

describe("detalhe do setor no modo API (PROP 09.03 a 09.13)", () => {
  it("mostra a situação, os responsáveis com o principal, 5 colaboradores e a contagem dos cargos (US1-1)", async () => {
    grant(PERMISSIONS.PROPERTIES_READ);
    const list = serve();

    await render();

    const shown = texts();
    expect(shown).toContain("Veja equipe, cargos e responsáveis do setor Financeiro na propriedade Sede Curitiba.");
    expect(shown).toContain("Com colaboradores");
    expect(shown).toContain("Sede Curitiba");
    expect(shown).toContain("Responsáveis");
    expect(shown).toContain("Principal");
    // O principal vem primeiro (RN-ORG-43).
    expect(shown.indexOf("Ana Souza")).toBeLessThan(shown.indexOf("Bruno Lima"));
    expect(shown).toContain("Pessoa 1");
    expect(shown).toContain("Pessoa 5");
    // "cargo · propriedade" de cada colaborador (PROP 09.03); os cargos só na
    // contagem, sem a lista (DEC-057, q6).
    expect(shown).toContain("Analista · Sede Curitiba");
    expect(shown).not.toContain("Cargos do setor");
    // Os quadros de colaboradores (7) e de cargos ativos (2).
    const numbers = renderer.root
      .findAll((node) => typeof node.props.children === "number")
      .map((node) => node.props.children);
    expect(numbers).toEqual(expect.arrayContaining([7, 2]));
    expect(list).toHaveBeenCalledWith("property-1", "sector-1", { page: 1, pageSize: 5 });
    expect(globalThis.fetch).not.toHaveBeenCalled();
  });

  it("com a cidade, a descrição e o cartão mostram \"Hotel Batel — Curitiba\" (PROP 09.03; AJUSTE-034)", async () => {
    grant(PERMISSIONS.PROPERTIES_READ);
    serve();

    await render({ ...PARAMS, propertyName: "Hotel Batel", propertyCity: "Curitiba" });

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Veja equipe, cargos e responsáveis do setor Financeiro na propriedade Hotel Batel — Curitiba.",
        "Hotel Batel — Curitiba",
      ]),
    );
  });

  it("o selo tem o tamanho e a cor do PROP 09.03 (AJUSTE-024)", async () => {
    grant(PERMISSIONS.PROPERTIES_READ);
    serve();

    await render();

    expect(badgeStyles()).toMatchObject({
      ...FRAME_BADGE,
      background: "#E7F5EC",
      color: "#1F6B3D",
      label: "Com colaboradores",
    });
  });

  it("\"Editar\" e \"Ver todos\" ficam encostados à direita, com 44 ou mais de toque (AJUSTE-024)", async () => {
    grant(PERMISSIONS.PROPERTIES_READ, PERMISSIONS.PROPERTY_SECTOR_MANAGERS_UPDATE);
    serve();

    await render();

    ["Editar", "Ver todos (7)"].forEach((label) => {
      const { minHeight, marginVertical, paddingHorizontal, marginHorizontal, borderWidth } =
        StyleSheet.flatten(button(label).props.style);
      expect(borderWidth).toBe(0);
      expect(paddingHorizontal + marginHorizontal).toBe(0);
      expect(minHeight).toBeGreaterThanOrEqual(44);
      // Na linha, ocupa só os 23 do título.
      expect(minHeight + 2 * marginVertical).toBe(23);
    });
  });

  it("\"Cargos ativos\" não conta o cargo inativado, que continua na lista do setor (RN-ORG-99)", async () => {
    grant(PERMISSIONS.PROPERTIES_READ);
    serve({
      detail: {
        ...DETAIL,
        jobTitles: [
          ...DETAIL.jobTitles,
          { id: "jt-3", code: "AUXILIAR", name: "Auxiliar", status: "inactive" },
        ],
      },
    });

    await render();

    const numbers = renderer.root
      .findAll((node) => typeof node.props.children === "number")
      .map((node) => node.props.children);
    expect(numbers).toEqual(expect.arrayContaining([7, 2]));
    expect(numbers).not.toContain(3);
  });

  it("o cartão do setor mostra a propriedade e a cidade, como no PROP 09.03", async () => {
    grant(PERMISSIONS.PROPERTIES_READ);
    serve();

    await render({ ...PARAMS, propertyCity: "Curitiba" });

    expect(texts()).toContain("Sede Curitiba — Curitiba");
  });

  it("não oferece \"Inativar\" nem \"Exportar dados\" e, sem a permissão, nem o histórico (FR-006 e SC-005)", async () => {
    grant(PERMISSIONS.PROPERTIES_READ, PERMISSIONS.SECTORS_UPDATE);
    serve();

    await render();

    const shown = texts();
    expect(shown).toContain("Detalhes do setor");
    expect(shown).not.toContain("Inativar");
    expect(shown.some((text) => String(text).startsWith("Exportar dados"))).toBe(false);
    expect(texts()).not.toContain("Histórico do setor nesta propriedade");
  });

  it("sem responsável específico, indica que vale o da propriedade (US1-2)", async () => {
    grant(PERMISSIONS.PROPERTIES_READ);
    serve({
      detail: {
        ...DETAIL,
        managers: [],
        reference: { source: "property", manager: { id: "user-9", name: "Carla Dias" } },
      },
    });

    await render();

    expect(texts()).toContain(
      "Este setor não tem responsável próprio. Quem responde é o responsável da propriedade.",
    );
    expect(texts()).toContain("Carla Dias");
    expect(texts()).toContain("Responsável pela propriedade Sede Curitiba");
    expect(texts()).not.toContain("Principal");
  });

  it("na propriedade inativa, mostra \"Sem responsável\" e esconde \"Editar\" (DEC-057, q8)", async () => {
    grant(PERMISSIONS.PROPERTIES_READ, PERMISSIONS.PROPERTY_SECTOR_MANAGERS_UPDATE);
    // A inativação encerra os responsáveis do setor, e a propriedade fica sem
    // principal (RN-ORG-21): a referência vem sem pessoa.
    serve({ detail: { ...DETAIL, managers: [], reference: { source: "property" } } });

    await render();

    expect(texts()).toContain("Sem responsável");
    // PROP 09.49: o selo é o da propriedade inativa, no lugar da situação.
    expect(texts()).toContain("Propriedade inativa");
    expect(badgeStyles()).toMatchObject(FRAME_BADGE);
    expect(texts()).not.toContain("Com colaboradores");
    expect(texts()).not.toContain(
      "Este setor não tem responsável próprio. Quem responde é o responsável da propriedade.",
    );
    expect(button("Editar")).toBeUndefined();
  });

  it("sem users.links.read, a lista de colaboradores mostra a mensagem de sem permissão, sem \"Tentar novamente\" (DEC-057, q9; DEC-059)", async () => {
    grant(PERMISSIONS.PROPERTIES_READ);
    serve({ detail: { ...DETAIL, link: { status: null, propertyType: "hotel" }, collaboratorsCount: null } });
    jest
      .spyOn(propertySectorsService, "listPropertySectorCollaborators")
      .mockRejectedValue(Object.assign(new Error("Sem permissão"), { status: 403, code: "FORBIDDEN" }));

    await render();

    expect(texts()).toContain("Seu perfil não permite ver os colaboradores deste setor.");
    expect(button("Tentar novamente")).toBeUndefined();
    expect(texts()).toContain("—");
  });

  it("sem colaboradores, o selo não aparece e a lista avisa; sem contagem, mostra \"—\"", async () => {
    grant(PERMISSIONS.PROPERTIES_READ);
    serve({
      detail: { ...DETAIL, link: { status: null, propertyType: "hotel" }, collaboratorsCount: null },
      team: collaboratorsPage(0, 0),
    });

    await render();

    expect(texts()).not.toContain("Com colaboradores");
    expect(texts()).toContain("Ninguém trabalha neste setor nesta propriedade ainda.");
    expect(texts()).toContain("—");
    expect(renderer.root.findAll((node) => node.type === Button && /^Ver todos/.test(node.props.label ?? ""))).toHaveLength(0);
  });

  it("setor sem colaboradores mostra o selo \"Sem colaboradores\" e o resumo, como no PROP 09.08 (T055)", async () => {
    grant(PERMISSIONS.PROPERTIES_READ);
    serve({
      detail: {
        ...DETAIL,
        link: { status: "withoutCollaborators", propertyType: "hotel" },
        collaboratorsCount: 0,
      },
      team: collaboratorsPage(0, 0),
    });

    await render();

    expect(texts()).toContain("Sem colaboradores");
    expect(badgeStyles()).toMatchObject(FRAME_BADGE);
    expect(texts()).not.toContain("Com colaboradores");
    expect(texts()).toContain("Colaboradores");
    expect(texts()).toContain("Cargos ativos");
  });

  it("\"Ver todos (N)\" só aparece com mais de 5 e abre a lista completa (US1-3)", async () => {
    grant(PERMISSIONS.PROPERTIES_READ);
    serve();

    await render();
    await act(async () => {
      button("Ver todos (7)").props.onPress();
    });

    expect(router.push).toHaveBeenCalledWith(
      "/properties/property-1/sectors/sector-1/collaborators?propertyName=Sede%20Curitiba&sectorName=Financeiro",
    );
  });

  it("\"Editar\" dos responsáveis só aparece com a permissão dos responsáveis do setor (US2-7; PROP 09.06)", async () => {
    grant(PERMISSIONS.PROPERTIES_READ, PERMISSIONS.PROPERTY_SECTOR_MANAGERS_UPDATE);
    serve();

    await render();
    await act(async () => {
      button("Editar").props.onPress();
    });

    expect(router.push).toHaveBeenCalledWith(
      "/properties/property-1/sectors/sector-1/edit?propertyName=Sede%20Curitiba",
    );
    act(() => renderer.unmount());

    jest.restoreAllMocks();
    grant(PERMISSIONS.PROPERTIES_READ);
    serve();
    await render();

    expect(button("Editar")).toBeUndefined();
  });

  it.each([
    ["setor ou propriedade não encontrados (US1-4; PROP 09.10)", { status: 404, code: "SECTOR_NOT_FOUND" }, "Setor ou propriedade não encontrados"],
    ["erro ao carregar (PROP 09.09)", { status: 500, code: "INTERNAL_ERROR" }, "Não foi possível carregar o setor"],
    ["sem permissão (US1-5)", { status: 403, code: "FORBIDDEN" }, "Você não tem acesso a esta área"],
    ["serviço indisponível", { status: 503, code: "SERVICE_UNAVAILABLE" }, "Serviço indisponível"],
    ["sem conexão", { status: 0, code: "NETWORK_ERROR" }, "Sem conexão"],
  ])("mostra o estado de %s, sem os dados", async (_, failure, title) => {
    grant(PERMISSIONS.PROPERTIES_READ);
    serve({ detail: new ApiRequestError("Falha.", failure) });

    await render();

    expect(texts()).toContain(title);
    expect(texts()).not.toContain("Financeiro");
  });
});
