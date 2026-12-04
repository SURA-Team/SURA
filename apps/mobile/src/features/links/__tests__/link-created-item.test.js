// SPEC-008, história de usuário 4, cenários 3 e 4: o "Adicionar" das listas de
// Vínculos abre o cadastro como hoje, e o "+ Adicionar" das seleções abre com
// `origin=links` e volta com o item marcado, sem gravar nada (FR-012, FR-018,
// D6; seção 5 de contracts/regras-do-aplicativo.md). No modo de mock (ADR-021).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(30000);

const mockSession = { user: { id: "user-admin", roles: ["admin"] }, params: {} };
// Efeitos de foco montados, para simular a volta do cadastro à tela.
const mockFocus = { runs: new Set() };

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
      latest.current = effect;
      useEffect(() => {
        const run = () => latest.current();
        mockFocus.runs.add(run);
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
  CREATED_ITEM_KINDS,
  offerCreatedItem,
  resetCreatedItemHandoff,
} = require("@/features/links/created-item-handoff");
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
const SectorJobTitlesScreen = require("../../../app/links/sectors/[id]").default;
const JobTitleScreen = require("../../../app/links/job-titles/[id]").default;

const ADMIN = { roles: ["admin"] };
const hotel = { params: { type: "hotel" } };
const reception = { params: { id: "sector-recepcao" } };
const FROM_LINKS = { origin: "links" };

let renderer;

async function render(Screen, { roles = ["admin"], params = {} } = {}) {
  mockSession.user = { id: "user-admin", roles };
  mockSession.params = params;
  await act(async () => {
    renderer = create(React.createElement(Screen));
  });
}

function hasButton(label) {
  return renderer.root.findAllByType(Button).some((node) => node.props.label === label);
}

async function pressButton(label) {
  const [target] = renderer.root.findAll(
    (node) => node.props.label === label && typeof node.props.onPress === "function",
  );
  await act(async () => {
    await target.props.onPress();
  });
}

function checkbox(name) {
  return renderer.root.find(
    (node) =>
      node.props.accessibilityRole === "checkbox" &&
      node.props.accessibilityLabel === name &&
      typeof node.props.onPress === "function",
  );
}

function isChecked(name) {
  return checkbox(name).props.accessibilityState.checked;
}

async function toggle(name) {
  await act(async () => {
    checkbox(name).props.onPress();
  });
}

/** A tela volta a ter o foco, como ao voltar do cadastro. */
async function refocus() {
  await act(async () => {
    mockFocus.runs.forEach((run) => run());
    await new Promise((resolve) => setTimeout(resolve, 20));
  });
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
  router.push.mockClear();
  resetCreatedItemHandoff();
  resetSectors();
  resetJobTitles();
  resetPropertyTypeSectors();
  resetSectorJobTitles();
});

describe("cenário 3: para onde o \"Adicionar\" leva", () => {
  it("as listas de Vínculos abrem o cadastro sem `origin`", async () => {
    await render(SectorsScreen);
    await pressButton("Adicionar setor");
    expect(router.push).toHaveBeenLastCalledWith("/sectors/new");
    act(() => renderer.unmount());

    await render(JobTitlesScreen);
    await pressButton("Adicionar cargo");
    expect(router.push).toHaveBeenLastCalledWith("/job-titles/new");
  });

  it("o estado vazio do cargo superior abre o cadastro de cargo sem `origin`", async () => {
    jest
      .spyOn(linkLoaders, "listAllActiveJobTitles")
      .mockResolvedValue([findJobTitleRecord("job-title-hotel-manager")]);
    await render(JobTitleScreen, { params: { id: "job-title-hotel-manager" } });

    await pressButton("Adicionar cargo");

    expect(router.push).toHaveBeenLastCalledWith("/job-titles/new");
  });

  it("as seleções abrem o cadastro com `origin=links`", async () => {
    await render(TypeSectorsScreen, hotel);
    await pressButton("Adicionar setor");
    expect(router.push).toHaveBeenLastCalledWith({ pathname: "/sectors/new", params: FROM_LINKS });
    act(() => renderer.unmount());

    await render(SectorJobTitlesScreen, reception);
    await pressButton("Adicionar cargo");
    expect(router.push).toHaveBeenLastCalledWith({
      pathname: "/job-titles/new",
      params: FROM_LINKS,
    });
  });
});

describe("cenário 4: volta com o item marcado", () => {
  it("o setor novo volta marcado nos setores do tipo, sem desfazer a seleção nem gravar", async () => {
    const replace = jest.spyOn(sectorsService, "replacePropertyTypeSectors");
    await render(TypeSectorsScreen, hotel);
    await toggle("Qualidade");
    await pressButton("Adicionar setor");

    // O cadastro conclui e oferece o setor novo (app/sectors/new.jsx).
    const sector = await sectorsService.createSector({ name: "Spa", type: "support" }, ADMIN);
    expect(offerCreatedItem(CREATED_ITEM_KINDS.SECTOR, sector)).toBe(true);

    await refocus();

    expect(isChecked("Spa")).toBe(true);
    expect(isChecked("Qualidade")).toBe(true);
    expect(hasButton("Salvar alterações (2)")).toBe(true);
    expect(replace).not.toHaveBeenCalled();
  });

  it("o cargo novo volta marcado nos cargos do setor, sem desfazer a seleção nem gravar", async () => {
    const replace = jest.spyOn(sectorsService, "replaceSectorJobTitles");
    await render(SectorJobTitlesScreen, reception);
    await toggle("Analista Financeiro");
    await pressButton("Adicionar cargo");

    const jobTitle = await jobTitlesService.createJobTitle(
      { name: "Sommelier", description: "Cuida da carta de vinhos." },
      ADMIN,
    );
    expect(offerCreatedItem(CREATED_ITEM_KINDS.JOB_TITLE, jobTitle)).toBe(true);

    await refocus();

    expect(isChecked("Sommelier")).toBe(true);
    expect(isChecked("Analista Financeiro")).toBe(true);
    expect(hasButton("Salvar alterações (2)")).toBe(true);
    expect(replace).not.toHaveBeenCalled();
  });

  it("cancelar o cadastro volta sem marcar nada", async () => {
    await render(TypeSectorsScreen, hotel);
    await toggle("Qualidade");
    await pressButton("Adicionar setor");

    // Cadastro cancelado: nada é oferecido.
    await refocus();

    expect(isChecked("Qualidade")).toBe(true);
    expect(hasButton("Salvar alterações (1)")).toBe(true);

    // Um cadastro concluído depois, por outro caminho, não marca nada.
    const sector = await sectorsService.createSector({ name: "Spa", type: "support" }, ADMIN);
    expect(offerCreatedItem(CREATED_ITEM_KINDS.SECTOR, sector)).toBe(false);
    await refocus();

    expect(isChecked("Spa")).toBe(false);
    expect(hasButton("Salvar alterações (1)")).toBe(true);
  });
});
