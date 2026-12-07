// SPEC-008, DEC-045: lista completa para acrescentar setores ou cargos às
// seleções de Vínculos (VINC 15, 16 e 16.1), pelos cenários 11 e 12 da
// história 1 e 8 da história 2 do spec.md e pela seção 5A de
// contracts/regras-do-aplicativo.md. No modo de mock (ADR-021).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(30000);

const mockSession = { user: { id: "user-admin", roles: ["admin"] }, params: {} };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: {
      push: jest.fn(),
      replace: jest.fn(),
      back: jest.fn(),
      canGoBack: () => false,
    },
    usePathname: () => "/links",
    useFocusEffect: (effect) => useEffect(effect, [effect]),
    useLocalSearchParams: () => mockSession.params,
  };
});
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useDebouncedValue", () => (value) => value);
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const Button = require("@/components/ui/Button").default;
const PageHeading = require("@/components/ui/PageHeading").default;
const SearchField = require("@/components/ui/SearchField").default;
const {
  HANDOFF_KINDS,
  resetItemHandoff,
  startItemHandoff,
  takeItemHandoff,
} = require("@/features/links/item-handoff");
const { ApiRequestError } = require("@/services/http/errors");
const jobTitlesService = require("@/services/job-titles/job-titles-service");
const permissionsService = require("@/services/permissions/permissions-service");
const sectorsService = require("@/services/sectors/sectors-service");
const AddSectorsScreen = require("../../../app/links/properties/add-sectors").default;
const AddJobTitlesScreen = require("../../../app/links/sectors/add-job-titles").default;

const hotel = { type: "hotel" };
const reception = { sectorId: "sector-recepcao" };

let renderer;

async function render(Screen, { roles = ["admin"], params = hotel } = {}) {
  mockSession.user = { id: "user-admin", roles };
  mockSession.params = params;
  await act(async () => {
    renderer = create(React.createElement(Screen));
  });
}

/** Abre a lista como a seleção a abre: com a passagem e os itens travados. */
async function openSectors(lockedIds = [], options = {}) {
  startItemHandoff(HANDOFF_KINDS.SECTORS_TO_ADD, { lockedIds });
  await render(AddSectorsScreen, options);
}

function texts() {
  return renderer.root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function button(label) {
  return renderer.root.findAllByType(Button).find((node) => node.props.label === label);
}

function hasButton(label) {
  return Boolean(button(label));
}

async function pressButton(label) {
  const [target] = renderer.root.findAll(
    (node) => node.props.label === label && typeof node.props.onPress === "function",
  );
  await act(async () => {
    await target.props.onPress();
  });
}

function rows() {
  return renderer.root.findAll(
    (node) => node.props.accessibilityRole === "checkbox" && typeof node.props.onPress === "function",
  );
}

function row(name) {
  return rows().find((node) => node.props.accessibilityLabel === name);
}

async function toggle(name) {
  await act(async () => {
    row(name).props.onPress();
  });
}

async function search(value) {
  await act(async () => {
    renderer.root.findByType(SearchField).props.onChangeText(value);
  });
}

/** Simula as permissões da sessão (os serviços do mock continuam pelos papéis). */
function grantOnly(codes) {
  jest
    .spyOn(permissionsService, "getUserGrants")
    .mockResolvedValue(codes.map((code) => ({ code })));
}

async function firstPage() {
  const { items } = await sectorsService.listSectors({ page: 1, pageSize: 8, sortOrder: "asc" });
  return items;
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
  router.push.mockClear();
  router.replace.mockClear();
  resetItemHandoff();
});

describe("textos e leitura (VINC 15 e 16)", () => {
  it("setores: título, subtítulo, bloco, busca e leitura sem `status`, 8 por página", async () => {
    const list = jest.spyOn(sectorsService, "listSectors");
    await openSectors();

    expect(renderer.root.findByType(PageHeading).props).toMatchObject({
      title: "Adicionar setor",
      subtitle: "Escolha setores já cadastrados para o tipo Hotéis.",
    });
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Todos os setores",
        "Os setores que já estão no tipo aparecem marcados.",
        "0 novos selecionados",
      ]),
    );
    expect(renderer.root.findByType(SearchField).props.placeholder).toBe("Buscar setor");
    expect(list).toHaveBeenCalledWith({ page: 1, pageSize: 8, search: "", sortOrder: "asc" });
    expect(rows()).toHaveLength(8);
  });

  it("cargos: subtítulo com o nome do setor e leitura do catálogo", async () => {
    const list = jest.spyOn(jobTitlesService, "listJobTitles");
    startItemHandoff(HANDOFF_KINDS.JOB_TITLES_TO_ADD, { lockedIds: [], name: "Recepção" });
    await render(AddJobTitlesScreen, { params: reception });

    expect(renderer.root.findByType(PageHeading).props).toMatchObject({
      title: "Adicionar cargo",
      subtitle: "Escolha cargos já cadastrados para vincular ao setor Recepção.",
    });
    expect(texts()).toEqual(
      expect.arrayContaining(["Todos os cargos", "Os cargos que já estão no setor aparecem marcados."]),
    );
    expect(list).toHaveBeenCalledWith(
      { page: 1, pageSize: 8, search: "", sortOrder: "asc" },
      expect.objectContaining({ roles: ["admin"] }),
    );
  });
});

describe("escolha", () => {
  it("itens da seleção aparecem marcados, desabilitados e \"· já vinculado\"", async () => {
    const [locked] = await firstPage();
    await openSectors([locked.id]);
    const lockedRow = row(`${locked.name} · já vinculado`);

    expect(lockedRow.props.accessibilityState).toEqual({ checked: true, disabled: true });
    await act(async () => lockedRow.props.onPress?.());
    expect(texts()).toContain("0 novos selecionados");
  });

  it("conta os novos, no singular e no plural, e desabilita \"Adicionar\" com 0", async () => {
    const [first, second] = await firstPage();
    await openSectors();

    expect(button("Adicionar").props.disabled).toBe(true);

    await toggle(first.name);
    expect(texts()).toContain("1 novo selecionado");
    expect(button("Adicionar 1 setor").props.disabled).toBe(false);

    await toggle(second.name);
    expect(texts()).toContain("2 novos selecionados");
    expect(hasButton("Adicionar 2 setores")).toBe(true);

    await toggle(first.name);
    await toggle(second.name);
    expect(button("Adicionar").props.disabled).toBe(true);
  });

  it("mantém a escolha depois de buscar e de \"Mostrar mais\"", async () => {
    const [first] = await firstPage();
    await openSectors();
    await toggle(first.name);

    await search("zzz");
    await search("");
    expect(row(first.name).props.accessibilityState.checked).toBe(true);

    await pressButton("Mostrar mais 8");
    expect(rows().length).toBeGreaterThan(8);
    expect(texts()).toContain("1 novo selecionado");
  });

  it("mostra \"Mostrando X de N setores\" e \"Mostrar mais N\" (DEC-046 q1)", async () => {
    const { pagination } = await sectorsService.listSectors({ page: 1, pageSize: 8 });
    await openSectors();

    expect(texts()).toContain(`Mostrando 8 de ${pagination.totalItems} setores`);
    expect(hasButton("Mostrar mais 8")).toBe(true);
  });
});

describe("sem resultados (VINC 16.1) e vazio", () => {
  it("setor: \"Nenhum resultado\" com a orientação e o \"+ Cadastrar novo setor\"", async () => {
    await openSectors();
    await search("zzz");

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Nenhum resultado",
        "Nenhum setor encontrado para \"zzz\". Confira a escrita ou cadastre um novo setor.",
      ]),
    );
    expect(hasButton("Cadastrar novo setor")).toBe(true);
    expect(button("Adicionar").props.disabled).toBe(true);
  });

  it("cargo: o mesmo texto para cargos", async () => {
    startItemHandoff(HANDOFF_KINDS.JOB_TITLES_TO_ADD, { lockedIds: [], name: "Recepção" });
    await render(AddJobTitlesScreen, { params: reception });
    await search("Camareiro");

    expect(texts()).toContain(
      "Nenhum cargo encontrado para \"Camareiro\". Confira a escrita ou cadastre um novo cargo.",
    );
  });

  it("sem nenhum item ativo e sem busca: \"Nenhum setor cadastrado.\" (DEC-046 q3)", async () => {
    jest.spyOn(sectorsService, "listSectors").mockResolvedValue({
      items: [],
      pagination: { page: 1, pageSize: 8, totalItems: 0, totalPages: 0 },
    });
    await openSectors();

    expect(texts()).toContain("Nenhum setor cadastrado.");
  });
});

describe("\"+ Cadastrar novo\" (D13)", () => {
  it("setor: só com `structures.sectors.create`", async () => {
    await openSectors();
    expect(hasButton("Cadastrar novo setor")).toBe(true);
    act(() => renderer.unmount());

    grantOnly(["structures.sectors.read", "structures.propertyTypeSectors.update"]);
    await openSectors([], { roles: ["hr"] });
    expect(rows().length).toBeGreaterThan(0);
    expect(hasButton("Cadastrar novo setor")).toBe(false);
  });

  it("cargo: só com todas as permissões do cadastro de cargo", async () => {
    grantOnly([
      "structures.jobTitles.read",
      "structures.sectorJobTitles.update",
      "structures.jobTitles.create",
    ]);
    startItemHandoff(HANDOFF_KINDS.JOB_TITLES_TO_ADD, { lockedIds: [], name: "Recepção" });
    await render(AddJobTitlesScreen, { params: reception, roles: ["hr"] });

    expect(rows().length).toBeGreaterThan(0);
    expect(hasButton("Cadastrar novo cargo")).toBe(false);
  });
});

describe("saída", () => {
  it("\"Adicionar N\" oferece os itens escolhidos e volta, sem gravar", async () => {
    const [first, second] = await firstPage();
    const replace = jest.spyOn(sectorsService, "replacePropertyTypeSectors");
    await openSectors();
    await toggle(first.name);
    await toggle(second.name);
    await pressButton("Adicionar 2 setores");

    expect(router.replace).toHaveBeenCalledWith("/links/properties/hotel");
    expect(takeItemHandoff(HANDOFF_KINDS.SECTORS_TO_ADD)).toEqual([
      { id: first.id, name: first.name },
      { id: second.id, name: second.name },
    ]);
    expect(replace).not.toHaveBeenCalled();
  });

  it("\"Cancelar\" com itens escolhidos pede o descarte; sem escolha, volta direto (DEC-046 q2)", async () => {
    const [first] = await firstPage();
    await openSectors();
    await toggle(first.name);
    await pressButton("Cancelar");

    expect(texts()).toContain("Descartar alterações?");
    expect(router.replace).not.toHaveBeenCalled();

    await pressButton("Sim, descartar");
    expect(router.replace).toHaveBeenCalledWith("/links/properties/hotel");
    expect(takeItemHandoff(HANDOFF_KINDS.SECTORS_TO_ADD)).toBeNull();

    router.replace.mockClear();
    act(() => renderer.unmount());
    await openSectors();
    await pressButton("Cancelar");

    expect(texts()).not.toContain("Descartar alterações?");
    expect(router.replace).toHaveBeenCalledWith("/links/properties/hotel");
  });

  it("sem a passagem aberta pela seleção, volta a ela sem ler nada", async () => {
    const list = jest.spyOn(sectorsService, "listSectors");
    await render(AddSectorsScreen);

    expect(router.replace).toHaveBeenCalledWith("/links/properties/hotel");
    expect(list).not.toHaveBeenCalled();
  });
});

describe("erro de carregamento", () => {
  it.each([
    ["503", new ApiRequestError("Indisponível.", { status: 503, code: "SERVICE_UNAVAILABLE" })],
    ["falha de rede", new ApiRequestError("Sem conexão.", { status: 0, code: "NETWORK_ERROR" })],
  ])("%s: \"Tentar novamente\" relê a lista", async (_label, error) => {
    jest.spyOn(sectorsService, "listSectors").mockRejectedValueOnce(error);
    await openSectors();

    expect(hasButton("Tentar novamente")).toBe(true);

    await pressButton("Tentar novamente");
    expect(rows()).toHaveLength(8);
  });
});
