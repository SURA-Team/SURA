// Reativação de propriedade no detalhe (TASK-ORG-024; seção 5.8 da
// especificação de UX/UI e 4.6 das Mensagens): "Reativar" só na propriedade
// inativa e para quem tem `structures.properties.update`, com os responsáveis
// escolhidos no próprio pop-up. Desde a SPEC-013 (história 3; T037 e T076), o
// pop-up aceita um ou mais responsáveis, com um principal, nos frames PROP
// 13.18 a 13.23.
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
const Button = require("@/components/ui/Button").default;
const PropertyManagersList = require("../components/PropertyManagersList").default;
const PropertyManagersSheet = require("../components/PropertyManagersSheet").default;
const { sortManagersForDisplay } = require("../property-presentation");
const PropertyManagersField = require("@/features/properties/components/PropertyManagersField").default;
const propertiesService = require("@/services/properties/properties-service");
const { resetPropertiesMock } = require("@/services/properties/properties-service.mock");
const { MOCK_MANAGER_CASES } = require("@/services/mocks/fixtures/properties-fixtures");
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
    (node) =>
      node.type === AppModal && /^Reativar .+\?$/.test(node.props.title ?? "") && node.props.children,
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

/** "Adicionar responsável" abre a folha, que confirma a pessoa (PROP 13.02). */
async function chooseManager(manager) {
  const add = activationDialog().find(
    (node) => node.type === Button && node.props.label === "Adicionar responsável",
  );
  await act(async () => {
    add.props.onPress();
  });
  await act(async () => {
    activationDialog().findByType(PropertyManagersSheet).props.onConfirm([manager]);
  });
}

async function addAnotherManager(manager) {
  await chooseManager(manager);
}

function managersField() {
  return activationDialog().findByType(PropertyManagersField);
}

/**
 * Linhas da lista de responsáveis (`PropertyManagersList`, PROP 13.03 e 13.07),
 * na ordem da tela: nome, se é o principal e as ações "x" e "Tornar principal".
 */
function managerRowsIn(root) {
  return root.findAllByType(PropertyManagersList).flatMap((list) => {
    const { managers, onSetPrimary, onRemove } = list.props;
    const ordered = onSetPrimary || onRemove ? managers : sortManagersForDisplay(managers);

    return ordered.map((manager) => ({
      name: manager.name || "Responsável",
      badge: manager.primary,
      action: onRemove ? { onPress: () => onRemove(manager.id) } : undefined,
      secondaryAction:
        !manager.primary && onSetPrimary ? { onPress: () => onSetPrimary(manager.id) } : undefined,
    }));
  });
}

function rowsInDialog() {
  return managerRowsIn(activationDialog());
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  resetPropertiesMock();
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

  it("abre com o nome da propriedade e os textos do PROP 13.18", async () => {
    await render({ id: "property-6" });
    const { property } = await propertiesService.getProperty("property-6");
    await pressButton("Reativar");

    expect(activationDialog().props.visible).toBe(true);
    expect(activationDialog().props.title).toBe(`Reativar ${property.name}?`);
    expect(activationDialog().props.description).toBe(
      "A propriedade volta às listas. Escolha quem será responsável por ela.",
    );
    expect(texts()).toContain("Responsáveis");
    expect(texts()).toContain("Escolha uma ou mais pessoas; uma delas será a principal.");
    expect(confirmButton().props.disabled).toBeFalsy();
  });

  it("sem ninguém escolhido, mostra o erro do PROP 13.20 e não envia", async () => {
    const activate = jest.spyOn(propertiesService, "activateProperty");
    await render({ id: "property-6" });
    await pressButton("Reativar");
    await confirm();

    expect(activate).not.toHaveBeenCalled();
    expect(activationDialog().props.visible).toBe(true);
    expect(texts()).toContain("Escolha pelo menos um responsável para reativar.");

    await chooseManager(manager);

    expect(texts()).not.toContain("Escolha pelo menos um responsável para reativar.");
  });

  it("durante o envio, o pop-up continua à vista com \"Reativando…\" (PROP 13.21)", async () => {
    let finish;
    jest
      .spyOn(propertiesService, "activateProperty")
      .mockImplementation(() => new Promise((resolve, reject) => { finish = { resolve, reject }; }));
    await render({ id: "property-6" });
    await pressButton("Reativar");
    await chooseManager(manager);

    let pending;
    await act(async () => {
      pending = confirmButton().props.onPress();
    });

    const running = activationDialog().find(
      (node) => node.type === Button && node.props.loadingLabel === "Reativando…",
    );
    expect(running.props.loading).toBe(true);
    expect(
      activationDialog().find((node) => node.type === Button && node.props.label === "Cancelar").props
        .disabled,
    ).toBe(true);

    await act(async () => {
      finish.reject(Object.assign(new Error("indisponível"), { status: 503, code: "SERVICE_UNAVAILABLE" }));
      await pending;
    });

    expect(texts()).toContain("Não foi possível salvar. Tente novamente.");
    expect(confirmButton().props.disabled).toBeFalsy();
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

  it("reativa com dois responsáveis, o primeiro como principal (SPEC-013, cenário 3.1)", async () => {
    const activate = jest.spyOn(propertiesService, "activateProperty");
    const other = MOCK_PROPERTY_MANAGERS[1];
    await render({ id: MOCK_MANAGER_CASES.PI });
    await pressButton("Reativar");
    await chooseManager(manager);
    await addAnotherManager(other);

    expect(rowsInDialog().map((props) => props.name)).toEqual([manager.name, other.name]);
    expect(confirmButton().props.disabled).toBe(false);

    await confirm();

    expect(activate.mock.calls[0][1]).toEqual({
      managers: [
        { id: manager.id, primary: true },
        { id: other.id, primary: false },
      ],
    });
    expect(texts()).toContain("Propriedade reativada.");
    expect(
      managerRowsIn(renderer.root).map((props) => [props.name, Boolean(props.badge)]),
    ).toEqual([
      [manager.name, true],
      [other.name, false],
    ]);
  });

  it("marca outro como principal antes de reativar (SPEC-013, RN-ORG-37)", async () => {
    const activate = jest.spyOn(propertiesService, "activateProperty");
    const other = MOCK_PROPERTY_MANAGERS[1];
    await render({ id: "property-30" });
    await pressButton("Reativar");
    await chooseManager(manager);
    await addAnotherManager(other);
    await act(async () => {
      rowsInDialog()
        .find((props) => props.name === other.name)
        .secondaryAction.onPress();
    });
    await confirm();

    expect(activate.mock.calls[0][1].managers).toEqual([
      { id: manager.id, primary: false },
      { id: other.id, primary: true },
    ]);
  });

  it("destaca a lista quando o responsável é recusado (SPEC-013, cenário 3.2)", async () => {
    await render({ id: "property-25" });
    await pressButton("Reativar");
    await chooseManager({ id: MOCK_MANAGER_CASES.NC, name: "Pessoa Não Candidata" });
    await confirm();

    expect(activationDialog().props.visible).toBe(true);
    expect(managersField().props.error).toBe("Escolha um responsável válido para a propriedade.");
    expect(texts()).toContain("Escolha um responsável válido para a propriedade.");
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
