// Cadastro de propriedade revisado (TASK-ORG-030; PROP 02.1 a 02.10), sobre o
// mock de cliente.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

// A primeira renderização carrega o formulário inteiro e passa dos 5 s padrão
// em máquina lenta.
jest.setTimeout(20000);

jest.mock("expo-router", () => ({
  router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => false },
  useFocusEffect: () => {},
}));
jest.mock("expo-image", () => ({ Image: "ExpoImage" }));
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
const mockScrollTo = jest.fn();
jest.mock("@/components/layout/KeyboardAwareScrollView", () => {
  const React = require("react");
  const { View } = require("react-native");
  return React.forwardRef(function MockScrollView({ children }, ref) {
    React.useImperativeHandle(ref, () => ({ scrollTo: mockScrollTo }));
    return React.createElement(View, null, children);
  });
});
jest.mock("@/services/properties/properties-service", () => ({
  ...jest.requireActual("@/services/properties/properties-service"),
  createProperty: jest.fn(),
}));
jest.mock("@/hooks/useAuth", () => {
  const user = { roles: ["hr"] };
  return () => ({ user });
});

const React = require("react");
const { act, create } = require("react-test-renderer");
const NewPropertyScreen = require("../../../app/properties/new").default;
const PropertyForm = require("@/features/properties/components/PropertyForm").default;
const InlineAlert = require("@/components/ui/InlineAlert").default;
const { ALERT_TONES } = require("@/components/ui/InlineAlert");
const { INITIAL_PROPERTY_FORM_VALUES: EMPTY_VALUES } = require("@/features/properties/property-form-model");

let renderer;

async function render() {
  await act(async () => {
    renderer = create(React.createElement(NewPropertyScreen));
  });
}

function texts() {
  return renderer.root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
}

afterEach(() => {
  act(() => renderer?.unmount());
  jest.clearAllMocks();
});

describe("cadastro de propriedade (TASK-ORG-030)", () => {
  it("mostra \"Etapa 1 de 4 · cerca de 2 min\" acima do indicador (PROP 02.1)", async () => {
    await render();

    expect(texts()).toContain("Cadastrar nova propriedade");
    expect(texts()).toContain("Etapa 1 de 4 · cerca de 2 min");
  });

  it("a etapa 1 pede CNPJ, nome e tipo, sem situação, e avisa que entra como Ativa (PROP 02.1)", async () => {
    await render();
    // Cada rótulo aparece em mais de um nó (texto e rótulo acessível).
    const labels = [...new Set(texts().filter((text) =>
      ["CNPJ", "Nome da propriedade", "Tipo de propriedade", "Status"].includes(text),
    ))];

    expect(labels).toEqual(["CNPJ", "Nome da propriedade", "Tipo de propriedade"]);
    // Sem a consulta de CNPJ (TASK-DOC-061), a tela não promete o nome.
    expect(texts().join(" ")).not.toContain("preenchemos o nome");
    // ADR-037 e SPEC-005, história 1, cenário 4.
    expect(texts()).toContain("A propriedade entra como Ativa.");
    expect(texts().join(" ")).not.toContain("Em implantação");
  });

  it("o aviso de que entra como Ativa é a caixa de informação do PROP 02.1", async () => {
    await render();
    const alert = renderer.root.findByType(InlineAlert).props;

    expect(alert.tone).toBe(ALERT_TONES.INFO);
    // Sem o "Você pode mudar depois" do frame (Especificação de UX/UI, 5.2).
    expect(alert.title).toBe("A propriedade entra como Ativa.");
  });

  it("indica os campos opcionais do contato (PROP 02.9)", async () => {
    const { createElement } = React;
    const PropertyContactStep = require("../components/PropertyContactStep").default;
    let step;
    await act(async () => {
      step = create(createElement(PropertyContactStep, {
        errors: {},
        onChange: jest.fn(),
        options: { types: [] },
        values: {},
      }));
    });
    const labels = step.root
      .findAll((node) => typeof node.props.children === "string")
      .map((node) => node.props.children);

    expect(labels).toEqual(expect.arrayContaining([
      "Responsável",
      "Telefone de contato (opcional)",
      "E-mail (opcional)",
      "Observações (opcional)",
    ]));
    act(() => step.unmount());
  });

  it("a barra fixa fica fora da rolagem, com \"Cancelar\" e \"Continuar: Endereço\" (PROP 02.1)", async () => {
    await render();
    const Button = require("@/components/ui/Button").default;
    const ScrollView = require("@/components/layout/KeyboardAwareScrollView");
    const buttons = renderer.root.findAll((node) => node.type === Button).map((node) => node.props);
    const scroll = renderer.root.find((node) => node.type === ScrollView);

    expect(buttons.map((props) => props.label)).toEqual(
      expect.arrayContaining(["Cancelar", "Continuar: Endereço"]),
    );
    expect(buttons.find((props) => props.label === "Continuar: Endereço").iconRight).toBe("arrow-right");
    expect(buttons.find((props) => props.label === "Continuar: Endereço").loadingLabel).toBe("Cadastrando…");
    expect(scroll.findAll((node) => node.type === Button && node.props.label === "Continuar: Endereço"))
      .toHaveLength(0);
  });

  it("ao trocar de etapa, a rolagem volta ao topo", async () => {
    await render();
    const { options } = renderer.root.findByType(PropertyForm).props;
    act(() => renderer.unmount());
    await act(async () => {
      renderer = create(
        React.createElement(PropertyForm, {
          options,
          onSubmit: jest.fn(),
          onCancel: jest.fn(),
          initialValues: {
            ...EMPTY_VALUES,
            name: "Rede Andrade Curitiba",
            type: "hotel",
            document: "10.039.558/0001-34",
          },
        }),
      );
    });
    const Button = require("@/components/ui/Button").default;
    mockScrollTo.mockClear();
    await act(async () => {
      renderer.root.find((node) => node.type === Button && node.props.label === "Continuar: Endereço")
        .props.onPress();
    });

    expect(texts()).toContain("Etapa 2 de 4 · cerca de 2 min");
    expect(mockScrollTo).toHaveBeenCalledWith({ y: 0, animated: false });
  });

  it("um campo obrigatório vazio impede avançar e mostra o aviso (PROP 02.5)", async () => {
    await render();
    const Button = require("@/components/ui/Button").default;
    await act(async () => {
      renderer.root.find((node) => node.type === Button && node.props.label === "Continuar: Endereço")
        .props.onPress();
    });

    expect(texts()).toContain("Etapa 1 de 4 · cerca de 2 min");
    expect(texts()).toContain("Corrija os campos destacados para continuar.");
  });

  it("ao concluir, mostra o pop-up do PROP 02.8 com as três ações", async () => {
    const { router } = require("expo-router");
    const { createProperty } = require("@/services/properties/properties-service");
    createProperty.mockResolvedValue({ id: "property-99", name: "Sede Curitiba", type: "headquarters" });
    await render();
    const PropertyForm = require("../components/PropertyForm").default;
    const AppModal = require("@/components/ui/AppModal").default;

    await act(async () => {
      const { INITIAL_PROPERTY_FORM_VALUES } = require("../property-form-model");
      await renderer.root.findByType(PropertyForm).props.onSubmit(INITIAL_PROPERTY_FORM_VALUES);
    });
    const modal = renderer.root.findByType(AppModal).props;

    // O cadastro não envia a situação (ADR-037; SPEC-005, história 1, cenário 1).
    expect(createProperty).toHaveBeenCalledTimes(1);
    expect(createProperty.mock.calls[0][0]).not.toHaveProperty("status");
    expect(modal.visible).toBe(true);
    expect(modal.title).toBe("Sede Curitiba cadastrada!");
    expect(modal.description).toBe(
      "Ela já aparece na lista. Próximo passo: vincular os setores para começar a receber colaboradores.",
    );
    expect(modal.primaryAction.label).toBe("Vincular setores agora");
    expect(modal.secondaryAction.label).toBe("Ver propriedade");
    expect(modal.tertiaryAction.label).toBe("Cadastrar outra propriedade");

    modal.primaryAction.onPress();
    expect(router.replace).toHaveBeenLastCalledWith("/links/properties/headquarters");
    modal.secondaryAction.onPress();
    expect(router.replace).toHaveBeenLastCalledWith("/properties/property-99");

    // "Cadastrar outra" remonta o formulário vazio.
    const before = renderer.root.findByType(PropertyForm);
    await act(async () => {
      modal.tertiaryAction.onPress();
    });
    expect(renderer.root.findByType(PropertyForm)).not.toBe(before);
  });
});
