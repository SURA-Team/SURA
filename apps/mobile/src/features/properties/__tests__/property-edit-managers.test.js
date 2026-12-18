// Edição dos responsáveis da propriedade (SPEC-013, história 2; T030), sobre o
// mock de cliente: trocar o principal mantendo o anterior como adicional numa só
// edição (SC-004), "Adicionar responsável" desativado com 5 (cenário 2.7), a
// edição não oferecida sem permissão (cenário 2.6), o conflito de edição
// (cenário 2.5) e a recusa sem principal (cenário 2.3). A seção segue os frames
// PROP 13.11 a 13.17 e 13.30 da página SPEC 013 do Figma (T074).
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
const AppModal = require("@/components/ui/AppModal").default;
const Button = require("@/components/ui/Button").default;
const PropertyManagersList = require("../components/PropertyManagersList").default;
const PropertyManagersSheet = require("../components/PropertyManagersSheet").default;
const { sortManagersForDisplay } = require("../property-presentation");
const { ApiRequestError } = require("@/services/http/errors");
const { MOCK_MANAGER_CASES } = require("@/services/mocks/fixtures/properties-fixtures");
const { MOCK_PROPERTY_MANAGERS } = require("@/services/mocks/fixtures/property-form-fixtures");
const { colors } = require("@/theme");
const propertiesService = require("@/services/properties/properties-service");
const { resetPropertiesMock } = require("@/services/properties/properties-service.mock");
const EditPropertyScreen = require("../../../app/properties/[id]/edit").default;
const PropertyDetailsScreen = require("../../../app/properties/[id]/index").default;

let renderer;

async function render(Screen, { roles = ["admin"], id }) {
  mockSession.user = { roles };
  mockSession.params = { id };
  await act(async () => {
    renderer = create(React.createElement(Screen));
  });
}

function texts() {
  return renderer.root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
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

function rows() {
  return managerRowsIn(renderer.root);
}

function row(name) {
  return rows().find((props) => props.name === name);
}

function primaryNames() {
  return rows()
    .filter((props) => Boolean(props.badge))
    .map((props) => props.name);
}

function button(label) {
  return renderer.root.find((node) => node.type === Button && node.props.label === label);
}

function hasButton(label) {
  return renderer.root.findAll((node) => node.type === Button && node.props.label === label).length > 0;
}

async function press(action) {
  await act(async () => {
    await action.onPress();
  });
}

async function openContactSection() {
  const select = renderer.root.find(
    (node) => node.props.label === "O que editar" && typeof node.props.onChange === "function",
  );
  await act(async () => {
    select.props.onChange("contact");
  });
}

function openDialogTitles() {
  return renderer.root
    .findAllByType(AppModal)
    .filter((modal) => modal.props.visible)
    .map((modal) => modal.props.title);
}

/** Confirma "Sim, trocar principal" no pop-up da troca (PROP 13.14). */
async function confirmPrimaryChange() {
  const modal = renderer.root
    .findAllByType(AppModal)
    .find((node) => node.props.visible && String(node.props.title).startsWith("Tornar "));
  await act(async () => {
    modal.props.primaryAction.onPress();
  });
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  resetPropertiesMock();
  jest.restoreAllMocks();
});

describe("edição dos responsáveis (SPEC-013, história 2)", () => {
  it("troca o principal e mantém o anterior como adicional numa só edição (SC-004, cenário 2.2)", async () => {
    const update = jest.spyOn(propertiesService, "updateProperty");
    await render(EditPropertyScreen, { id: MOCK_MANAGER_CASES.P2 });
    await openContactSection();

    expect(rows().map((props) => props.name)).toEqual(["Carla Meneses", "Eduarda Nogueira"]);
    expect(primaryNames()).toEqual(["Carla Meneses"]);

    await press(row("Eduarda Nogueira").secondaryAction);
    await confirmPrimaryChange();
    await press(button("Salvar alterações").props);

    expect(update).toHaveBeenCalledTimes(1);
    expect(update.mock.calls[0][1].managers).toEqual([
      { id: "manager-carla-meneses", primary: false },
      { id: "manager-eduarda-nogueira", primary: true },
    ]);
    expect(update.mock.calls[0][1]).not.toHaveProperty("managerId");
    expect(texts()).toContain("Alterações salvas. O histórico da propriedade foi atualizado.");

    const { property } = await propertiesService.getProperty(MOCK_MANAGER_CASES.P2);
    expect(property.managers.map(({ name, primary }) => [name, primary])).toEqual([
      ["Eduarda Nogueira", true],
      ["Carla Meneses", false],
    ]);
  });

  it("acrescenta um responsável como adicional e o detalhe mostra os dois (cenário 2.1)", async () => {
    const candidate = MOCK_PROPERTY_MANAGERS.find(({ id }) => id === MOCK_MANAGER_CASES.C1);
    await render(EditPropertyScreen, { id: MOCK_MANAGER_CASES.P1 });
    await openContactSection();
    await press(button("Adicionar responsável").props);
    await act(async () => {
      renderer.root.findByType(PropertyManagersSheet).props.onConfirm([candidate]);
    });
    await press(button("Salvar alterações").props);

    expect(texts()).toContain("Alterações salvas. O histórico da propriedade foi atualizado.");
    act(() => renderer.unmount());

    await render(PropertyDetailsScreen, { id: MOCK_MANAGER_CASES.P1 });
    expect(rows().map((props) => props.name)).toEqual(["Ana Prado", candidate.name]);
    expect(primaryNames()).toEqual(["Ana Prado"]);
  });

  it("sem o principal entre os que ficam, pede o principal e nada é gravado (cenário 2.3)", async () => {
    const candidate = MOCK_PROPERTY_MANAGERS.find(({ id }) => id === MOCK_MANAGER_CASES.C1);
    await render(EditPropertyScreen, { id: MOCK_MANAGER_CASES.P2 });
    await openContactSection();
    await press(button("Adicionar responsável").props);
    await act(async () => {
      renderer.root.findByType(PropertyManagersSheet).props.onConfirm([candidate]);
    });
    await press(row("Carla Meneses").action);

    // O aplicativo não promove ninguém sozinho (RN-ORG-38).
    expect(primaryNames()).toEqual([]);
    // PROP 13.12: a mensagem aparece na hora, antes do salvamento, sem o aviso
    // do topo, e a frase da pessoa principal do cadastro não aparece na edição.
    expect(texts()).toContain(
      "Você retirou o responsável principal. Escolha o novo principal para salvar.",
    );
    expect(texts()).not.toContain("A pessoa principal toma as decisões e faz as aprovações da propriedade.");

    await press(button("Salvar alterações").props);

    // A conferência rápida da etapa segura o envio (PROP 13.12); o servidor
    // recusaria do mesmo jeito (cenário 2.3).
    expect(texts()).toContain(
      "Você retirou o responsável principal. Escolha o novo principal para salvar.",
    );
    const { property } = await propertiesService.getProperty(MOCK_MANAGER_CASES.P2);
    expect(property.managers[0].name).toBe("Carla Meneses");
  });

  it("trocar o principal pede confirmação, e \"Cancelar\" mantém o atual (PROP 13.14)", async () => {
    await render(EditPropertyScreen, { id: MOCK_MANAGER_CASES.P2 });
    await openContactSection();
    await press(row("Eduarda Nogueira").secondaryAction);

    const modal = renderer.root
      .findAllByType(AppModal)
      .find((node) => node.props.visible && String(node.props.title).startsWith("Tornar "));
    expect(modal.props.title).toBe("Tornar Eduarda Nogueira a principal?");
    expect(modal.props.description).toBe(
      "Carla Meneses continua como responsável, mas deixa de ser a principal.",
    );
    expect(modal.props.primaryAction.label).toBe("Sim, trocar principal");

    await act(async () => {
      modal.props.onRequestClose();
    });

    expect(primaryNames()).toEqual(["Carla Meneses"]);
    expect(button("Salvar alterações").props.disabled).toBe(true);
  });

  it("o último responsável não sai e a tela explica por quê (FR-004; PROP 13.13)", async () => {
    await render(EditPropertyScreen, { id: MOCK_MANAGER_CASES.P1 });
    await openContactSection();

    expect(rows()).toHaveLength(1);
    const remove = renderer.root.find(
      (node) => node.props.accessibilityLabel === "Retirar Ana Prado" && "disabled" in node.props,
    );
    expect(remove.props.disabled).toBe(true);
    // O "x" que não retira é mais claro que o ativo, como no frame.
    const icon = remove.find((node) => node.props.name === "x" && "color" in node.props);
    expect(icon.props.color).toBe(colors.palette.grey[400]);
    expect(texts()).toContain(
      "Toda propriedade ativa precisa de pelo menos um responsável. Adicione outra pessoa antes de retirar esta.",
    );
  });

  it("com 5 responsáveis, \"Adicionar responsável\" fica desativado (cenário 2.7)", async () => {
    await render(EditPropertyScreen, { id: MOCK_MANAGER_CASES.P5 });
    await openContactSection();

    expect(rows()).toHaveLength(5);
    expect(button("Adicionar responsável").props.disabled).toBe(true);
    expect(texts()).toEqual(
      expect.arrayContaining([
        "5 de 5 responsáveis",
        "Já são 5 responsáveis, o máximo. Retire alguém para adicionar outra pessoa.",
      ]),
    );
  });

  it("com menos de 5, \"Adicionar responsável\" fica disponível", async () => {
    await render(EditPropertyScreen, { id: MOCK_MANAGER_CASES.P2 });
    await openContactSection();

    expect(button("Adicionar responsável").props.disabled).toBe(false);
  });

  it("sem `structures.properties.update`, a edição não é oferecida (cenário 2.6)", async () => {
    await render(PropertyDetailsScreen, { roles: ["manager"], id: MOCK_MANAGER_CASES.P2 });
    expect(hasButton("Editar")).toBe(false);
    act(() => renderer.unmount());

    await render(EditPropertyScreen, { roles: ["manager"], id: MOCK_MANAGER_CASES.P2 });
    expect(texts()).toContain("Sem permissão para esta ação");
    expect(hasButton("Adicionar responsável")).toBe(false);
  });

  it("a versão desatualizada mostra o conflito de edição e nada é gravado (cenário 2.5)", async () => {
    jest.spyOn(propertiesService, "updateProperty").mockRejectedValueOnce(
      new ApiRequestError("Alterado por outra pessoa.", { status: 412, code: "PRECONDITION_FAILED" }),
    );
    await render(EditPropertyScreen, { id: MOCK_MANAGER_CASES.P2 });
    await openContactSection();
    await press(row("Eduarda Nogueira").secondaryAction);
    await confirmPrimaryChange();
    await press(button("Salvar alterações").props);

    expect(openDialogTitles()).toEqual(["Outra pessoa salvou antes de você"]);
    const { property } = await propertiesService.getProperty(MOCK_MANAGER_CASES.P2);
    expect(property.managers[0].name).toBe("Carla Meneses");
  });

  it("a propriedade inativa não mostra responsáveis na edição (RN-ORG-21)", async () => {
    await render(EditPropertyScreen, { id: MOCK_MANAGER_CASES.PI });
    await openContactSection();

    expect(rows()).toHaveLength(0);
    expect(hasButton("Adicionar responsável")).toBe(false);
    expect(renderer.root.findAllByType(PropertyManagersSheet)).toHaveLength(0);
  });
});
