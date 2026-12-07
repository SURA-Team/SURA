// SPEC-008, história de usuário 4, cenários 3 e 4, revistos pela DEC-045: o
// "Adicionar" das listas de Vínculos abre o cadastro como hoje; o "+ Cadastrar
// novo" da lista completa abre com `origin=links` e volta a ela com o item
// escolhido, e "Adicionar N" o leva marcado à seleção, sem gravar nada (FR-012,
// FR-018, D6 e D15; seção 5 de contracts/regras-do-aplicativo.md). No modo de
// mock (ADR-021).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(30000);

const mockSession = { user: { id: "user-admin", roles: ["admin"] }, params: {} };
// Efeitos de foco montados, por tela, para simular a volta à tela de cima da
// pilha: só ela ganha o foco.
const mockFocus = { runs: new Map(), currentOwner: null };

jest.mock("expo-router", () => {
  const { useEffect, useRef } = require("react");
  return {
    router: {
      push: jest.fn(),
      replace: jest.fn(),
      back: jest.fn(),
      canGoBack: () => false,
    },
    usePathname: () => "/links",
    useFocusEffect: (effect) => {
      const latest = useRef(effect);
      const owner = useRef(mockFocus.currentOwner);
      latest.current = effect;
      useEffect(() => {
        const run = () => latest.current();
        mockFocus.runs.set(run, owner.current);
        const cleanup = effect();
        return () => {
          mockFocus.runs.delete(run);
          if (typeof cleanup === "function") cleanup();
        };
      }, [effect]);
    },
    useLocalSearchParams: () => mockSession.params,
  };
});
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/components/layout/KeyboardAwareScrollView", () => {
  const { View } = require("react-native");
  return ({ children }) => require("react").createElement(View, null, children);
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useDebouncedValue", () => (value) => value);
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const Button = require("@/components/ui/Button").default;
const {
  HANDOFF_KINDS,
  handoffItem,
  offerItemHandoff,
  resetItemHandoff,
} = require("@/features/links/item-handoff");
const linkLoaders = require("@/features/links/link-loaders");
const jobTitlesService = require("@/services/job-titles/job-titles-service");
const { resetJobTitles, findJobTitleRecord } = require("@/services/mocks/job-titles-store");
const { resetPropertyTypeSectors } = require("@/services/mocks/property-type-sectors-store");
const { resetSectorJobTitles } = require("@/services/mocks/sector-job-titles-store");
const { resetSectors } = require("@/services/mocks/sectors-store");
const sectorsService = require("@/services/sectors/sectors-service");
const SectorsScreen = require("../../../app/links/sectors/index").default;
const JobTitlesScreen = require("../../../app/links/job-titles/index").default;
const TypeSectorsScreen = require("../../../app/links/properties/[type]").default;
const AddSectorsScreen = require("../../../app/links/properties/add-sectors").default;
const SectorJobTitlesScreen = require("../../../app/links/sectors/[id]").default;
const AddJobTitlesScreen = require("../../../app/links/sectors/add-job-titles").default;
const JobTitleScreen = require("../../../app/links/job-titles/[id]").default;

const ADMIN = { roles: ["admin"] };
const FROM_LINKS = { origin: "links" };

// A seleção e a lista completa ficam montadas juntas, como na pilha.
const mounted = [];

async function mount(Screen, { roles = ["admin"], params = {} } = {}) {
  mockSession.user = { id: "user-admin", roles };
  mockSession.params = params;
  mockFocus.currentOwner = Screen;
  let renderer;
  await act(async () => {
    renderer = create(React.createElement(Screen));
  });
  mounted.push(renderer);
  return renderer.root;
}

function unmount(root) {
  const renderer = mounted.find((candidate) => candidate.root === root);
  act(() => renderer.unmount());
  mounted.splice(mounted.indexOf(renderer), 1);
}

function texts(root) {
  return root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function hasButton(root, label) {
  return root.findAllByType(Button).some((node) => node.props.label === label);
}

async function pressButton(root, label) {
  const [target] = root.findAll(
    (node) => node.props.label === label && typeof node.props.onPress === "function",
  );
  await act(async () => {
    await target.props.onPress();
  });
}

function checkbox(root, name) {
  return root.find(
    (node) =>
      node.props.accessibilityRole === "checkbox" &&
      node.props.accessibilityLabel === name &&
      typeof node.props.onPress === "function",
  );
}

function isChecked(root, name) {
  return checkbox(root, name).props.accessibilityState.checked;
}

async function toggle(root, name) {
  await act(async () => {
    checkbox(root, name).props.onPress();
  });
}

/** O primeiro setor da primeira página da lista completa que não está no tipo. */
async function firstUnlinkedSector(type) {
  const { sectors } = await sectorsService.getPropertyTypeSectors(type);
  const { items } = await sectorsService.listSectors({ page: 1, pageSize: 8, sortOrder: "asc" });
  return items.find((item) => !sectors.some((sector) => sector.id === item.id));
}

/** A tela `Screen` volta a ter o foco, como ao voltar do cadastro ou da lista. */
async function refocus(Screen) {
  await act(async () => {
    mockFocus.runs.forEach((owner, run) => {
      if (owner === Screen) run();
    });
    await new Promise((resolve) => setTimeout(resolve, 20));
  });
}

afterEach(() => {
  mounted.splice(0).forEach((renderer) => act(() => renderer.unmount()));
  jest.restoreAllMocks();
  router.push.mockClear();
  router.replace.mockClear();
  resetItemHandoff();
  resetSectors();
  resetJobTitles();
  resetPropertyTypeSectors();
  resetSectorJobTitles();
});

describe("cenário 3: para onde o \"Adicionar\" leva", () => {
  it("as listas de Vínculos abrem o cadastro sem `origin`", async () => {
    let root = await mount(SectorsScreen);
    await pressButton(root, "Adicionar setor");
    expect(router.push).toHaveBeenLastCalledWith("/sectors/new");
    unmount(root);

    root = await mount(JobTitlesScreen);
    await pressButton(root, "Adicionar cargo");
    expect(router.push).toHaveBeenLastCalledWith("/job-titles/new");
  });

  it("o estado vazio do cargo superior abre o cadastro de cargo sem `origin`", async () => {
    jest
      .spyOn(linkLoaders, "listAllActiveJobTitles")
      .mockResolvedValue([findJobTitleRecord("job-title-hotel-manager")]);
    const root = await mount(JobTitleScreen, { params: { id: "job-title-hotel-manager" } });

    await pressButton(root, "Adicionar cargo");

    expect(router.push).toHaveBeenLastCalledWith("/job-titles/new");
  });

  it("o \"+ Cadastrar novo\" das listas completas abre o cadastro com `origin=links`", async () => {
    const params = { type: "hotel", id: "sector-recepcao", sectorId: "sector-recepcao" };
    let selection = await mount(TypeSectorsScreen, { params });
    await pressButton(selection, "Adicionar setor");
    let list = await mount(AddSectorsScreen, { params });
    await pressButton(list, "Cadastrar novo setor");
    expect(router.push).toHaveBeenLastCalledWith({ pathname: "/sectors/new", params: FROM_LINKS });
    unmount(list);
    unmount(selection);

    selection = await mount(SectorJobTitlesScreen, { params });
    await pressButton(selection, "Adicionar cargo");
    list = await mount(AddJobTitlesScreen, { params });
    await pressButton(list, "Cadastrar novo cargo");
    expect(router.push).toHaveBeenLastCalledWith({
      pathname: "/job-titles/new",
      params: FROM_LINKS,
    });
  });
});

describe("cenário 4: cadastro → lista completa → seleção", () => {
  it("o setor novo volta escolhido na lista e marcado na seleção, sem gravar", async () => {
    const other = await firstUnlinkedSector("hotel");
    const replace = jest.spyOn(sectorsService, "replacePropertyTypeSectors");
    const params = { type: "hotel" };
    const selection = await mount(TypeSectorsScreen, { params });
    await pressButton(selection, "Adicionar setor");
    const list = await mount(AddSectorsScreen, { params });
    await toggle(list, other.name);
    await pressButton(list, "Cadastrar novo setor");

    // O cadastro conclui e oferece o setor novo (app/sectors/new.jsx).
    const sector = await sectorsService.createSector({ name: "Aaa Spa", type: "support" }, ADMIN);
    expect(offerItemHandoff(HANDOFF_KINDS.CREATED_SECTOR, handoffItem(sector))).toBe(true);
    await refocus(AddSectorsScreen);

    expect(isChecked(list, "Aaa Spa")).toBe(true);
    expect(isChecked(list, other.name)).toBe(true);
    expect(texts(list)).toContain("2 novos selecionados");

    await pressButton(list, "Adicionar 2 setores");
    unmount(list);
    await refocus(TypeSectorsScreen);

    expect(isChecked(selection, "Aaa Spa")).toBe(true);
    expect(isChecked(selection, other.name)).toBe(true);
    expect(hasButton(selection, "Salvar alterações (2)")).toBe(true);
    expect(replace).not.toHaveBeenCalled();
  });

  it("o cargo novo volta escolhido na lista e marcado nos cargos do setor, sem gravar", async () => {
    const replace = jest.spyOn(sectorsService, "replaceSectorJobTitles");
    const params = { id: "sector-recepcao", sectorId: "sector-recepcao" };
    const selection = await mount(SectorJobTitlesScreen, { params });
    await pressButton(selection, "Adicionar cargo");
    const list = await mount(AddJobTitlesScreen, { params });
    await pressButton(list, "Cadastrar novo cargo");

    const jobTitle = await jobTitlesService.createJobTitle(
      { name: "Aaa Sommelier", description: "Cuida da carta de vinhos." },
      ADMIN,
    );
    expect(offerItemHandoff(HANDOFF_KINDS.CREATED_JOB_TITLE, handoffItem(jobTitle))).toBe(true);
    await refocus(AddJobTitlesScreen);

    expect(isChecked(list, "Aaa Sommelier")).toBe(true);

    await pressButton(list, "Adicionar 1 cargo");
    unmount(list);
    await refocus(SectorJobTitlesScreen);

    expect(isChecked(selection, "Aaa Sommelier")).toBe(true);
    expect(hasButton(selection, "Salvar alterações (1)")).toBe(true);
    expect(replace).not.toHaveBeenCalled();
  });

  it("cancelar o cadastro volta à lista sem escolher nada", async () => {
    const params = { type: "hotel" };
    const selection = await mount(TypeSectorsScreen, { params });
    await pressButton(selection, "Adicionar setor");
    const list = await mount(AddSectorsScreen, { params });
    await pressButton(list, "Cadastrar novo setor");

    // Cadastro cancelado: nada é oferecido.
    await refocus(AddSectorsScreen);
    expect(texts(list)).toContain("0 novos selecionados");

    // Um cadastro concluído depois, por outro caminho, não escolhe nada.
    const sector = await sectorsService.createSector({ name: "Aaa Spa", type: "support" }, ADMIN);
    expect(offerItemHandoff(HANDOFF_KINDS.CREATED_SECTOR, handoffItem(sector))).toBe(false);
  });
});
