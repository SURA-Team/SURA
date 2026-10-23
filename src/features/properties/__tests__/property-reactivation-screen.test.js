// Reativação de propriedade no detalhe (TASK-ORG-024; seção 5.8 da
// especificação de UX/UI e 4.6 das Mensagens): "Reativar" só na propriedade
// inativa e para quem tem `structures.properties.update`, com o responsável
// escolhido no próprio pop-up. As propriedades não têm `reset` no mock, então
// cada teste que reativa usa uma propriedade inativa diferente.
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
const { act, create } = require("react-test-renderer");
const AppModal = require("@/components/ui/AppModal").default;
const AutocompleteField = require("@/components/ui/AutocompleteField").default;
const propertiesService = require("@/services/properties/properties-service");
const { MOCK_PROPERTY_MANAGERS } = require("@/services/mocks/fixtures/property-form-fixtures");
const PropertyDetailsScreen = require("../../../app/properties/[id]/index").default;

let renderer;

async function render({ roles = ["admin"], id }) {
  mockSession.user = { roles };
  mockSession.params = { id };
  await act(async () => {
    renderer = create(React.createElement(PropertyDetailsScreen));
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

function activationDialog() {
  return renderer.root.find(
    (node) => node.type === AppModal && node.props.title === "Reativar propriedade?",
  );
}

function openDialogTitle() {
  return renderer.root
    .findAllByType(AppModal)
    .filter((modal) => modal.props.visible)
    .map((modal) => modal.props.title);
}

function confirmButton() {
  return activationDialog().find(
    (node) => node.props.label === "Reativar" && typeof node.props.onPress === "function",
  );
}

async function confirm() {
  await act(async () => {
    await confirmButton().props.onPress();
  });
}

async function chooseManager(manager) {
  await act(async () => {
    activationDialog().findByType(AutocompleteField).props.onSelect(manager);
  });
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
});

describe("reativação de propriedade", () => {
  const manager = MOCK_PROPERTY_MANAGERS[0];

  it("oferece \"Reativar\" só na propriedade inativa e só com `structures.properties.update`", async () => {
    await render({ id: "property-1" });
    expect(texts()).toContain("Inativar");
    expect(texts()).not.toContain("Reativar");
    act(() => renderer.unmount());

    await render({ roles: ["manager"], id: "property-6" });
    expect(texts()).not.toContain("Reativar");
    act(() => renderer.unmount());

    await render({ id: "property-6" });
    expect(texts()).toContain("Reativar");
    expect(texts()).not.toContain("Inativar");
  });

  it("pede o responsável antes de habilitar \"Reativar\"", async () => {
    await render({ id: "property-6" });
    await pressButton("Reativar");

    expect(activationDialog().props.visible).toBe(true);
    expect(texts()).toContain("Responsável");
    expect(confirmButton().props.disabled).toBe(true);

    await chooseManager(manager);

    expect(confirmButton().props.disabled).toBe(false);
  });

  it("reativa com o responsável escolhido", async () => {
    await render({ id: "property-17" });
    await pressButton("Reativar");
    await chooseManager(manager);
    await confirm();

    expect(
      renderer.root.findAll((node) => node.type === AppModal && node.props.visible),
    ).toHaveLength(0);
    expect(texts()).toContain("Propriedade reativada.");
    expect(texts()).toContain("Inativar");
  });

  it("destaca o campo quando o responsável é recusado", async () => {
    await render({ id: "property-25" });
    await pressButton("Reativar");
    await chooseManager({ id: "user-inexistente", name: "Pessoa Inexistente" });
    await confirm();

    expect(activationDialog().props.visible).toBe(true);
    expect(activationDialog().findByType(AutocompleteField).props.error).toBe(
      "Escolha um responsável válido para a propriedade.",
    );
  });

  it("mostra \"Propriedade não está inativa\" quando outra pessoa reativou antes", async () => {
    jest.spyOn(propertiesService, "activateProperty").mockRejectedValue(
      Object.assign(new Error("Não inativa"), { status: 409, code: "PROPERTY_NOT_INACTIVE" }),
    );
    await render({ id: "property-6" });
    await pressButton("Reativar");
    await chooseManager(manager);
    await confirm();

    expect(openDialogTitle()).toEqual(["Propriedade não está inativa"]);
  });

  it("mostra \"Sem permissão para esta ação\" quando o servidor recusa", async () => {
    jest.spyOn(propertiesService, "activateProperty").mockRejectedValue(
      Object.assign(new Error("Proibido"), { status: 403, code: "FORBIDDEN" }),
    );
    await render({ id: "property-6" });
    await pressButton("Reativar");
    await chooseManager(manager);
    await confirm();

    expect(openDialogTitle()).toEqual(["Sem permissão para esta ação"]);
  });

  it("mantém o pop-up aberto, com o aviso, quando o serviço falha", async () => {
    jest.spyOn(propertiesService, "activateProperty").mockRejectedValue(
      Object.assign(new Error("Indisponível"), { status: 503, code: "SERVICE_UNAVAILABLE" }),
    );
    await render({ id: "property-6" });
    await pressButton("Reativar");
    await chooseManager(manager);
    await confirm();

    expect(activationDialog().props.visible).toBe(true);
    expect(texts()).toContain("Não foi possível salvar. Tente novamente.");
  });
});
