// Telas do catálogo de cargos sobre o mock de cliente (TASK-ORG-013): a busca
// por trecho do nome, o cargo cadastrado no catálogo, o nome repetido e a
// ausência do código interno em qualquer tela.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: { roles: ["admin"] }, params: {} };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: {
      push: jest.fn(),
      replace: jest.fn(),
      back: jest.fn(),
      dismissTo: jest.fn(),
      canGoBack: () => false,
    },
    useFocusEffect: (effect) => useEffect(effect, [effect]),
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
const { resetJobTitles } = require("@/services/mocks/job-titles-store");
const SearchFilterBar = require("@/components/ui/SearchFilterBar").default;
const JobTitleDataFields = require("@/features/job-titles/components/JobTitleDataFields").default;
const JobTitlesScreen = require("../../../app/job-titles/index").default;
const NewJobTitleScreen = require("../../../app/job-titles/new").default;
const JobTitleDetailsScreen = require("../../../app/job-titles/[id]/index").default;
const EditJobTitleScreen = require("../../../app/job-titles/[id]/edit").default;

let renderer;

async function render(Screen, { roles = ["admin"], params = {} } = {}) {
  mockSession.user = { roles };
  mockSession.params = params;
  await act(async () => {
    renderer = create(React.createElement(Screen));
  });
}

function texts() {
  return renderer.root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function showsInternalCode() {
  return texts().some((text) => /CAR-\d{4}/.test(text));
}

async function pressButton(label) {
  const button = renderer.root.find(
    (node) => node.props.label === label && typeof node.props.onPress === "function",
  );
  await act(async () => {
    await button.props.onPress();
  });
}

async function search(value) {
  await act(async () => {
    renderer.root.findByType(SearchFilterBar).props.onChangeText(value);
  });
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  resetJobTitles();
});

describe("catálogo de cargos", () => {
  it("busca por trecho do nome, sem mostrar o código interno", async () => {
    await render(JobTitlesScreen);
    expect(texts()).toContain("Analista Financeiro");
    expect(showsInternalCode()).toBe(false);

    await search("recep");

    expect(texts()).toEqual(expect.arrayContaining(["Gerente de Recepção", "Recepcionista"]));
    expect(texts()).not.toContain("Analista Financeiro");
  });

  it("mostra nenhum resultado com \"Limpar busca\"", async () => {
    await render(JobTitlesScreen);
    await search("zzz");

    expect(texts()).toContain("Nenhum cargo encontrado");
    expect(texts()).toContain("Limpar busca");
  });

  it("mostra \"Você não tem acesso a esta área\" sem `structures.jobTitles.read`", async () => {
    await render(JobTitlesScreen, { roles: ["manager"] });

    expect(texts()).toContain("Você não tem acesso a esta área");
    expect(texts()).toContain("Fale com um administrador para liberar a visualização de cargos.");
  });
});

describe("cadastro de cargo", () => {
  async function fillAndSubmit(name) {
    const fields = renderer.root.findByType(JobTitleDataFields);
    await act(async () => {
      fields.props.onChange("name", name);
    });
    await pressButton("Próximo");
    await pressButton("Cadastrar cargo");
  }

  it("cadastra, e o cargo aparece no catálogo", async () => {
    await render(NewJobTitleScreen);
    await fillAndSubmit("Sommelier");

    expect(texts()).toContain("Cargo cadastrado");
    act(() => renderer.unmount());

    await render(JobTitlesScreen);
    await search("somm");
    expect(texts()).toContain("Sommelier");
    expect(showsInternalCode()).toBe(false);
  });

  it("aponta o nome repetido no campo", async () => {
    await render(NewJobTitleScreen);
    await fillAndSubmit("recepcionista");

    expect(texts()).toContain("Já existe um cargo com este nome no SURA.");
  });
});

describe("detalhe e edição de cargo", () => {
  it("o detalhe mostra nome e descrição, sem o código interno", async () => {
    await render(JobTitleDetailsScreen, { params: { id: "job-title-receptionist" } });

    expect(texts()).toEqual(
      expect.arrayContaining(["Recepcionista", "Atende hóspedes na recepção."]),
    );
    expect(showsInternalCode()).toBe(false);
  });

  it("a edição mostra \"Sem permissão para esta ação\" ao perfil sem a permissão", async () => {
    await render(EditJobTitleScreen, {
      roles: ["manager"],
      params: { id: "job-title-receptionist" },
    });

    // O perfil não lê o catálogo: a leitura do cargo já é recusada.
    expect(texts()).toContain("Sem permissão para esta ação");
  });
});
