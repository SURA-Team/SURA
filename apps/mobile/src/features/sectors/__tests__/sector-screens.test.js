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
  getSector,
  getSectorJobTitles,
  replaceSectorJobTitles,
  updateSector,
} = require("@/services/sectors/sectors-service");
const propertiesService = require("@/services/properties/properties-service");
const AppModal = require("@/components/ui/AppModal").default;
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

// Botão do pop-up aberto, que pode repetir o rótulo de um botão da tela.
async function pressDialogButton(label) {
  const modal = renderer.root.findByType(AppModal);
  const button = modal.find(
    (node) => node.props.label === label && typeof node.props.onPress === "function",
  );
  await act(async () => {
    await button.props.onPress();
  });
}

function dialogTitle() {
  const modal = renderer.root.findByType(AppModal);
  return modal.props.visible ? modal.props.title : null;
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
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

  it("lista as propriedades de todas as páginas, sem parar nas primeiras 100", async () => {
    const listProperties = jest
      .spyOn(propertiesService, "listProperties")
      .mockImplementation(async ({ page = 1, pageSize }) => ({
        items: [{ id: `property-page-${page}`, name: `Hotel da página ${page}`, type: "hotel" }],
        pagination: { page, pageSize, totalItems: 2 * pageSize, totalPages: 2 },
      }));

    await render(SectorDetailsScreen, { params: { id: "sector-recepcao" } });

    expect(listProperties).toHaveBeenCalledWith(expect.objectContaining({ page: 2 }));
    expect(texts()).toEqual(
      expect.arrayContaining(["Hotel da página 1", "Hotel da página 2"]),
    );
  });
});

describe("inativação de setor", () => {
  it("pede confirmação e inativa o setor sem vínculos", async () => {
    await render(SectorDetailsScreen, { params: { id: "sector-qualidade" } });
    await pressButton("Inativar");

    expect(dialogTitle()).toBe("Inativar setor?");

    await pressDialogButton("Inativar");

    expect(texts()).toContain("Setor inativado.");
  });

  it("mostra \"Não é possível inativar\" quando há vínculos ativos", async () => {
    await render(SectorDetailsScreen, { params: { id: "sector-recepcao" } });
    await pressButton("Inativar");
    await pressDialogButton("Inativar");

    expect(dialogTitle()).toBe("Não é possível inativar");
  });

  it("mostra \"Edição em conflito\" quando outra pessoa salvou antes (HTTP 412)", async () => {
    await render(SectorDetailsScreen, { params: { id: "sector-qualidade" } });
    const { etag } = await getSector("sector-qualidade");
    await updateSector(
      "sector-qualidade",
      { name: "Qualidade e Processos", type: "administrative" },
      { etag, roles: ["admin"] },
    );

    await pressButton("Inativar");
    await pressDialogButton("Inativar");

    expect(dialogTitle()).toBe("Edição em conflito");
  });
});

describe("edição de setor", () => {
  it("mostra \"Edição em conflito\" quando outra pessoa salvou antes (HTTP 412)", async () => {
    await render(EditSectorScreen, { params: { id: "sector-qualidade" } });
    const fields = renderer.root.findByType(SectorDataFields);
    await act(async () => {
      fields.props.onChange("name", "Conflito");
    });
    await pressButton("Salvar alterações");

    expect(dialogTitle()).toBe("Edição em conflito");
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

  // SPEC-006, história 2 (D12; SET 02.1 a 02.8).
  it("mostra \"Etapa 1 de 2\" e \"Etapa 2 de 2\", sem etapa de cargos (cenário 1)", async () => {
    await render(NewSectorScreen);
    expect(texts()).toContain("Etapa 1 de 2 · cerca de 2 min");
    const fields = renderer.root.findByType(SectorDataFields);
    await act(async () => {
      fields.props.onChange("name", "Lavanderia nova");
      fields.props.onChange("type", "support");
    });
    await pressButton("Próximo");

    expect(texts()).toContain("Etapa 2 de 2 · cerca de 2 min");
    expect(texts()).not.toContain("Cargos");
  });

  it("a conclusão oferece as três ações do SET 02.8 (cenário 3)", async () => {
    const { router } = require("expo-router");
    const createSpy = jest.spyOn(require("@/services/sectors/sectors-service"), "createSector");
    await render(NewSectorScreen);
    const fields = renderer.root.findByType(SectorDataFields);
    await act(async () => {
      fields.props.onChange("name", "Spa novo");
      fields.props.onChange("type", "operational");
    });
    await pressButton("Próximo");
    await pressButton("Cadastrar setor");
    const modal = renderer.root.findByType(AppModal).props;

    expect(createSpy.mock.calls[0][0]).toEqual({ name: "Spa novo", type: "operational" });
    expect(modal.primaryAction.label).toBe("Vincular a propriedades");
    expect(modal.secondaryAction.label).toBe("Ver setor");
    expect(modal.tertiaryAction.label).toBe("Cadastrar outro setor");
    expect(texts().some((text) => text.includes("SET-"))).toBe(false);

    modal.primaryAction.onPress();
    expect(router.replace).toHaveBeenLastCalledWith("/links/properties");
    modal.secondaryAction.onPress();
    expect(router.replace.mock.calls[router.replace.mock.calls.length - 1][0]).toMatch(
      /^[/]sectors[/].+/,
    );

    await act(async () => {
      modal.tertiaryAction.onPress();
    });
    expect(texts()).toContain("Etapa 1 de 2 · cerca de 2 min");
    expect(renderer.root.findByType(SectorDataFields).props.values.name).toBe("");
  });

  it("FORBIDDEN mostra o aviso do SET 07.1 (cenário 6)", async () => {
    const { ApiRequestError } = require("@/services/http/errors");
    jest
      .spyOn(require("@/services/sectors/sectors-service"), "createSector")
      .mockRejectedValue(new ApiRequestError("x", { status: 403, code: "FORBIDDEN" }));
    await render(NewSectorScreen);
    const fields = renderer.root.findByType(SectorDataFields);
    await act(async () => {
      fields.props.onChange("name", "Spa proibido");
      fields.props.onChange("type", "operational");
    });
    await pressButton("Próximo");
    await pressButton("Cadastrar setor");

    expect(dialogTitle()).toBe("Sem permissão para esta ação");
  });

  it("falha de rede no envio mostra o aviso de sem conexão (caso de borda)", async () => {
    const { ApiRequestError } = require("@/services/http/errors");
    jest
      .spyOn(require("@/services/sectors/sectors-service"), "createSector")
      .mockRejectedValue(new ApiRequestError("x", { status: 0, code: "NETWORK_ERROR" }));
    await render(NewSectorScreen);
    const fields = renderer.root.findByType(SectorDataFields);
    await act(async () => {
      fields.props.onChange("name", "Spa sem rede");
      fields.props.onChange("type", "operational");
    });
    await pressButton("Próximo");
    await pressButton("Cadastrar setor");

    expect(texts()).toContain("Sem conexão. Verifique a internet e tente novamente.");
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

// TASK-ORG-024; seção 6.7 da especificação de UX/UI.
describe("reativação de setor", () => {
  const INACTIVE_SECTOR = "sector-marketing";

  it("oferece \"Reativar\" só no setor inativo e só com `structures.sectors.update`", async () => {
    await render(SectorDetailsScreen, { params: { id: "sector-qualidade" } });
    expect(texts()).not.toContain("Reativar");
    act(() => renderer.unmount());

    await render(SectorDetailsScreen, { roles: ["manager"], params: { id: INACTIVE_SECTOR } });
    expect(texts()).not.toContain("Reativar");
    act(() => renderer.unmount());

    await render(SectorDetailsScreen, { params: { id: INACTIVE_SECTOR } });
    expect(texts()).toContain("Reativar");
    expect(texts()).not.toContain("Inativar");
  });

  it("pede confirmação e reativa o setor", async () => {
    await render(SectorDetailsScreen, { params: { id: INACTIVE_SECTOR } });
    await pressButton("Reativar");

    expect(dialogTitle()).toBe("Reativar setor?");

    await pressDialogButton("Reativar");

    expect(texts()).toContain("Setor reativado.");
    expect(texts()).toContain("Inativar");
  });

  it("mostra \"Setor já ativo\" quando outra pessoa reativou antes", async () => {
    const sectorsService = require("@/services/sectors/sectors-service");
    jest.spyOn(sectorsService, "activateSector").mockRejectedValue(
      Object.assign(new Error("Setor já ativo"), { status: 409, code: "SECTOR_ALREADY_ACTIVE" }),
    );
    await render(SectorDetailsScreen, { params: { id: INACTIVE_SECTOR } });

    await pressButton("Reativar");
    await pressDialogButton("Reativar");

    expect(dialogTitle()).toBe("Setor já ativo");
  });

  it("mostra \"Edição em conflito\" quando outra pessoa salvou antes (HTTP 412)", async () => {
    const { activateSector } = require("@/services/sectors/sectors-service");
    await render(SectorDetailsScreen, { params: { id: INACTIVE_SECTOR } });
    const { etag } = await getSector(INACTIVE_SECTOR);
    await activateSector(INACTIVE_SECTOR, { etag, roles: ["admin"] });

    await pressButton("Reativar");
    await pressDialogButton("Reativar");

    expect(dialogTitle()).toBe("Edição em conflito");
  });

  it("mostra \"Sem permissão para esta ação\" quando o servidor recusa", async () => {
    const sectorsService = require("@/services/sectors/sectors-service");
    jest.spyOn(sectorsService, "activateSector").mockRejectedValue(
      Object.assign(new Error("Proibido"), { status: 403, code: "FORBIDDEN" }),
    );
    await render(SectorDetailsScreen, { params: { id: INACTIVE_SECTOR } });

    await pressButton("Reativar");
    await pressDialogButton("Reativar");

    expect(dialogTitle()).toBe("Sem permissão para esta ação");
  });
});
