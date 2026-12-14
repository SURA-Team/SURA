// Detalhe da propriedade e inativação (SPEC-005, história 3; PROP 05.12 a
// 05.28), sobre o mock de cliente. As propriedades não têm `reset`
// no mock, então cada teste que inativa usa uma propriedade diferente.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: { roles: ["admin"] }, params: {} };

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
const { Linking } = require("react-native");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const AppModal = require("@/components/ui/AppModal").default;
const { ApiRequestError } = require("@/services/http/errors");
const propertiesService = require("@/services/properties/properties-service");
const { MOCK_PROPERTIES } = require("@/services/mocks/fixtures/properties-fixtures");
const PropertyDetailsScreen = require("../../../app/properties/[id]/index").default;

let renderer;

async function render(id) {
  mockSession.params = { id };
  await act(async () => {
    renderer = create(React.createElement(PropertyDetailsScreen));
  });
  await act(async () => {});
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

function openModal() {
  return renderer.root.findAllByType(AppModal).find((modal) => modal.props.visible)?.props;
}

async function pressModal(action) {
  await act(async () => {
    await openModal()[action].onPress();
  });
}

function activeWith(predicate = () => true) {
  return MOCK_PROPERTIES.find((property) => property.status === "active" && predicate(property));
}

function withRecord(overrides) {
  const property = activeWith();
  jest.spyOn(propertiesService, "getProperty").mockResolvedValue({
    property: { ...property, ...overrides },
    etag: '"v1"',
  });
  return property;
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
  jest.clearAllMocks();
});

describe("detalhe da propriedade (SPEC-005, história 3)", () => {
  it("mostra o conteúdo do PROP 05.12 (cenário 1)", async () => {
    const property = activeWith((item) => (item.sectors ?? []).length > 5);
    await render(property.id);
    const shown = texts();

    expect(shown).toContain(property.name);
    expect(shown).toContain("Ativa");
    expect(shown).toContain("Editar propriedade");
    expect(shown).toContain("Veja os dados e a equipe desta propriedade.");
    expect(shown).toContain("Resumo");
    ["Colaboradores", "Cargos", "Setores"].forEach((label) => expect(shown).toContain(label));
    expect(shown).toContain("Dados da propriedade");
    ["Identificação", "Localização", "Contato"].forEach((group) => expect(shown).toContain(group));
    expect(shown).toContain("Setores vinculados");
    const hidden = property.sectors.length - 5;
    expect(shown).toContain(`+${hidden} ${hidden === 1 ? "setor" : "setores"}`);
    expect(shown).toContain("Inativar propriedade");
    // O que o frame não tem sai do detalhe (DEC-049, q2).
    expect(shown).not.toContain("Situação");
    expect(shown).not.toContain("Histórico recente");
    expect(shown).not.toContain("Dados cadastrais e principais contatos.");
  });

  it("telefone e e-mail abrem a ligação e o e-mail (cenário 2)", async () => {
    const openURL = jest.spyOn(Linking, "openURL").mockResolvedValue(true);
    withRecord({ phone: "41999990001", email: "sede@redeandrade.com.br" });
    await render("property-1");

    await act(async () => {
      renderer.root
        .find((node) => node.props.accessibilityLabel === "Ligar para (41) 99999-0001")
        .props.onPress();
    });
    await act(async () => {
      renderer.root
        .find((node) => node.props.accessibilityLabel === "Enviar e-mail para sede@redeandrade.com.br")
        .props.onPress();
    });

    expect(openURL).toHaveBeenCalledWith("tel:41999990001");
    expect(openURL).toHaveBeenCalledWith("mailto:sede@redeandrade.com.br");
  });

  it("sem foto e sem a quantidade de colaboradores, abre sem erro (cenário 3)", async () => {
    withRecord({ photoFileId: undefined, photoUrl: undefined, collaboratorsCount: undefined });
    await render("property-1");
    const shown = texts();

    expect(renderer.root.findAll((node) => node.type === "ExpoImage")).toHaveLength(0);
    // PROP 05.16: o card mostra "—" e o aviso, e o resto da tela funciona.
    expect(shown).toContain("—");
    expect(shown).toContain(
      "A quantidade de colaboradores está indisponível agora. O restante da tela funciona normalmente.",
    );
    expect(shown).toContain("Cargos");
    expect(shown).not.toContain("Não foi possível carregar a propriedade");
  });

  it("\"Inativar\" abre a confirmação do PROP 05.20 (cenário 4; DEC-049, q1)", async () => {
    const property = withRecord({ collaboratorsCount: 0 });
    await render(property.id);

    await pressButton("Inativar");

    expect(openModal().title).toBe(`Inativar ${property.name}?`);
    expect(openModal().primaryAction.label).toBe("Sim, inativar propriedade");
    expect(openModal().secondaryAction.label).toBe("Manter ativa");
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Nenhum colaborador ativo nela",
        "Histórico mantido · dá para reativar depois",
      ]),
    );
  });

  it("o bloqueio mostra as duas quantidades e \"Ver colaboradores\" abre os usuários da propriedade (cenário 5)", async () => {
    const property = activeWith();
    jest.spyOn(propertiesService, "inactivateProperty").mockRejectedValue(
      new ApiRequestError("Bloqueada", {
        status: 409,
        code: "PROPERTY_HAS_LINKED_USERS",
        details: { linkedUsersCount: 3, effects: { pendingInvitationsCount: 2 } },
      }),
    );
    await render(property.id);

    await pressButton("Inativar");
    await pressModal("primaryAction");

    expect(openModal().title).toBe("Não é possível inativar");
    // PROP 05.23.
    expect(openModal().description).toBe(
      `${property.name} ainda tem 3 colaboradores ativos. Transfira ou inative essas pessoas antes.`,
    );
    expect(texts()).toEqual(
      expect.arrayContaining([
        "3 colaboradores para transferir ou inativar",
        "Além disso, 2 convites pendentes serão cancelados na inativação",
      ]),
    );
    expect(openModal().primaryAction.label).toBe("Ver colaboradores");
    expect(openModal().secondaryAction.label).toBe("Entendi");

    await pressModal("primaryAction");

    expect(router.push).toHaveBeenCalledWith({
      pathname: "/users",
      params: { propertyId: property.id },
    });
  });

  it("sem usuários, inativa e mostra a conclusão (cenário 6)", async () => {
    const created = await propertiesService.createProperty(
      {
        name: "Hotel Para Inativar",
        type: "hotel",
        document: "77666555000100",
        zipCode: "80420100",
        stateCode: "PR",
        city: "Curitiba",
        addressLine: "Avenida Central, 120 — Centro",
        managers: [{ id: "manager-ana-prado", primary: true }],
      },
      { roles: ["admin"] },
    );
    await render(created.id);

    await pressButton("Inativar");
    await pressModal("primaryAction");

    // Conclusão do PROP 05.24.
    expect(openModal().title).toBe("Propriedade inativada");
    expect(openModal().description).toBe(
      "Hotel Para Inativar foi inativada e não aparece mais nas listas de propriedades ativas.",
    );
    expect(openModal().primaryAction.label).toBe("Ver propriedades");
    expect(texts()).toContain("Inativa");
    expect(texts()).not.toContain("Inativar propriedade");

    await pressModal("primaryAction");
    expect(router.replace).toHaveBeenCalledWith("/properties");
  });

  it("já inativa recarrega a situação e avisa (cenário 8)", async () => {
    const property = activeWith();
    jest.spyOn(propertiesService, "inactivateProperty").mockRejectedValue(
      new ApiRequestError("Já inativa", { status: 409, code: "PROPERTY_ALREADY_INACTIVE" }),
    );
    const read = jest.spyOn(propertiesService, "getProperty");
    await render(property.id);
    const readsBefore = read.mock.calls.length;

    await pressButton("Inativar");
    await pressModal("primaryAction");

    // PROP 05.25: fecha a confirmação e avisa na tela.
    expect(read.mock.calls.length).toBe(readsBefore + 1);
    expect(openModal()).toBeUndefined();
    expect(texts()).toContain("Esta propriedade já estava inativa. Atualizamos a situação.");
  });

  it("alterada por outra pessoa recarrega e mostra o PROP 05.26 (cenário 8)", async () => {
    jest.spyOn(propertiesService, "inactivateProperty").mockRejectedValue(
      new ApiRequestError("Conflito", { status: 412, code: "PRECONDITION_FAILED" }),
    );
    const read = jest.spyOn(propertiesService, "getProperty");
    await render(activeWith().id);
    const readsBefore = read.mock.calls.length;

    await pressButton("Inativar");
    await pressModal("primaryAction");

    expect(read.mock.calls.length).toBe(readsBefore + 1);
    expect(openModal().title).toBe("A propriedade mudou");
    expect(openModal().primaryAction.label).toBe("Carregar a versão mais nova");
  });

  it("sem resposta do serviço, o PROP 05.28 tenta de novo (cenário 8)", async () => {
    const inactivate = jest
      .spyOn(propertiesService, "inactivateProperty")
      .mockRejectedValue(new ApiRequestError("Indisponível", { status: 503 }));
    await render(activeWith().id);

    await pressButton("Inativar");
    await pressModal("primaryAction");

    expect(openModal().title).toBe("Não foi possível inativar agora");
    await pressModal("primaryAction");
    expect(inactivate).toHaveBeenCalledTimes(2);
  });

  it("propriedade inexistente informa e volta à lista (caso de borda)", async () => {
    await render("property-que-nao-existe");

    expect(texts()).toContain("Propriedade não encontrada");
    expect(texts()).toContain("Ela pode ter sido removida ou o link está errado.");
    await pressButton("Voltar para propriedades");
    expect(router.replace).toHaveBeenCalledWith("/properties");
  });
});
