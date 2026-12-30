// Edição de propriedade igual ao Figma (AJUSTE-021; PROP 05.29 a 05.33, 05.44, 05.47,
// 13.11 e 13.15): topo, resumo, "O que editar", campos de cada seção, foto e botões.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: { roles: ["admin"] }, params: {} };

jest.mock("expo-router", () => ({
  router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => false },
  useFocusEffect: () => {},
  useLocalSearchParams: () => mockSession.params,
}));
jest.mock("expo-image", () => ({ Image: "ExpoImage" }));
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("react-native/Libraries/Utilities/useWindowDimensions", () => ({
  __esModule: true,
  default: () => ({ width: 390, height: 844, scale: 2, fontScale: 1 }),
}));
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));
jest.mock("@/services/properties/properties-service", () => {
  const actual = jest.requireActual("@/services/properties/properties-service");
  return { ...actual, updateProperty: jest.fn(actual.updateProperty) };
});

const React = require("react");
const { StyleSheet, Text } = require("react-native");
const { act, create } = require("react-test-renderer");
const Button = require("@/components/ui/Button").default;
const FormSection = require("@/components/ui/FormSection").default;
const Icon = require("@/components/ui/Icon").default;
const PageHeading = require("@/components/ui/PageHeading").default;
const PhotoField = require("@/components/ui/PhotoField").default;
const { PHOTO_FIELD_MODES } = require("@/components/ui/PhotoField");
const SelectField = require("@/components/ui/SelectField").default;
const SummaryCard = require("@/components/ui/SummaryCard").default;
const TextField = require("@/components/ui/TextField").default;
const { FIELD_APPEARANCES } = require("@/components/ui/TextField");
const { MOCK_PROPERTIES } = require("@/services/mocks/fixtures/properties-fixtures");
const { updateProperty } = require("@/services/properties/properties-service");
const EditPropertyScreen = require("../../../app/properties/[id]/edit").default;
const PropertyAddressStep = require("../components/PropertyAddressStep").default;
const PropertyManagersField = require("../components/PropertyManagersField").default;
const { EditGuidance } = require("../components/PropertyRevisionNotice");
const { INITIAL_PROPERTY_FORM_VALUES } = require("../property-form-model");
const { colors } = require("@/theme");

const PROPERTY = MOCK_PROPERTIES.find((item) => item.status === "active" && item.photoFileId);
const flat = (style) => StyleSheet.flatten(style) ?? {};

let renderer;

async function render(element) {
  await act(async () => {
    renderer = create(element);
  });
}

async function renderScreen(section) {
  mockSession.params = { id: PROPERTY.id };
  await render(React.createElement(EditPropertyScreen));
  if (section) {
    await act(async () => {
      field("O que editar").props.onChange(section);
    });
  }
}

function field(label) {
  return renderer.root.find(
    (node) => (node.type === TextField || node.type === SelectField) && node.props.label === label,
  );
}

function button(label) {
  return renderer.root.find((node) => node.type === Button && node.props.label === label);
}

/** Estilo que chega à caixa do botão, já com o estado desligado. */
function buttonBox(label, pressed = false) {
  const pressable = button(label).find((node) => typeof node.props.style === "function");
  return flat(pressable.props.style({ pressed }));
}

function textNode(content) {
  return renderer.root.findAll(
    (node) => node.type === Text && node.props.children === content,
  )[0];
}

const textStyle = (content) => flat(textNode(content).props.style);

/** Textos e imagens na ordem em que aparecem. */
function order() {
  return renderer.root
    .findAll(
      (node) =>
        node.type === "ExpoImage" ||
        (node.type === Text && typeof node.props.children === "string"),
    )
    .map((node) => (node.type === "ExpoImage" ? "imagem" : node.props.children));
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.clearAllMocks();
});

describe("topo da edição (PROP 05.29)", () => {
  it("\"Voltar\" e o texto de apoio são os do Figma", async () => {
    await renderScreen();

    expect(renderer.root.findByType(PageHeading).props.variant).toBe("frame");
    expect(textStyle(`Atualize os dados da ${PROPERTY.name}.`).color).toBe(
      colors.palette.grey[500],
    );
    expect(textStyle("As mudanças ficam no histórico da propriedade.")).toMatchObject({
      fontSize: 13,
      color: colors.palette.grey[500],
    });
  });

  it("o cartão da propriedade é lilás, com o ícone de prédio", async () => {
    await renderScreen();

    const card = renderer.root.findByType(SummaryCard);
    expect(flat(card.children[0].props.style)).toMatchObject({
      backgroundColor: "#F1F0FF",
      borderRadius: 12,
    });
    expect(card.findByType(Icon).props).toMatchObject({ name: "building", size: 20 });
    expect(card.props.title).toBe(PROPERTY.name);
    expect(card.props.caption).toMatch(/ • Ativa$/);
  });

  it("\"O que editar\" é um campo de escolha e troca a seção", async () => {
    await renderScreen();

    const select = field("O que editar");
    expect(select.type).toBe(SelectField);
    expect(select.props.variant ?? "field").toBe("field");
    expect(select.props.appearance).toBe(FIELD_APPEARANCES.FRAME);

    await act(async () => {
      select.props.onChange("address");
    });
    expect(field("CEP")).toBeTruthy();
  });
});

describe("campos do Figma em todas as opções de \"O que editar\"", () => {
  it.each([
    ["general", ["Nome da propriedade", "Tipo de propriedade", "CNPJ", "Situação"]],
    [
      "address",
      ["CEP", "Estado", "Cidade", "Logradouro", "Número", "Complemento", "Bairro"],
    ],
    ["contact", ["Telefone de contato", "E-mail", "Observações"]],
    ["photo", ["Descrição da foto"]],
  ])("%s", async (section, labels) => {
    await renderScreen(section === "general" ? undefined : section);

    labels.forEach((label) =>
      expect(field(label).props.appearance).toBe(FIELD_APPEARANCES.FRAME),
    );
    expect(renderer.root.findByType(FormSection).props.appearance).toBe(FIELD_APPEARANCES.FRAME);
  });

  it("os cadeados de Dados gerais são pretos, de 20", async () => {
    await renderScreen();

    const locks = renderer.root.findAllByType(Icon).filter((icon) => icon.props.name === "lock");
    expect(locks).toHaveLength(2);
    locks.forEach((lock) =>
      expect(lock.props).toMatchObject({ size: 20, color: colors.text.black }),
    );
  });

  it("os responsáveis usam o desenho do cadastro (PROP 13.11)", async () => {
    await renderScreen("contact");

    const managers = renderer.root.findByType(PropertyManagersField);
    const style = (text) =>
      flat(managers.find((node) => node.type === Text && text.test(node.props.children)).props.style);
    expect(style(/^Responsáveis$/)).toMatchObject({
      fontSize: 13,
      letterSpacing: 0,
      color: colors.palette.grey[600],
    });
    expect(style(/^\d+ responsáve(l|is)$/)).toMatchObject({
      fontSize: 13,
      color: colors.palette.grey[500],
    });
  });

  it("no endereço, Estado e Cidade dividem a linha, e o endereço antigo fica na caixa lilás (PROP 05.30 e 05.31)", async () => {
    await render(
      React.createElement(PropertyAddressStep, {
        errors: {},
        isEditing: true,
        onChange: () => {},
        options: { states: [{ value: "PR", label: "PR — Paraná" }] },
        values: { ...INITIAL_PROPERTY_FORM_VALUES, addressReference: "Rua XV, 300" },
      }),
    );

    expect(flat(field("Cidade").props.style).flex).toBe(1);
    expect(flat(field("Número").props.style).width).toBe(120);
    const guidance = renderer.root.findByType(EditGuidance);
    expect(guidance.findByType(Icon).props.name).toBe("info");
    expect(flat(guidance.children[0].props.style)).toMatchObject({ backgroundColor: "#F1F0FF" });
    expect(flat(guidance.children[0].props.style)).not.toHaveProperty("borderWidth");
  });
});

describe("foto (PROP 05.33, 05.44 e 05.47)", () => {
  const PHOTO = { source: { uri: "https://arquivos.sura.test/foto.jpg" }, isCurrent: true };

  function renderPhoto(photo) {
    return render(
      React.createElement(PhotoField, {
        mode: PHOTO_FIELD_MODES.EDIT,
        onPick: () => {},
        onRemove: () => {},
        photo,
      }),
    );
  }

  it("\"Foto atual\" fica acima da imagem, e os botões, um embaixo do outro e sem ícone", async () => {
    await renderPhoto(PHOTO);

    expect(order()).toEqual(["Foto atual", "imagem", "Substituir foto", "Remover foto"]);
    expect(textStyle("Foto atual")).toMatchObject({ fontSize: 13, color: colors.palette.grey[600] });
    expect(renderer.root.findAllByType(Icon)).toHaveLength(0);

    let group = button("Substituir foto").parent;
    while (group.type !== "View") group = group.parent;
    expect(flat(group.props.style)).toEqual({ gap: 12 });
    expect(group.findAllByType(Button)).toHaveLength(2);
    expect(textStyle("Substituir foto").fontSize).toBe(16);
    expect(textStyle("Remover foto").color).toBe(colors.palette.red[700]);
    expect(buttonBox("Remover foto")).toMatchObject({ borderColor: colors.palette.red[700] });
  });

  it("a foto nova mostra \"Nova foto\" acima e o arquivo abaixo da imagem", async () => {
    await renderPhoto({ ...PHOTO, isCurrent: false, name: "fachada.jpg", sizeBytes: 2202009 });

    expect(order()).toEqual([
      "Nova foto",
      "imagem",
      "fachada.jpg · 2,1 MB",
      "Trocar foto",
      "Remover foto",
    ]);
  });

  it("sem foto, o quadro é cinza, e \"Adicionar foto\" não tem ícone", async () => {
    await renderPhoto(null);

    expect(textStyle("Nenhuma foto adicionada").color).toBe(colors.palette.grey[600]);
    expect(renderer.root.findAllByType(Icon).map((icon) => icon.props.name)).toEqual(["image"]);
    expect(button("Adicionar foto").findAllByType(Icon)).toHaveLength(0);
  });
});

describe("botões do rodapé (SET 06.49 e PROP 13.15)", () => {
  const GREY = { backgroundColor: colors.palette.grey[200], borderColor: colors.palette.grey[200] };

  it("\"Salvar alterações\" desligado é cinza e, com mudança, roxo", async () => {
    await renderScreen();

    expect(button("Salvar alterações").props.disabled).toBe(true);
    expect(buttonBox("Salvar alterações")).toMatchObject(GREY);
    expect(buttonBox("Salvar alterações").opacity ?? 1).toBe(1);
    expect(textStyle("Salvar alterações").color).toBe(colors.palette.grey[400]);

    await act(async () => {
      field("Nome da propriedade").props.onChangeText("Outro nome");
    });
    expect(button("Salvar alterações").props.disabled).toBe(false);
    expect(buttonBox("Salvar alterações").backgroundColor).toBe(colors.brand.primary);
  });

  it("\"Cancelar\" continua clareando ao toque", async () => {
    await renderScreen();

    expect(buttonBox("Cancelar", true).opacity).toBe(0.8);
  });

  it("ao salvar, \"Salvando…\" e \"Cancelar\" ficam cinza", async () => {
    let finish;
    updateProperty.mockReturnValueOnce(new Promise((_resolve, reject) => (finish = reject)));
    await renderScreen();
    await act(async () => {
      field("Nome da propriedade").props.onChangeText("Outro nome");
    });
    await act(async () => {
      button("Salvar alterações").props.onPress();
    });

    expect(buttonBox("Salvar alterações")).toMatchObject(GREY);
    expect(textStyle("Salvando…").color).toBe(colors.palette.grey[400]);
    expect(textStyle("Cancelar").color).toBe(colors.palette.grey[400]);
    expect(buttonBox("Cancelar").opacity).toBe(1);

    await act(async () => {
      finish(new Error("falha"));
    });
    expect(textStyle("Cancelar").color).toBe(colors.brand.primary);
  });
});
