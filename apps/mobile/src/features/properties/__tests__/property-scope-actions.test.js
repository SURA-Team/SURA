// Ações da propriedade e do setor na propriedade com permissão restrita por
// escopo (SPEC-020, US3 cenários 2 e 3; pesquisa D11): a ação só aparece no
// alcance do vínculo da própria pessoa, e a busca de responsáveis da
// reativação vai com a propriedade (pesquisa D7).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: { id: "user-gerente", roles: ["manager"] }, params: {} };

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
const { act, create } = require("react-test-renderer");
const PropertyManagersSheet = require("../components/PropertyManagersSheet").default;
const permissionsService = require("@/services/permissions/permissions-service");
const propertiesService = require("@/services/properties/properties-service");
const usersService = require("@/services/users/users-service");
const { MOCK_PROPERTIES } = require("@/services/mocks/fixtures/properties-fixtures");
const { sectorRefsOfType } = require("@/services/mocks/property-type-sectors-store");
const PropertyDetailsScreen = require("../../../app/properties/[id]/index").default;
const PropertySectorScreen = require("../../../app/properties/[id]/sectors/[sectorId]/index").default;

const { PERMISSIONS } = permissionsService;
const OWN_PROPERTY = "property-1";
const OTHER_PROPERTY = "property-2";

let renderer;

function grant(...grants) {
  jest.spyOn(permissionsService, "getUserGrants").mockResolvedValue(grants);
}

function ownLink(propertyId = OWN_PROPERTY) {
  jest.spyOn(usersService, "getMyProfile").mockResolvedValue({
    id: "user-gerente",
    officialLink: {
      property: { id: propertyId, name: "Própria" },
      sector: { id: "sector-1", name: "Setor" },
      jobTitle: { id: "jt-1", name: "Gerente" },
    },
  });
}

async function render(Screen, params) {
  mockSession.params = params;
  await act(async () => {
    renderer = create(React.createElement(Screen));
  });
  await act(async () => {});
}

function texts() {
  return renderer.root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function firstSectorOf(propertyId) {
  const property = MOCK_PROPERTIES.find((item) => item.id === propertyId);
  return sectorRefsOfType(property.type)[0].id;
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
});

describe("detalhe da propriedade com escopo", () => {
  it("oferece as ações só na propriedade do próprio vínculo", async () => {
    grant(
      { code: PERMISSIONS.PROPERTIES_READ, scope: "property" },
      { code: PERMISSIONS.PROPERTIES_UPDATE, scope: "property" },
    );
    ownLink();

    await render(PropertyDetailsScreen, { id: OWN_PROPERTY });
    expect(texts()).toContain("Inativar");
    act(() => renderer.unmount());

    await render(PropertyDetailsScreen, { id: OTHER_PROPERTY });
    expect(texts()).not.toContain("Inativar");
  });

  it("sem escopo, oferece as ações em qualquer propriedade", async () => {
    grant({ code: PERMISSIONS.PROPERTIES_READ }, { code: PERMISSIONS.PROPERTIES_UPDATE });
    const profile = jest.spyOn(usersService, "getMyProfile");

    await render(PropertyDetailsScreen, { id: OTHER_PROPERTY });

    expect(texts()).toContain("Inativar");
    expect(profile).not.toHaveBeenCalled();
  });

  it("sem conseguir ler o próprio vínculo, a ação com escopo não aparece", async () => {
    grant(
      { code: PERMISSIONS.PROPERTIES_READ, scope: "property" },
      { code: PERMISSIONS.PROPERTIES_UPDATE, scope: "property" },
    );
    jest.spyOn(usersService, "getMyProfile").mockRejectedValue(new Error("indisponível"));

    await render(PropertyDetailsScreen, { id: OWN_PROPERTY });

    expect(texts()).not.toContain("Inativar");
  });

  it("sem permissão de editar, \"Inativar\" não é oferecido (SPEC-005, história 3, cenário 7)", async () => {
    grant({ code: PERMISSIONS.PROPERTIES_READ });

    await render(PropertyDetailsScreen, { id: OTHER_PROPERTY });

    expect(texts()).not.toContain("Inativar");
    expect(texts()).not.toContain("Inativar propriedade");
    expect(texts()).not.toContain("Editar propriedade");
  });

  it("a recusa 403 da inativação mostra o aviso do PROP 05.27 (SPEC-005, história 3, cenário 7)", async () => {
    const { ApiRequestError } = require("@/services/http/errors");
    const AppModal = require("@/components/ui/AppModal").default;
    grant({ code: PERMISSIONS.PROPERTIES_READ }, { code: PERMISSIONS.PROPERTIES_UPDATE });
    // A consulta prévia passa; a ação é que o servidor recusa com 403.
    jest.spyOn(propertiesService, "getPropertyInactivationImpact").mockResolvedValue({
      blocked: false,
      code: null,
      details: { linkedUsersCount: 0, effects: { pendingInvitationsCount: 0 } },
    });
    jest
      .spyOn(propertiesService, "inactivateProperty")
      .mockRejectedValue(new ApiRequestError("Sem permissão", { status: 403, code: "FORBIDDEN" }));

    await render(PropertyDetailsScreen, { id: OTHER_PROPERTY });
    await act(async () => {
      await renderer.root
        .find((node) => node.props.label === "Inativar" && typeof node.props.onPress === "function")
        .props.onPress();
    });
    const confirm = renderer.root.findAllByType(AppModal).find((modal) => modal.props.visible);
    await act(async () => {
      await confirm.props.primaryAction.onPress();
    });
    const shown = renderer.root.findAllByType(AppModal).find((modal) => modal.props.visible);

    expect(shown.props.title).toBe("Sem permissão para esta ação");
    expect(shown.props.description).toBe(
      "Você não tem permissão para inativar propriedades. Fale com o administrador do SURA.",
    );
  });

  it("na reativação, busca os responsáveis com a propriedade", async () => {
    grant({ code: PERMISSIONS.PROPERTIES_READ }, { code: PERMISSIONS.PROPERTIES_UPDATE });
    const search = jest.spyOn(propertiesService, "listPropertyManagers");

    await render(PropertyDetailsScreen, { id: "property-6" });
    const reactivate = renderer.root.find(
      (node) => node.props.label === "Reativar" && typeof node.props.onPress === "function",
    );
    await act(async () => {
      await reactivate.props.onPress();
    });
    const add = renderer.root.find(
      (node) => node.props.label === "Adicionar responsável" && typeof node.props.onPress === "function",
    );
    await act(async () => {
      add.props.onPress();
    });
    const field = renderer.root.findAllByType(PropertyManagersSheet)[0];
    await act(async () => {
      await field.props.onSearch("ana");
    });

    expect(search).toHaveBeenCalledWith({ query: "ana", propertyId: "property-6" });
  });
});

describe("setor na propriedade com escopo", () => {
  it("\"Editar\" dos responsáveis do setor só aparece no alcance (ADR-036)", async () => {
    grant(
      { code: PERMISSIONS.PROPERTIES_READ, scope: "property" },
      { code: PERMISSIONS.PROPERTY_SECTOR_MANAGERS_UPDATE, scope: "property" },
    );
    ownLink();

    await render(PropertySectorScreen, { id: OWN_PROPERTY, sectorId: firstSectorOf(OWN_PROPERTY) });
    expect(texts()).toContain("Editar");
    act(() => renderer.unmount());

    await render(PropertySectorScreen, {
      id: OTHER_PROPERTY,
      sectorId: firstSectorOf(OTHER_PROPERTY),
    });
    expect(texts()).not.toContain("Editar");
  });

  it("sem os responsáveis do setor, \"Editar\" não aparece, nem \"Inativar\" (SPEC-009, SC-005)", async () => {
    grant({ code: PERMISSIONS.PROPERTIES_READ }, { code: PERMISSIONS.SECTORS_UPDATE });

    await render(PropertySectorScreen, { id: OWN_PROPERTY, sectorId: firstSectorOf(OWN_PROPERTY) });

    expect(texts()).toContain("Detalhes do setor");
    expect(texts()).not.toContain("Inativar");
    expect(texts()).not.toContain("Editar");
  });
});
