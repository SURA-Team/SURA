// Telas de setor sobre o mock de cliente (TASK-ORG-013): o detalhe mostra as
// propriedades em que o setor está ativo e nunca o código interno; o cadastro
// não é enviado sem nome ou tipo e aponta o nome repetido; as rotas de cadastro
// e edição mostram "Sem permissão para esta ação" ao perfil sem a permissão.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: { roles: ["admin"] }, params: {} };
const mockScrollTo = jest.fn();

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
  const { createElement, useImperativeHandle } = require("react");
  const { View } = require("react-native");
  return function MockKeyboardAwareScrollView({ children, ref }) {
    useImperativeHandle(ref, () => ({ scrollTo: mockScrollTo }));
    return createElement(View, null, children);
  };
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));

const React = require("react");
const { StyleSheet, Text, TextInput, View } = require("react-native");
const { act, create } = require("react-test-renderer");
const {
  HANDOFF_KINDS,
  resetItemHandoff,
  startItemHandoff,
  takeItemHandoff,
} = require("@/features/links/item-handoff");
const { MOCK_PROPERTIES } = require("@/services/mocks/fixtures/properties-fixtures");
const { resetSectors } = require("@/services/mocks/sectors-store");
const { resetSectorJobTitles } = require("@/services/mocks/sector-job-titles-store");
const { resetPropertyTypeSectors } = require("@/services/mocks/property-type-sectors-store");
const { setMockUsersServiceAvailable } = require("@/services/mocks/fixtures/sectors-fixtures");
const { resetUsersMock } = require("@/services/users/users-service.mock");
const { router } = require("expo-router");
const {
  getSector,
  getSectorInactivationImpact,
  getSectorJobTitles,
  replaceSectorJobTitles,
  updateSector,
} = require("@/services/sectors/sectors-service");
const propertiesService = require("@/services/properties/properties-service");
const { colors } = require("@/theme");
const AppModal = require("@/components/ui/AppModal").default;
const ButtonModule = require("@/components/ui/Button");
const StepperModule = require("@/components/ui/Stepper");
const SummaryCard = require("@/components/ui/SummaryCard").default;
const SectorDataFields = require("@/features/sectors/components/SectorDataFields").default;
const SectorReviewModule = require("@/features/sectors/components/SectorReview");
const SectorSummary = require("@/features/sectors/components/SectorSummary").default;
const SectorDetailsScreenModule = require("../../../app/sectors/[id]/index");
const SectorDetailsScreen = SectorDetailsScreenModule.default;
const {
  SECTOR_WITHOUT_PRESENCE_TEXT,
} = require("@/features/sectors/components/SectorDetails");
const { SECTOR_OFFLINE_BANNER } = SectorDetailsScreenModule;
const NewSectorScreen = require("../../../app/sectors/new").default;
const EditSectorScreen = require("../../../app/sectors/[id]/edit").default;
const SectorReview = SectorReviewModule.default;
const { SECTOR_REVIEW_NOTICE } = SectorReviewModule;
const Button = ButtonModule.default;
const { BUTTON_STYLES } = ButtonModule;
const Stepper = StepperModule.default;
const { STEPPER_VARIANTS } = StepperModule;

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

/** Estilo achatado do primeiro texto com esse conteúdo. */
function textStyle(content) {
  return StyleSheet.flatten(
    renderer.root.findAll((node) => node.props.children === content && node.props.style)[0].props
      .style,
  );
}

/** Linhas "nome: valor" da caixa lilás da revisão e da conclusão do cadastro. */
function summaryRows() {
  return renderer.root
    .findByType(SectorSummary)
    .findAll((node) => node.type === View && node.props.accessible)
    .map((node) => node.props.accessibilityLabel);
}

async function pressButton(label) {
  const button = renderer.root.find(
    (node) => node.props.label === label && typeof node.props.onPress === "function",
  );
  await act(async () => {
    await button.props.onPress();
  });
}

function screenButton(label) {
  return renderer.root.find(
    (node) => node.props.label === label && typeof node.props.onPress === "function",
  );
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
  resetPropertyTypeSectors();
  resetUsersMock();
  setMockUsersServiceAvailable(true);
  router.push.mockClear();
  resetItemHandoff();
  router.back.mockClear();
  router.replace.mockClear();
  mockScrollTo.mockClear();
});

// SPEC-006, história 3 (SET 06.32 a 06.48; D14 e D15).
describe("detalhe do setor", () => {
  const activeHotels = () =>
    MOCK_PROPERTIES.filter((property) => property.type === "hotel" && property.status !== "inactive")
      .map((property) => property.name)
      .sort((a, b) => a.localeCompare(b, "pt-BR", { sensitivity: "base" }));

  it("mostra o resumo e as propriedades em que o setor está ativo, de 10 em 10 (cenários 1 e 10)", async () => {
    await render(SectorDetailsScreen, { params: { id: "sector-recepcao" } });
    const hotels = activeHotels();
    const { sector } = await getSector("sector-recepcao");

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Recepção",
        "Ativo",
        "Operacional",
        "Resumo do setor",
        "Propriedades",
        "Colaboradores",
        "Presente em",
        "Hotéis",
      ]),
    );
    const numbers = renderer.root
      .findAll((node) => typeof node.props.children === "number")
      .map((node) => node.props.children);
    expect(numbers).toEqual(
      expect.arrayContaining([sector.propertiesCount, sector.collaboratorsCount]),
    );
    expect(hotels.length).toBeGreaterThan(10);
    hotels.slice(0, 10).forEach((hotel) => expect(texts()).toContain(hotel));
    expect(texts()).not.toContain(hotels[10]);
    expect(texts()).toContain(`Mostrando 10 de ${hotels.length} propriedades`);

    // "Presente em" é o último bloco; "Gestão por unidade" tem o seu botão.
    const more = renderer.root
      .findAll(
        (node) =>
          node.props.label === `Mostrar mais ${Math.min(10, hotels.length - 10)}` &&
          typeof node.props.onPress === "function" &&
          typeof node.type !== "string",
      )
      .at(-1);
    await act(async () => {
      await more.props.onPress();
    });

    expect(texts()).toContain(hotels[10]);
    expect(texts().some((text) => /SET-\d{4}/.test(text))).toBe(false);
    expect(texts().some((text) => /Responsáveis por hotel/.test(text))).toBe(false);
  });

  it("\"Voltar\" em 16 com a seta escura, como no SET 11.01 (AJUSTE-024)", async () => {
    await render(SectorDetailsScreen, { params: { id: "sector-recepcao" } });

    expect(textStyle("Voltar")).toMatchObject({ fontSize: 16, color: colors.brand.deep });
    const arrow = renderer.root.findAll((node) => node.props.name === "arrow-left")[0];
    expect(arrow.props.color).toBe(colors.brand.deep);
  });

  it("mostra os cargos com nome, colaboradores e Ver, sem o código do cargo (SET 11.01)", async () => {
    await render(SectorDetailsScreen, { params: { id: "sector-recepcao" } });
    const { jobTitles } = await getSectorJobTitles("sector-recepcao");
    const manager = jobTitles.find((item) => item.name === "Gerente de Recepção");

    expect(texts()).toEqual(
      expect.arrayContaining(["Cargos do setor", "Gerente de Recepção", "Recepcionista"]),
    );
    expect(texts().some((text) => /^(1 colaborador|\d+ colaboradores|Nenhum colaborador)$/.test(text))).toBe(true);
    expect(jobTitles.every((item) => typeof item.collaboratorsCount === "number")).toBe(true);
    expect(texts().some((text) => /CAR-\d{4}/.test(text))).toBe(false);

    const see = renderer.root.find(
      (node) => node.props.accessibilityLabel === "Ver Gerente de Recepção" && node.props.onPress,
    );
    await act(async () => see.props.onPress());

    expect(router.push).toHaveBeenCalledWith(`/job-titles/${manager.id}`);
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

  it("mostra o setor sem cargos (SET 06.33) e sem presença (SET 06.34)", async () => {
    await render(SectorDetailsScreen, { params: { id: "sector-qualidade" } });

    expect(texts()).toContain("Nenhum cargo neste setor");
    expect(texts()).toContain("Os cargos do setor são escolhidos em Vínculos.");
    expect(texts()).toContain(SECTOR_WITHOUT_PRESENCE_TEXT);
    expect(texts()).not.toContain("Hotéis");
  });

  it("com `structures.sectors.update`, mostra Editar setor e o bloco Inativar setor (cenário 3)", async () => {
    await render(SectorDetailsScreen, { params: { id: "sector-recepcao" } });

    expect(texts()).toEqual(expect.arrayContaining(["Editar setor", "Inativar setor", "Inativar"]));
    expect(texts()).toContain(
      "O setor sai das listas e não recebe novos cargos nem colaboradores. O histórico é mantido e dá para reativar depois.",
    );
    expect(texts()).not.toContain("Editar");

    await pressButton("Editar setor");

    expect(router.push).toHaveBeenCalledWith("/sectors/sector-recepcao/edit");
  });

  it("só leitura: sem a permissão, nem a barra nem o bloco aparecem (SET 06.35)", async () => {
    await render(SectorDetailsScreen, { roles: ["manager"], params: { id: "sector-recepcao" } });

    expect(texts()).not.toContain("Editar setor");
    expect(texts()).not.toContain("Inativar setor");
    expect(texts()).not.toContain("Inativar");
  });

  it("informa o setor inexistente (SET 06.40)", async () => {
    await render(SectorDetailsScreen, { params: { id: "sector-x" } });

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Setor não encontrado",
        "Ele pode ter sido removido ou o link está errado.",
        "Voltar à lista",
      ]),
    );
  });

  it("trocar de setor na mesma tela não deixa o anterior à vista", async () => {
    await render(SectorDetailsScreen, { params: { id: "sector-recepcao" } });
    expect(texts().join(" ")).toContain("setor Recepção");

    mockSession.params = { id: "sector-x" };
    await act(async () => {
      renderer.update(React.createElement(SectorDetailsScreen));
    });

    expect(texts()).toContain("Setor não encontrado");
    expect(texts().join(" ")).not.toContain("Recepção");
  });

  it("erro ao carregar mostra o SET 06.39", async () => {
    const sectorsService = require("@/services/sectors/sectors-service");
    jest.spyOn(sectorsService, "getSector").mockRejectedValue(
      Object.assign(new Error("Falha"), { status: 500, code: "INTERNAL_ERROR" }),
    );
    await render(SectorDetailsScreen, { params: { id: "sector-recepcao" } });

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Não foi possível carregar o setor",
        "Confira sua internet e tente novamente.",
        "Tentar novamente",
      ]),
    );
  });

  it("Serviço de Usuários fora do ar: traços e o aviso das equipes (SET 11.02)", async () => {
    setMockUsersServiceAvailable(false);
    await render(SectorDetailsScreen, { params: { id: "sector-recepcao" } });

    expect(texts()).toContain("—");
    expect(texts()).toContain("Colaboradores: —");
    expect(texts()).toContain(
      "Não foi possível mostrar o tamanho das equipes agora. Os responsáveis aparecem normalmente.",
    );
  });

  it("durante o envio, a confirmação mostra \"Inativando…\" (SET 06.43)", async () => {
    const sectorsService = require("@/services/sectors/sectors-service");
    let finish;
    jest
      .spyOn(sectorsService, "inactivateSector")
      .mockImplementation(() => new Promise((resolve) => { finish = resolve; }));
    await render(SectorDetailsScreen, { params: { id: "sector-qualidade" } });
    await pressButton("Inativar");

    const modal = renderer.root.findByType(AppModal);
    const confirm = modal.find(
      (node) => node.props.label === "Sim, inativar setor" && typeof node.props.onPress === "function",
    );
    act(() => {
      confirm.props.onPress();
    });
    await act(async () => {});

    expect(dialogTitle()).toBe("Inativando Qualidade…");
    expect(renderer.root.findByType(AppModal).props.description).toBe(
      "Aguarde. Não feche esta tela.",
    );

    const { sector, etag } = await getSector("sector-qualidade");
    await act(async () => finish({ sector: { ...sector, status: "inactive" }, etag }));
  });

  it("falha de rede no carregamento mostra o estado de sem conexão (SET 06.41)", async () => {
    const sectorsService = require("@/services/sectors/sectors-service");
    jest.spyOn(sectorsService, "getSector").mockRejectedValue(
      Object.assign(new Error("Sem rede"), { status: 0, code: "NETWORK_ERROR" }),
    );
    await render(SectorDetailsScreen, { params: { id: "sector-recepcao" } });

    expect(texts()).toContain("Sem conexão");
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

describe("inativação de setor (SPEC-006, história 3)", () => {
  function dialogProps() {
    return renderer.root.findByType(AppModal).props;
  }

  async function giveQualityThreeJobTitles() {
    const { etag } = await getSectorJobTitles("sector-qualidade");
    const { jobTitles } = await getSectorJobTitles("sector-recepcao");
    await replaceSectorJobTitles(
      "sector-qualidade",
      { jobTitleIds: jobTitles.slice(0, 3).map((item) => item.id) },
      { etag, roles: ["admin"] },
    );
  }

  it("consulta antes, confirma com os convites a cancelar e inativa; os cargos saem da lista (cenários 4.1 e 4.7; SET 10.01 e 10.04)", async () => {
    await giveQualityThreeJobTitles();
    const impact = await getSectorInactivationImpact("sector-qualidade", { roles: ["admin"] });
    const invitations = impact.details.effects.pendingInvitationsCount;
    expect(invitations).toBeGreaterThan(0);
    await render(SectorDetailsScreen, { params: { id: "sector-qualidade" } });
    await pressButton("Inativar");

    expect(dialogTitle()).toBe("Inativar Qualidade?");
    expect(dialogProps().description).toBe(
      "O setor sai das listas e não recebe novos cargos nem pessoas.",
    );
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Os cargos saem da lista deste setor e continuam ativos nos demais.",
        `${invitations} convites pendentes serão cancelados.`,
        "Histórico mantido · dá para reativar depois.",
      ]),
    );
    expect(textStyle("Histórico mantido · dá para reativar depois.")).toMatchObject({
      fontSize: 13,
      lineHeight: 19,
    });
    expect(texts().join(" ")).not.toMatch(/avisad/i);

    await pressDialogButton("Sim, inativar setor");
    await act(async () => {});

    expect(texts()).toContain(`Setor inativado. ${invitations} convites pendentes foram cancelados.`);
    expect(texts()).toContain("Inativo");
    expect(texts()).toContain("Reativar setor");
    expect(texts()).toContain("Nenhum cargo neste setor");
    expect(texts()).toContain(
      "Os cargos saíram da lista do setor ao inativar e continuam ativos nos demais.",
    );
  });

  it("sem convites, a confirmação não tem a linha dos convites, e o aviso de sucesso é o curto (cenários 4.1 e 4.7; SET 10.02)", async () => {
    jest.spyOn(require("@/services/sectors/sectors-service"), "getSectorInactivationImpact")
      .mockResolvedValue({
        blocked: false,
        code: null,
        details: { propertyTypes: [], effects: { pendingInvitationsCount: 0, removedJobTitlesCount: 0 } },
      });
    await render(SectorDetailsScreen, { params: { id: "sector-manutencao" } });
    await pressButton("Inativar");

    expect(texts()).toContain("Os cargos saem da lista deste setor e continuam ativos nos demais.");
    expect(texts().some((text) => /convite/i.test(text))).toBe(false);
  });

  it("bloqueado pelo tipo, a consulta abre o SET 10.03 sem a confirmação; as três ações levam aonde devem (cenários 4.3 e 5)", async () => {
    await render(SectorDetailsScreen, { params: { id: "sector-recepcao" } });
    await pressButton("Inativar");

    expect(dialogTitle()).toBe("Não é possível inativar");
    expect(dialogProps().description).toBe(
      "O Recepção ainda está nos setores destes tipos de propriedade. Retire-o desses tipos antes de inativar.",
    );
    expect(texts()).toEqual(expect.arrayContaining(["O QUE IMPEDE", "Hotéis"]));
    expect(textStyle("O QUE IMPEDE")).toMatchObject({ fontSize: 13, lineHeight: 19 });
    expect(texts().some((text) => /convite/i.test(text))).toBe(false);
    expect(dialogProps().primaryAction.label).toBe("Abrir Vínculos → Propriedades");
    expect(dialogProps().secondaryAction.label).toBe("Ver colaboradores");
    expect(dialogProps().tertiaryAction.label).toBe("Entendi");

    await pressDialogButton("Ver colaboradores");
    expect(router.push).toHaveBeenCalledWith({
      pathname: "/users",
      params: { sectorId: "sector-recepcao" },
    });

    await pressButton("Inativar");
    await pressDialogButton("Abrir Vínculos → Propriedades");
    expect(router.push).toHaveBeenCalledWith("/links/properties");
  });

  it("Serviço de Usuários fora do ar na consulta: a confirmação não abre, e \"Tentar novamente\" repete a consulta (cenários 4.8 e 4.9; SET 10.05)", async () => {
    await render(SectorDetailsScreen, { params: { id: "sector-qualidade" } });
    setMockUsersServiceAvailable(false);
    await pressButton("Inativar");

    expect(dialogTitle()).toBe("Não foi possível inativar agora");
    expect(dialogProps().description).toBe(
      "O sistema não respondeu. Nada foi alterado e nenhum convite foi cancelado.",
    );
    expect(dialogProps().secondaryAction.label).toBe("Fechar");
    // Sem efeitos nem bloqueio, nada entre o texto e os botões (AJUSTE-034).
    expect(React.Children.toArray(dialogProps().children)).toHaveLength(0);
    expect(texts()).toContain("Ativo");
    expect((await getSector("sector-qualidade")).sector.status).toBe("active");

    setMockUsersServiceAvailable(true);
    await pressDialogButton("Tentar novamente");

    expect(dialogTitle()).toBe("Inativar Qualidade?");
  });

  it("503 na ação, com a consulta livre: SET 10.05, e \"Tentar novamente\" repete a ação (cenário 4.8)", async () => {
    const sectorsService = require("@/services/sectors/sectors-service");
    const inactivate = jest
      .spyOn(sectorsService, "inactivateSector")
      .mockRejectedValue(Object.assign(new Error("Indisponível"), { status: 503 }));
    await render(SectorDetailsScreen, { params: { id: "sector-qualidade" } });
    await pressButton("Inativar");
    await pressDialogButton("Sim, inativar setor");

    expect(dialogTitle()).toBe("Não foi possível inativar agora");

    await pressDialogButton("Tentar novamente");
    expect(inactivate).toHaveBeenCalledTimes(2);
  });

  it("`FORBIDDEN` mostra o aviso do SET 06.47 (cenário 8)", async () => {
    const sectorsService = require("@/services/sectors/sectors-service");
    jest.spyOn(sectorsService, "inactivateSector").mockRejectedValue(
      Object.assign(new Error("Proibido"), { status: 403, code: "FORBIDDEN" }),
    );
    await render(SectorDetailsScreen, { params: { id: "sector-qualidade" } });
    await pressButton("Inativar");
    await pressDialogButton("Sim, inativar setor");

    expect(dialogTitle()).toBe("Sem permissão para esta ação");
    expect(dialogProps().description).toBe(
      "Você não tem permissão para inativar setores. Fale com o administrador do SURA.",
    );
  });

  it("HTTP 412 mostra o SET 06.46 e a tela já mostra a versão atual", async () => {
    await render(SectorDetailsScreen, { params: { id: "sector-qualidade" } });
    const { etag } = await getSector("sector-qualidade");
    await updateSector(
      "sector-qualidade",
      { name: "Qualidade e Processos", type: "administrative" },
      { etag, roles: ["admin"] },
    );

    await pressButton("Inativar");
    await pressDialogButton("Sim, inativar setor");

    expect(dialogTitle()).toBe("Este setor foi alterado");
    expect(texts()).toContain("Qualidade e Processos");

    await pressDialogButton("Ver situação atual");

    expect(dialogTitle()).toBeNull();
  });

  it("falha de rede mostra o aviso de sem conexão e não muda a situação (caso de borda)", async () => {
    const sectorsService = require("@/services/sectors/sectors-service");
    jest.spyOn(sectorsService, "inactivateSector").mockRejectedValue(
      Object.assign(new Error("Sem rede"), { status: 0, code: "NETWORK_ERROR" }),
    );
    await render(SectorDetailsScreen, { params: { id: "sector-qualidade" } });
    await pressButton("Inativar");
    await pressDialogButton("Sim, inativar setor");

    expect(dialogTitle()).toBeNull();
    expect(texts()).toContain(SECTOR_OFFLINE_BANNER);
    expect(texts()).toContain("Ativo");
  });

  it("sem internet, Editar setor e Inativar ficam desabilitados até a internet voltar (SET 06.41; DEC-116 q1)", async () => {
    const sectorsService = require("@/services/sectors/sectors-service");
    jest.spyOn(sectorsService, "inactivateSector").mockRejectedValue(
      Object.assign(new Error("Sem rede"), { status: 0, code: "NETWORK_ERROR" }),
    );
    await render(SectorDetailsScreen, { params: { id: "sector-qualidade" } });
    await pressButton("Inativar");
    await pressDialogButton("Sim, inativar setor");

    expect(texts()).toContain(SECTOR_OFFLINE_BANNER);
    expect(screenButton("Inativar").props.disabled).toBe(true);
    expect(screenButton("Editar setor").props.disabled).toBe(true);

    // "Tentar novamente" da faixa recarrega o setor, agora com a internet de volta.
    const retry = renderer.root.find(
      (node) =>
        node.props.accessibilityRole === "button" &&
        typeof node.props.onPress === "function" &&
        node.findAll((child) => child.props.children === "Tentar novamente").length > 0,
    );
    await act(async () => {
      await retry.props.onPress();
    });

    expect(texts()).not.toContain(SECTOR_OFFLINE_BANNER);
    expect(screenButton("Inativar").props.disabled).toBeFalsy();
    expect(screenButton("Editar setor").props.disabled).toBeFalsy();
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
    // A troca de nome pede "Antes de confirmar" (SPEC-006, D16).
    await pressDialogButton("Confirmar mesmo assim");

    expect(dialogTitle()).toBe("Edição em conflito");
  });
});

describe("cadastro de setor", () => {
  it("não avança sem nome nem tipo", async () => {
    await render(NewSectorScreen);
    await pressButton("Continuar: Revisão");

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
    await pressButton("Continuar: Revisão");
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
    await pressButton("Continuar: Revisão");
    await pressButton("Cadastrar setor");

    expect(texts()).toContain("Spa cadastrado!");
    expect(texts()).toContain(
      "Ele já aparece na lista. Próximo passo: vincular o setor aos tipos de propriedade.",
    );
  });

  // SPEC-006, história 2 (D12); visual dos SET 06.22, 06.24 e 06.25 (AJUSTE-023).
  it("mostra \"Etapa 1 de 2\" e \"Etapa 2 de 2\", sem etapa de cargos (cenário 1)", async () => {
    await render(NewSectorScreen);
    expect(texts()).toEqual(expect.arrayContaining(["Etapa 1 de 2", "cerca de 1 min"]));
    const fields = renderer.root.findByType(SectorDataFields);
    await act(async () => {
      fields.props.onChange("name", "Lavanderia nova");
      fields.props.onChange("type", "support");
    });
    await pressButton("Continuar: Revisão");

    expect(texts()).toEqual(expect.arrayContaining(["Etapa 2 de 2", "cerca de 1 min"]));
    expect(texts()).not.toContain("Cargos");
  });

  it("etapas em barras, frase do cadastro e botões como no SET 06.22 (AJUSTE-023)", async () => {
    await render(NewSectorScreen);

    expect(renderer.root.findByType(Stepper).props.variant).toBe(STEPPER_VARIANTS.BARS);
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Informe o nome e o tipo. Cargos e presença são definidos depois, em Vínculos.",
        "Preencha os dados do setor.",
      ]),
    );
    expect(textStyle("Voltar")).toMatchObject({ fontSize: 16, color: colors.brand.deep });
    expect(screenButton("Cancelar").props.buttonStyle).toBe(BUTTON_STYLES.CLEAR);
    expect(textStyle("Continuar: Revisão")).toMatchObject({ fontSize: 16 });
    // Com a letra grande do celular, o rótulo encolhe em vez de ser cortado.
    expect(screenButton("Continuar: Revisão").props.shrinkLabel).toBe(true);
  });

  it("os campos do cadastro têm a altura, o raio e as letras do SET 06.22 (AJUSTE-023)", async () => {
    await render(NewSectorScreen);

    expect(StyleSheet.flatten(renderer.root.findByType(TextInput).props.style)).toMatchObject({
      height: 51,
      borderRadius: 12,
      fontSize: 16,
    });
    ["Nome do setor", "Tipo do setor"].forEach((label) =>
      expect(textStyle(label)).toMatchObject({
        fontSize: 13,
        letterSpacing: 0,
        color: colors.palette.grey[600],
      }),
    );
  });

  it("a revisão mostra os dados na caixa lilás, o aviso e \"Editar dados\", que volta à etapa Dados (SET 06.24; AJUSTE-023)", async () => {
    await render(NewSectorScreen);
    await act(async () => {
      const { onChange } = renderer.root.findByType(SectorDataFields).props;
      onChange("name", "Lavanderia nova");
      onChange("type", "support");
    });
    await pressButton("Continuar: Revisão");

    expect(texts()).toEqual(
      expect.arrayContaining(["Revise antes de cadastrar", SECTOR_REVIEW_NOTICE]),
    );
    expect(summaryRows()).toEqual([
      "Nome do setor: Lavanderia nova",
      "Tipo do setor: Suporte",
      "Situação: Ativo",
    ]);
    expect(
      StyleSheet.flatten(
        renderer.root.findByType(SectorSummary).findAllByType(View)[0].props.style,
      ),
    ).toMatchObject({ backgroundColor: colors.palette.primary[50], borderRadius: 12 });

    const edit = renderer.root
      .findByType(SectorReview)
      .find((node) => node.props.accessibilityRole === "button" && node.props.onPress);
    expect(edit.findByType(Text).props.children).toBe("Editar dados");
    const { marginVertical, paddingVertical } = StyleSheet.flatten(
      edit.props.style({ pressed: false }),
    );
    // Texto de 20 com 44 de toque, sem ocupar mais espaço na página.
    expect(20 + 2 * paddingVertical).toBe(44);
    expect(paddingVertical + marginVertical).toBe(0);
    await act(async () => edit.props.onPress());

    expect(texts()).toContain("Etapa 1 de 2");
    expect(renderer.root.findByType(SectorDataFields).props.values).toEqual({
      name: "Lavanderia nova",
      type: "support",
    });
  });

  it("a conclusão ocupa a página, com tipo, situação e as três ações (cenário 3; SET 06.25)", async () => {
    const { router } = require("expo-router");
    const createSpy = jest.spyOn(require("@/services/sectors/sectors-service"), "createSector");
    await render(NewSectorScreen);
    const fields = renderer.root.findByType(SectorDataFields);
    await act(async () => {
      fields.props.onChange("name", "Spa novo");
      fields.props.onChange("type", "operational");
    });
    await pressButton("Continuar: Revisão");
    await pressButton("Cadastrar setor");

    expect(createSpy.mock.calls[0][0]).toEqual({ name: "Spa novo", type: "operational" });
    expect(dialogTitle()).toBeNull();
    expect(renderer.root.findAllByType(SectorDataFields)).toHaveLength(0);
    expect(texts()).toContain("Spa novo cadastrado!");
    expect(texts()).not.toContain("Cadastrar novo setor");
    expect(summaryRows()).toEqual(["Tipo do setor: Operacional", "Situação: Ativo"]);
    expect(texts().some((text) => text.includes("SET-"))).toBe(false);

    await pressButton("Vincular a propriedades");
    expect(router.replace).toHaveBeenLastCalledWith("/links/properties");
    await pressButton("Ver setor");
    expect(router.replace.mock.calls[router.replace.mock.calls.length - 1][0]).toMatch(
      /^[/]sectors[/].+/,
    );

    await pressButton("Cadastrar outro setor");
    expect(texts()).toContain("Etapa 1 de 2");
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
    await pressButton("Continuar: Revisão");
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
    await pressButton("Continuar: Revisão");
    await pressButton("Cadastrar setor");

    expect(texts()).toContain("Sem conexão. Verifique a internet e tente novamente.");
  });

  it("Cancelar com o nome preenchido sai sem pop-up e sem rascunho (DEC-099 q2)", async () => {
    router.replace.mockClear();
    await render(NewSectorScreen);
    const fields = renderer.root.findByType(SectorDataFields);
    await act(async () => {
      fields.props.onChange("name", "Spa cancelado");
    });
    await pressButton("Cancelar");

    expect(dialogTitle()).toBeNull();
    expect(router.replace).toHaveBeenCalledWith("/sectors");
  });
  async function createSpa(params) {
    await render(NewSectorScreen, { params });
    const fields = renderer.root.findByType(SectorDataFields);
    await act(async () => {
      fields.props.onChange("name", "Spa");
      fields.props.onChange("type", "operational");
    });
    await pressButton("Continuar: Revisão");
    await pressButton("Cadastrar setor");
  }

  it("aberto pela seleção de Vínculos (`origin=links`), oferece o setor e volta, sem a confirmação (SPEC-008, D6 revista pela DEC-045)", async () => {
    jest.spyOn(router, "canGoBack").mockReturnValue(true);
    startItemHandoff(HANDOFF_KINDS.CREATED_SECTOR);
    await createSpa({ origin: "links" });

    expect(dialogTitle()).toBeNull();
    expect(texts()).not.toContain("Spa cadastrado!");
    expect(router.back).toHaveBeenCalledTimes(1);
    expect(takeItemHandoff(HANDOFF_KINDS.CREATED_SECTOR)).toEqual({
      id: expect.any(String),
      name: "Spa",
    });
  });

  it("sem `origin`, mantém a confirmação e não oferece o setor à lista completa", async () => {
    startItemHandoff(HANDOFF_KINDS.CREATED_SECTOR);
    await createSpa({});

    expect(texts()).toContain("Spa cadastrado!");
    expect(router.back).not.toHaveBeenCalled();
    expect(takeItemHandoff(HANDOFF_KINDS.CREATED_SECTOR)).toBeNull();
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

// SPEC-006, história 4 (D16; SET 04, 04.1 e 04.5 a 04.7).
describe("edição de setor — dados gerais (SPEC-006, história 4)", () => {
  const sectorsService = require("@/services/sectors/sectors-service");

  async function typeName(name) {
    const fields = renderer.root.findByType(SectorDataFields);
    await act(async () => {
      fields.props.onChange("name", name);
    });
  }

  function openModal() {
    return renderer.root.findAllByType(AppModal).find((modal) => modal.props.visible)?.props;
  }

  it("mostra só os dados gerais, sem cargos nem \"Seção da edição\", e o aviso do histórico (cenário 1)", async () => {
    await render(EditSectorScreen, { params: { id: "sector-recepcao" } });

    expect(texts()).not.toContain("Seção da edição");
    expect(texts()).not.toContain("Cargos");
    expect(texts()).toContain("As mudanças ficam no histórico do setor.");
  });

  it("cartão lilás com nome, tipo e situação salvos, e \"Situação\" travada (SET 06.49; AJUSTE-023)", async () => {
    await render(EditSectorScreen, { params: { id: "sector-recepcao" } });
    await typeName("Recepção Central");

    const summary = renderer.root.findByType(SummaryCard);
    expect(summary.findAllByType(Text).map((node) => node.props.children)).toEqual([
      "Recepção",
      "Operacional • Ativo",
    ]);
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Atualize os dados gerais do setor Recepção.",
        "Dados gerais",
        "Nome e tipo do setor. Os cargos do setor são definidos em Vínculos.",
        "Para mudar a situação, use Inativar ou Reativar.",
      ]),
    );
    expect(
      renderer.root.findAll(
        (node) => node.props.accessibilityLabel === "Situação: Ativo. Não pode ser alterado.",
      ).length,
    ).toBeGreaterThan(0);
    // Só o nome é digitável.
    expect(renderer.root.findAllByType(TextInput)).toHaveLength(1);
  });

  it("os botões ficam na barra de baixo, e \"Salvar alterações\" desligado é cinza (SET 06.49; AJUSTE-023)", async () => {
    await render(EditSectorScreen, { params: { id: "sector-recepcao" } });
    const barLabels = () =>
      renderer.root
        .find((node) => node.type === View && node.props.testID === "sector-edit-action-bar")
        .findAllByType(Button)
        .map((button) => button.props.label);

    expect(barLabels()).toEqual(["Cancelar", "Salvar alterações"]);
    expect(screenButton("Salvar alterações").props.shrinkLabel).toBe(true);
    expect(screenButton("Cancelar").props.buttonStyle).toBe(BUTTON_STYLES.CLEAR);
    expect(textStyle("Salvar alterações").color).toBe(colors.palette.grey[400]);

    await typeName("Recepção Central");
    expect(textStyle("Salvar alterações").color).toBe(colors.text.onBrand);
  });

  it("troca de nome pede \"Antes de confirmar\"; \"Cancelar\" não envia (cenário 2)", async () => {
    const update = jest.spyOn(sectorsService, "updateSector");
    await render(EditSectorScreen, { params: { id: "sector-recepcao" } });
    await typeName("Recepção Central");
    await pressButton("Salvar alterações");

    expect(openModal()).toMatchObject({
      title: "Antes de confirmar",
      description: "A troca será registrada no histórico e pode alterar fluxos em andamento.",
    });
    expect(openModal().primaryAction.label).toBe("Confirmar mesmo assim");
    expect(openModal().secondaryAction.label).toBe("Cancelar");

    await act(async () => {
      openModal().secondaryAction.onPress?.();
    });
    expect(update).not.toHaveBeenCalled();
  });

  it("confirmar salva só `name` e `type` e mostra \"Alterações salvas\" (cenário 3)", async () => {
    const update = jest.spyOn(sectorsService, "updateSector");
    await render(EditSectorScreen, { params: { id: "sector-recepcao" } });
    await typeName("Recepção Central");
    await pressButton("Salvar alterações");
    await act(async () => {
      await openModal().primaryAction.onPress();
    });

    expect(update).toHaveBeenCalledTimes(1);
    expect(Object.keys(update.mock.calls[0][1]).sort()).toEqual(["name", "type"]);
    expect(texts()).toContain("Alterações salvas");
  });

  it("só a troca de tipo salva direto, sem pop-up", async () => {
    const update = jest.spyOn(sectorsService, "updateSector");
    await render(EditSectorScreen, { params: { id: "sector-recepcao" } });
    const fields = renderer.root.findByType(SectorDataFields);
    const otherType = fields.props.typeOptions.find(
      (option) => option.value !== fields.props.values.type,
    ).value;
    await act(async () => {
      fields.props.onChange("type", otherType);
    });
    await pressButton("Salvar alterações");

    expect(update).toHaveBeenCalledTimes(1);
    expect(texts()).toContain("Alterações salvas");
  });

  it("sair com alterações pede o descarte (cenário 5)", async () => {
    await render(EditSectorScreen, { params: { id: "sector-recepcao" } });
    await typeName("Recepção 2");
    await pressButton("Cancelar");

    expect(openModal().title).toBe("Descartar alterações?");
  });

  it("nome repetido aparece no campo Nome (cenário 6)", async () => {
    await render(EditSectorScreen, { params: { id: "sector-recepcao" } });
    await typeName("Governança");
    await pressButton("Salvar alterações");
    await act(async () => {
      await openModal().primaryAction.onPress();
    });

    expect(texts()).toContain("Já existe um setor com este nome.");
  });

  it("FORBIDDEN mostra o SET 07.2 (cenário 7)", async () => {
    const { ApiRequestError } = require("@/services/http/errors");
    jest
      .spyOn(sectorsService, "updateSector")
      .mockRejectedValue(new ApiRequestError("x", { status: 403, code: "FORBIDDEN" }));
    await render(EditSectorScreen, { params: { id: "sector-recepcao" } });
    const fields = renderer.root.findByType(SectorDataFields);
    const otherType = fields.props.typeOptions.find(
      (option) => option.value !== fields.props.values.type,
    ).value;
    await act(async () => {
      fields.props.onChange("type", otherType);
    });
    await pressButton("Salvar alterações");

    expect(openModal().title).toBe("Sem permissão para esta ação");
  });

  it("falha de rede ao salvar avisa e não altera nada (caso de borda)", async () => {
    const { ApiRequestError } = require("@/services/http/errors");
    jest
      .spyOn(sectorsService, "updateSector")
      .mockRejectedValue(new ApiRequestError("x", { status: 0, code: "NETWORK_ERROR" }));
    await render(EditSectorScreen, { params: { id: "sector-recepcao" } });
    const fields = renderer.root.findByType(SectorDataFields);
    const otherType = fields.props.typeOptions.find(
      (option) => option.value !== fields.props.values.type,
    ).value;
    await act(async () => {
      fields.props.onChange("type", otherType);
    });
    await pressButton("Salvar alterações");

    const failure = "Sem conexão. Verifique a internet e tente novamente.";
    expect(texts()).toContain(failure);
    expect(renderer.root.findByType(SectorDataFields).props.values.type).toBe(otherType);
    // No fim da rolagem, a barra fixa cobriria o aviso (AJUSTE-023).
    expect(texts().indexOf(failure)).toBeLessThan(texts().indexOf("Dados gerais"));
    expect(mockScrollTo).toHaveBeenLastCalledWith({ y: 0, animated: true });
  });
});

describe("edição de setor — \"Ver alterações\" (SPEC-006, história 4, cenário 4)", () => {
  const sectorsService = require("@/services/sectors/sectors-service");

  function openModal() {
    return renderer.root.findAllByType(AppModal).find((modal) => modal.props.visible)?.props;
  }

  /** Outra pessoa salva o setor depois que a tela o carregou. */
  async function saveAsAnotherPerson(id, changes) {
    const { sector, etag } = await sectorsService.getSector(id);
    await sectorsService.updateSector(
      id,
      { name: sector.name, type: sector.type, ...changes },
      { etag, roles: ["admin"] },
    );
  }

  async function conflictWithTypeChange() {
    await render(EditSectorScreen, { params: { id: "sector-manutencao" } });
    const fields = renderer.root.findByType(SectorDataFields);
    const original = fields.props.values;
    const otherType = fields.props.typeOptions.find(
      (option) => option.value !== original.type,
    ).value;
    await saveAsAnotherPerson("sector-manutencao", { type: otherType });
    await act(async () => {
      fields.props.onChange("name", "Manutenção predial");
    });
    await pressButton("Salvar alterações");
    await act(async () => {
      await openModal().primaryAction.onPress();
    });
    return { original, otherType };
  }

  it("mostra o campo que a outra pessoa mudou, com o valor anterior e o novo", async () => {
    await conflictWithTypeChange();
    expect(openModal().title).toBe("Edição em conflito");

    await act(async () => {
      openModal().primaryAction.onPress();
    });

    expect(openModal().title).toBe("Ver alterações");
    expect(openModal().description).toContain("Tipo:");
    expect(openModal().primaryAction.label).toBe("Revisar sobre a versão atual");
    expect(openModal().secondaryAction.label).toBe("Descartar minhas alterações");
  });

  it("\"Revisar sobre a versão atual\" mantém o nome digitado sobre a versão atual e salva com o ETag novo", async () => {
    const update = jest.spyOn(sectorsService, "updateSector");
    const { otherType } = await conflictWithTypeChange();
    await act(async () => {
      openModal().primaryAction.onPress();
    });
    await act(async () => {
      openModal().primaryAction.onPress();
    });
    const fields = renderer.root.findByType(SectorDataFields);

    expect(fields.props.values).toEqual(
      expect.objectContaining({ name: "Manutenção predial", type: otherType }),
    );

    await pressButton("Salvar alterações");
    await act(async () => {
      await openModal().primaryAction.onPress();
    });

    const last = update.mock.calls[update.mock.calls.length - 1];
    expect(last[1]).toEqual({ name: "Manutenção predial", type: otherType });
    expect(texts()).toContain("Alterações salvas");
  });

  it("\"Descartar minhas alterações\" fica com a versão atual", async () => {
    const { original, otherType } = await conflictWithTypeChange();
    await act(async () => {
      openModal().primaryAction.onPress();
    });
    await act(async () => {
      openModal().secondaryAction.onPress();
    });

    expect(renderer.root.findByType(SectorDataFields).props.values).toEqual(
      expect.objectContaining({ name: original.name, type: otherType }),
    );
  });
});

// SPEC-012, história 3 (T055): "Histórico recente" no detalhe do setor, com a
// primeira página do histórico (cenários 3.1, 3.2 e 3.3; HIST 12.01 a 12.07).
describe("\"Histórico recente\" no detalhe do setor (SPEC-012, história 3)", () => {
  const historyService = require("@/services/history/history-service");
  const { router: historyRouter } = require("expo-router");
  const permissionsService = require("@/services/permissions/permissions-service");
  const { PERMISSIONS } = permissionsService;
  const FAILURE = "Não foi possível carregar o histórico recente.";

  afterEach(() => jest.restoreAllMocks());

  async function open() {
    await render(SectorDetailsScreen, { params: { id: "sector-recepcao" } });
    await act(async () => {});
  }

  it("consulta a primeira página com pageSize=5 e mostra o bloco (cenário 3.1; HIST 12.01)", async () => {
    const list = jest.spyOn(historyService, "listSectorHistory");
    await open();

    expect(list).toHaveBeenCalledWith("sector-recepcao", { page: 1, pageSize: 5 }, { roles: ["admin"] });
    expect(texts()).toContain("Histórico recente");
    expect(texts()).toContain("Últimas mudanças.");
    const { items } = await list.mock.results[0].value;
    expect(items.length).toBeGreaterThan(0);
    expect(items.length).toBeLessThanOrEqual(5);
  });

  it("\"Ver histórico completo\" abre o histórico do setor em 1 toque (SC-002)", async () => {
    await open();
    historyRouter.push.mockClear();
    await pressButton("Ver histórico completo");

    expect(historyRouter.push).toHaveBeenCalledWith({
      pathname: "/sectors/[id]/history",
      params: { id: "sector-recepcao", name: "Recepção" },
    });
  });

  it("com a permissão só com escopo, o bloco não aparece e nada é consultado (cenário 3.2; HIST 12.07)", async () => {
    jest.spyOn(permissionsService, "getUserGrants").mockResolvedValue([
      { code: PERMISSIONS.SECTORS_READ },
      { code: PERMISSIONS.HISTORY_READ, scope: "property" },
    ]);
    const list = jest.spyOn(historyService, "listSectorHistory");
    await open();

    const shown = texts().join(" ");
    expect(shown).toContain("Recepção");
    expect(shown).not.toContain("Histórico recente");
    expect(list).not.toHaveBeenCalled();
  });

  it("sem a permissão, o bloco não aparece, nada o substitui e nada é consultado (cenário 3.2; HIST 12.07)", async () => {
    jest
      .spyOn(permissionsService, "getUserGrants")
      .mockResolvedValue([{ code: PERMISSIONS.SECTORS_READ }]);
    const list = jest.spyOn(historyService, "listSectorHistory");
    await open();

    const shown = texts().join(" ");
    expect(shown).toContain("Recepção");
    expect(shown).not.toContain("Histórico recente");
    expect(shown).not.toContain(FAILURE);
    expect(list).not.toHaveBeenCalled();
  });

  it("sem alterações registradas, mostra o vazio do HIST 12.04 (cenário 3.3)", async () => {
    jest.spyOn(historyService, "listSectorHistory").mockResolvedValue({
      items: [],
      pagination: { page: 1, pageSize: 5, totalItems: 0, totalPages: 0 },
    });
    await open();

    expect(texts()).toContain("Histórico recente");
    expect(texts()).toContain("Nenhuma alteração registrada ainda.");
    expect(texts()).not.toContain("Ver histórico completo");
  });

  it("na falha, mostra o erro do HIST 12.06, e a nova tentativa consulta de novo", async () => {
    const list = jest
      .spyOn(historyService, "listSectorHistory")
      .mockRejectedValueOnce(new Error("falhou"));
    await open();

    expect(texts()).toContain(FAILURE);
    expect(texts()).not.toContain("Ver histórico completo");
    const retry = renderer.root.find(
      (node) =>
        node.props.accessibilityRole === "button" &&
        typeof node.props.onPress === "function" &&
        node.findAll((child) => child.props.children === "Tentar novamente").length > 0,
    );
    await act(async () => {
      retry.props.onPress();
    });
    await act(async () => {});

    expect(list).toHaveBeenCalledTimes(2);
    expect(texts()).not.toContain(FAILURE);
    expect(texts()).toContain("Ver histórico completo");
  });
});
