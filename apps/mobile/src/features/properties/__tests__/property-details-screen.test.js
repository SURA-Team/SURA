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
const { Linking, StyleSheet } = require("react-native");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const AppModal = require("@/components/ui/AppModal").default;
const StatusBadge = require("@/components/ui/StatusBadge").default;
const PropertyDetails = require("../components/PropertyDetails").default;
const { ApiRequestError } = require("@/services/http/errors");
const historyService = require("@/services/history/history-service");
const permissionsService = require("@/services/permissions/permissions-service");
const propertiesService = require("@/services/properties/properties-service");
const usersService = require("@/services/users/users-service");
const { MOCK_PROPERTIES } = require("@/services/mocks/fixtures/properties-fixtures");
const { colors } = require("@/theme");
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

/** Estilo achatado do primeiro texto com esse conteúdo. */
function textStyle(content) {
  return StyleSheet.flatten(
    renderer.root.findAll((node) => node.props.children === content && node.props.style)[0].props
      .style,
  );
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

// Resposta da consulta prévia da inativação (PROP 10.01 a 10.03; SPEC-010, D16).
function impactIs({ blocked = false, linkedUsersCount = 0, pendingInvitationsCount = 0 } = {}) {
  return jest.spyOn(propertiesService, "getPropertyInactivationImpact").mockResolvedValue({
    blocked,
    code: blocked ? "PROPERTY_HAS_LINKED_USERS" : null,
    details: { linkedUsersCount, effects: { pendingInvitationsCount } },
  });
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
    expect(shown).not.toContain("Dados cadastrais e principais contatos.");
  });

  it("\"Voltar\" em 16 com a seta escura e a frase de apoio cinza, como no PROP 05.12 (AJUSTE-024)", async () => {
    withRecord({});
    await render("property-1");

    expect(textStyle("Voltar")).toMatchObject({ fontSize: 16, color: colors.brand.deep });
    const arrow = renderer.root.findAll((node) => node.props.name === "arrow-left")[0];
    expect(arrow.props.color).toBe(colors.brand.deep);
    expect(textStyle("Veja os dados e a equipe desta propriedade.").color).toBe(
      colors.palette.grey[500],
    );
    expect(
      renderer.root.findAll((node) => node.props.accessibilityLabel === "Voltar para propriedades"),
    ).not.toHaveLength(0);
  });

  it("a foto fica a 4 da borda de cima, e o nome, o tipo e o selo, 16 para dentro dela (PROP 05.12; AJUSTE-034)", async () => {
    withRecord({ photoFileId: undefined, photoUrl: undefined });
    await render("property-1");

    const details = renderer.root.findByType(PropertyDetails);
    const [headerCard] = details.findAll(
      (node) => node.type === "View" && StyleSheet.flatten(node.props.style)?.borderRadius === 16,
    );
    const [photo, identification] = headerCard.children.map((node) =>
      StyleSheet.flatten(node.props.style),
    );

    expect(StyleSheet.flatten(headerCard.props.style)).toMatchObject({ padding: 16, paddingVertical: 4 });
    expect(photo.height).toBe(140);
    expect(identification).toMatchObject({ padding: 16, gap: 8 });
  });

  it("o verde de \"Ativa\" é o do frame (PROP 05.12; AJUSTE-034)", async () => {
    withRecord({});
    await render("property-1");

    expect(renderer.root.findByType(StatusBadge).props).toMatchObject({
      background: "#E7F5EC",
      color: "#1F6B3D",
      label: "Ativa",
    });
  });

  it("em \"Dados da propriedade\", 12 entre o título de cada grupo e as linhas (PROP 05.12; AJUSTE-034)", async () => {
    withRecord({});
    await render("property-1");

    ["Identificação", "Localização", "Contato"].forEach((title) => {
      const heading = renderer.root.find(
        (node) => node.type === "Text" && node.props.children === title,
      );
      let group = heading.parent;
      while (group.type !== "View") group = group.parent;

      expect(StyleSheet.flatten(group.props.style).gap).toBe(12);
      // As linhas ficam juntas num bloco só, com 8 entre elas.
      expect(StyleSheet.flatten(group.children.at(-1).props.style).gap).toBe(8);
      expect(StyleSheet.flatten(heading.props.style).lineHeight).toBe(19);
    });
    expect(textStyle("CNPJ").lineHeight).toBe(19);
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

  it("\"Inativar\" consulta antes e abre a confirmação com os convites a cancelar (cenário 4.1; PROP 10.01)", async () => {
    const property = withRecord({ collaboratorsCount: 0 });
    const impact = impactIs({ pendingInvitationsCount: 3 });
    await render(property.id);

    await pressButton("Inativar");

    expect(impact).toHaveBeenCalledWith(property.id, expect.anything());
    expect(openModal().title).toBe(`Inativar ${property.name}?`);
    expect(openModal().primaryAction.label).toBe("Sim, inativar propriedade");
    expect(openModal().secondaryAction.label).toBe("Manter ativa");
    expect(texts()).toEqual(
      expect.arrayContaining([
        "3 convites pendentes serão cancelados.",
        "Histórico mantido · dá para reativar depois.",
      ]),
    );
    expect(texts().join(" ")).not.toMatch(/avisad/i);
  });

  it("sem convites, a linha dos convites não aparece (cenário 4.1; PROP 10.02)", async () => {
    const property = withRecord({});
    impactIs({ pendingInvitationsCount: 0 });
    await render(property.id);

    await pressButton("Inativar");

    expect(texts()).toContain("Histórico mantido · dá para reativar depois.");
    expect(texts().join(" ")).not.toMatch(/convite/i);
  });

  it("consulta com `blocked` abre o bloqueio sem a confirmação, com os usuários em \"O que impede\" e os convites à parte (cenário 4.2; PROP 10.03)", async () => {
    const property = activeWith();
    impactIs({ blocked: true, linkedUsersCount: 120, pendingInvitationsCount: 3 });
    const inactivate = jest.spyOn(propertiesService, "inactivateProperty");
    await render(property.id);

    await pressButton("Inativar");

    expect(openModal().title).toBe("Não é possível inativar");
    expect(openModal().description).toBe(
      `A ${property.name} ainda tem pessoas ativas. Transfira ou inative essas pessoas antes.`,
    );
    expect(texts()).toEqual(
      expect.arrayContaining([
        "O que impede",
        "120 pessoas ativas",
        "Ao inativar, também",
        "3 convites pendentes seriam cancelados. Eles não impedem.",
      ]),
    );
    expect(openModal().primaryAction.label).toBe("Ver colaboradores");
    expect(openModal().secondaryAction.label).toBe("Entendi");
    expect(inactivate).not.toHaveBeenCalled();
    // Rótulo e linhas das caixas em 13 (AJUSTE-024).
    ["O que impede", "120 pessoas ativas", "Ao inativar, também"].forEach((text) =>
      expect(textStyle(text)).toMatchObject({ fontSize: 13, lineHeight: 19 }),
    );

    await pressModal("primaryAction");

    // Os colaboradores vinculados, para transferi-los (SPEC-018; DEC-075 q6).
    expect(router.push).toHaveBeenCalledWith(`/properties/${property.id}/collaborators`);
  });

  it("o 409 da ação, com a consulta livre, abre o mesmo bloqueio (cenário 5)", async () => {
    const property = activeWith();
    impactIs();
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
    expect(texts()).toEqual(
      expect.arrayContaining(["3 pessoas ativas", "2 convites pendentes seriam cancelados. Eles não impedem."]),
    );
  });

  it("falha da consulta prévia: a confirmação não abre, e \"Tentar novamente\" repete a consulta (cenário 4.9)", async () => {
    const impact = jest
      .spyOn(propertiesService, "getPropertyInactivationImpact")
      .mockRejectedValueOnce(new ApiRequestError("Indisponível", { status: 503 }))
      .mockResolvedValue({
        blocked: false,
        code: null,
        details: { linkedUsersCount: 0, effects: { pendingInvitationsCount: 1 } },
      });
    await render(activeWith().id);

    await pressButton("Inativar");

    expect(openModal().title).toBe("Não foi possível inativar agora");
    expect(openModal().description).toBe(
      "O sistema não respondeu. Nada foi alterado e nenhum convite foi cancelado.",
    );
    expect(openModal().secondaryAction.label).toBe("Fechar");

    await pressModal("primaryAction");

    expect(impact).toHaveBeenCalledTimes(2);
    expect(openModal().primaryAction.label).toBe("Sim, inativar propriedade");
    expect(texts()).toContain("1 convite pendente será cancelado.");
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
    impactIs();
    await render(created.id);

    await pressButton("Inativar");
    await pressModal("primaryAction");

    // Conclusão do PROP 05.24, sem convites cancelados.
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

  it("com convites cancelados, avisa a quantidade no aviso flutuante e na tela (cenário 4.7; PROP 10.04)", async () => {
    const property = activeWith();
    impactIs({ pendingInvitationsCount: 3 });
    jest.spyOn(propertiesService, "inactivateProperty").mockResolvedValue({
      property: { ...property, status: "inactive" },
      etag: '"v2"',
      effects: { cancelledInvitationsCount: 3 },
    });
    await render(property.id);

    await pressButton("Inativar");
    await pressModal("primaryAction");

    expect(openModal()).toBeUndefined();
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Propriedade inativada. 3 convites pendentes foram cancelados.",
        "Os detalhes já mostram a nova situação.",
      ]),
    );
  });

  it("com um convite cancelado, usa o singular; com zero, vale a conclusão do PROP 05.24 (cenário 4.7)", async () => {
    const property = activeWith();
    impactIs();
    const inactivate = jest.spyOn(propertiesService, "inactivateProperty").mockResolvedValue({
      property: { ...property, status: "inactive" },
      etag: '"v2"',
      effects: { cancelledInvitationsCount: 1 },
    });
    await render(property.id);

    await pressButton("Inativar");
    await pressModal("primaryAction");
    expect(texts()).toContain("Propriedade inativada. 1 convite pendente foi cancelado.");

    act(() => renderer.unmount());
    inactivate.mockResolvedValue({
      property: { ...property, status: "inactive" },
      etag: '"v3"',
      effects: { cancelledInvitationsCount: 0 },
    });
    await render(property.id);
    await pressButton("Inativar");
    await pressModal("primaryAction");

    expect(openModal().title).toBe("Propriedade inativada");
  });

  it("já inativa recarrega a situação e avisa (cenário 8)", async () => {
    const property = activeWith();
    impactIs();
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
    impactIs();
    const read = jest.spyOn(propertiesService, "getProperty");
    await render(activeWith().id);
    const readsBefore = read.mock.calls.length;

    await pressButton("Inativar");
    await pressModal("primaryAction");

    expect(read.mock.calls.length).toBe(readsBefore + 1);
    expect(openModal().title).toBe("A propriedade mudou");
    expect(openModal().primaryAction.label).toBe("Carregar a versão mais nova");
  });

  it("sem resposta do serviço na ação, o PROP 10.05 tenta de novo (cenário 4.8)", async () => {
    impactIs();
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

describe("\"Histórico recente\" no detalhe (SPEC-012, história 3)", () => {
  const { PERMISSIONS } = permissionsService;
  const FAILURE = "Não foi possível carregar o histórico recente.";

  function grant(...grants) {
    jest.spyOn(permissionsService, "getUserGrants").mockResolvedValue(grants);
  }

  function ownLink(propertyId) {
    jest.spyOn(usersService, "getMyProfile").mockResolvedValue({
      id: "user-1",
      officialLink: {
        property: { id: propertyId, name: "Própria" },
        sector: { id: "sector-1", name: "Setor" },
        jobTitle: { id: "jt-1", name: "Gerente" },
      },
    });
  }

  it("mostra os 5 itens de `history`, sem outra consulta (cenário 3.1; HIST 12.01)", async () => {
    const getProperty = jest.spyOn(propertiesService, "getProperty");
    const listHistory = jest.spyOn(historyService, "listPropertyHistory");
    const property = activeWith();
    await render(property.id);

    expect(texts()).toContain("Histórico recente");
    expect(texts()).toContain("Últimas mudanças.");
    const { property: loaded } = await getProperty.mock.results[0].value;
    expect(loaded.history).toHaveLength(5);
    loaded.history.forEach(({ actor }) => {
      const name = actor?.name ?? "Nome indisponível no momento";
      expect(texts().some((text) => text.startsWith(`${name} · `))).toBe(true);
    });
    expect(getProperty).toHaveBeenCalledTimes(1);
    expect(listHistory).not.toHaveBeenCalled();
  });

  it("o histórico completo abre em 1 toque, com o nome da propriedade (SC-002)", async () => {
    const property = activeWith();
    await render(property.id);
    await pressButton("Ver histórico completo");

    expect(router.push).toHaveBeenCalledTimes(1);
    expect(router.push).toHaveBeenCalledWith({
      pathname: "/properties/[id]/history",
      params: { id: property.id, name: property.name },
    });
  });

  it("sem a permissão, o bloco não aparece, nada o substitui e nada é consultado (cenário 3.2; HIST 12.07)", async () => {
    const getProperty = jest.spyOn(propertiesService, "getProperty");
    const listHistory = jest.spyOn(historyService, "listPropertyHistory");
    grant({ code: PERMISSIONS.PROPERTIES_READ }, { code: PERMISSIONS.PROPERTIES_UPDATE });
    await render(activeWith().id);

    const shown = texts().join(" ");
    expect(shown).toContain("Dados da propriedade");
    expect(shown).not.toContain("Histórico recente");
    expect(shown).not.toContain("Últimas mudanças.");
    expect(shown).not.toContain("histórico recente");
    expect(getProperty).toHaveBeenCalledTimes(1);
    expect(listHistory).not.toHaveBeenCalled();
  });

  it("com a permissão só da própria propriedade, o bloco só aparece nela (cenário 3.2)", async () => {
    grant(
      { code: PERMISSIONS.PROPERTIES_READ },
      { code: PERMISSIONS.HISTORY_READ, scope: "property" },
    );
    ownLink("property-1");

    await render("property-1");
    expect(texts()).toContain("Histórico recente");
    act(() => renderer.unmount());

    await render("property-2");
    expect(texts()).not.toContain("Histórico recente");
  });

  it("com a permissão e o campo ausente, mostra o erro, e a nova tentativa recarrega o detalhe (HIST 12.06)", async () => {
    withRecord({ history: undefined });
    await render("property-1");
    const readsBefore = propertiesService.getProperty.mock.calls.length;

    expect(texts()).toContain(FAILURE);
    expect(texts()).not.toContain("Ver histórico completo");

    let finish;
    propertiesService.getProperty.mockImplementationOnce(
      () => new Promise((resolve) => { finish = resolve; }),
    );
    const retry = () =>
      renderer.root.find(
        (node) =>
          typeof node.props.onPress === "function" &&
          node.findAll((child) => child.props.children === "Tentar novamente").length > 0 &&
          node.props.accessibilityRole === "button",
      );
    await act(async () => {
      retry().props.onPress();
    });

    expect(propertiesService.getProperty).toHaveBeenCalledTimes(readsBefore + 1);
    expect(texts()).not.toContain(FAILURE);
    expect(
      renderer.root.findAll(
        (node) => node.props.accessibilityLabel === "Carregando o histórico recente",
      ).length,
    ).toBeGreaterThan(0);

    await act(async () => {
      finish({ property: { ...activeWith(), history: [] }, etag: '"v2"' });
    });
    expect(texts()).toContain("Nenhuma alteração registrada ainda.");
  });

  it("a nova tentativa que falha volta ao erro, sem perder o detalhe", async () => {
    const property = withRecord({ history: undefined });
    await render("property-1");
    propertiesService.getProperty.mockRejectedValueOnce(
      new ApiRequestError("indisponível", { status: 503, code: "SERVICE_UNAVAILABLE" }),
    );
    await act(async () => {
      renderer.root
        .find((node) => node.props.accessibilityRole === "button" && typeof node.props.onPress === "function" &&
          node.findAll((child) => child.props.children === "Tentar novamente").length > 0)
        .props.onPress();
    });

    expect(texts()).toContain(FAILURE);
    expect(texts()).toContain(property.name);
  });

  it("depois de inativar, o detalhe é recarregado, porque a resposta não traz `history` (D10)", async () => {
    const property = withRecord({ history: [] });
    jest.spyOn(propertiesService, "inactivateProperty").mockResolvedValue({
      property: { ...property, status: "inactive", managers: [] },
      etag: '"v2"',
    });
    impactIs();
    await render(property.id);
    const readsBefore = propertiesService.getProperty.mock.calls.length;
    await pressButton("Inativar");
    await pressModal("primaryAction");
    await act(async () => {});

    expect(propertiesService.getProperty).toHaveBeenCalledTimes(readsBefore + 1);
    expect(texts()).not.toContain(FAILURE);
    expect(texts()).toContain("Nenhuma alteração registrada ainda.");
  });
});
