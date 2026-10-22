// Telas de setor sobre o mock de cliente (TASK-ORG-013): o detalhe mostra as
// propriedades em que o setor está ativo e nunca o código interno; o cadastro
// não é enviado sem nome ou tipo e aponta o nome repetido; as rotas de cadastro
// e edição mostram "Sem permissão para esta ação" ao perfil sem a permissão.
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
const { MOCK_PROPERTIES } = require("@/services/mocks/fixtures/properties-fixtures");
const { resetSectors } = require("@/services/mocks/sectors-store");
const { resetSectorJobTitles } = require("@/services/mocks/sector-job-titles-store");
const {
  getSectorJobTitles,
  replaceSectorJobTitles,
} = require("@/services/sectors/sectors-service");
const SectorDataFields = require("@/features/sectors/components/SectorDataFields").default;
const SectorDetailsScreen = require("../../../app/sectors/[id]/index").default;
const NewSectorScreen = require("../../../app/sectors/new").default;
const EditSectorScreen = require("../../../app/sectors/[id]/edit").default;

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

async function pressButton(label) {
  const button = renderer.root.find(
    (node) => node.props.label === label && typeof node.props.onPress === "function",
  );
  await act(async () => {
    await button.props.onPress();
  });
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  resetSectors();
  resetSectorJobTitles();
});

describe("detalhe do setor", () => {
  it("mostra as propriedades em que o setor está ativo, sem o código interno", async () => {
    await render(SectorDetailsScreen, { params: { id: "sector-recepcao" } });
    const shown = texts();
    const hotels = MOCK_PROPERTIES.filter(
      (property) => property.type === "hotel" && property.status !== "inactive",
    );

    expect(shown).toContain("Recepção");
    expect(hotels.length).toBeGreaterThan(0);
    hotels.forEach((hotel) => expect(shown).toContain(hotel.name));
    expect(shown.some((text) => /SET-\d{4}/.test(text))).toBe(false);
    expect(shown).toContain("Editar");
    expect(shown).toContain("Inativar");
  });

  it("mostra os cargos vinculados ao setor, só para leitura e sem o código do cargo", async () => {
    await render(SectorDetailsScreen, { params: { id: "sector-recepcao" } });
    const shown = texts();

    expect(shown).toContain("Cargos do setor");
    expect(shown).toEqual(
      expect.arrayContaining(["Gerente de Recepção", "Recepcionista", "Concierge"]),
    );
    expect(shown.some((text) => /CAR-\d{4}/.test(text))).toBe(false);
    expect(shown).not.toContain("Remover");
  });

  it("mostra o cargo vinculado depois de `replaceSectorJobTitles` (RN-ORG-201)", async () => {
    const { etag } = await getSectorJobTitles("sector-qualidade");
    await replaceSectorJobTitles(
      "sector-qualidade",
      { jobTitleIds: ["job-title-receptionist"] },
      { etag, roles: ["admin"] },
    );

    await render(SectorDetailsScreen, { params: { id: "sector-qualidade" } });

    expect(texts()).toContain("Recepcionista");
  });

  it("informa o setor sem cargos", async () => {
    await render(SectorDetailsScreen, { params: { id: "sector-qualidade" } });

    expect(texts()).toContain("Nenhum cargo vinculado a este setor.");
  });

  it("não oferece editar nem inativar ao perfil sem `structures.sectors.update`", async () => {
    await render(SectorDetailsScreen, { roles: ["manager"], params: { id: "sector-recepcao" } });

    expect(texts()).not.toContain("Editar");
    expect(texts()).not.toContain("Inativar");
  });

  it("informa o setor inexistente", async () => {
    await render(SectorDetailsScreen, { params: { id: "sector-x" } });

    expect(texts()).toContain("Setor não encontrado");
  });
});

describe("cadastro de setor", () => {
  it("não avança sem nome nem tipo", async () => {
    await render(NewSectorScreen);
    await pressButton("Próximo");

    expect(texts()).toEqual(
      expect.arrayContaining(["Campo obrigatório.", "Selecione uma opção válida."]),
    );
    expect(texts()).not.toContain("Cadastrar setor");
  });

  it("volta à etapa Dados com a mensagem de nome repetido", async () => {
    await render(NewSectorScreen);
    const fields = renderer.root.findByType(SectorDataFields);
    await act(async () => {
      fields.props.onChange("name", "recepcao");
      fields.props.onChange("type", "operational");
    });
    await pressButton("Próximo");
    await pressButton("Cadastrar setor");

    expect(texts()).toContain("Já existe um setor com este nome.");
  });

  it("cadastra e oferece ver o setor", async () => {
    await render(NewSectorScreen);
    const fields = renderer.root.findByType(SectorDataFields);
    await act(async () => {
      fields.props.onChange("name", "Spa");
      fields.props.onChange("type", "operational");
    });
    await pressButton("Próximo");
    await pressButton("Cadastrar setor");

    expect(texts()).toContain("Setor cadastrado");
    expect(texts()).toContain("Spa foi criado e já aparece na lista de setores.");
  });
});

describe("rotas de setor para o perfil manager", () => {
  it.each([
    ["o cadastro", NewSectorScreen, "cadastrar"],
    ["a edição", EditSectorScreen, "editar"],
  ])("%s mostra \"Sem permissão para esta ação\"", async (_, Screen, action) => {
    await render(Screen, { roles: ["manager"], params: { id: "sector-recepcao" } });

    expect(texts()).toContain("Sem permissão para esta ação");
    expect(texts()).toContain(
      `Seu perfil não permite ${action} setores. Fale com o administrador do SURA.`,
    );
  });
});
