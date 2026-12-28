// Cadastro de propriedade igual ao Figma (AJUSTE-020; PROP 05.02, 05.07, 05.52 e
// 13.03): topo, campos, cadeado, pares lado a lado, aviso, botões e revisão.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.mock("expo-image", () => ({ Image: "ExpoImage" }));
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/hooks/useHardwareBack", () => () => {});
const mockWindow = { width: 390, height: 844, scale: 2, fontScale: 1 };
jest.mock("react-native/Libraries/Utilities/useWindowDimensions", () => ({
  __esModule: true,
  default: () => mockWindow,
}));

const React = require("react");
const { StyleSheet, Text } = require("react-native");
const { act, create } = require("react-test-renderer");
const Button = require("@/components/ui/Button").default;
const FieldError = require("@/components/ui/FieldError").default;
const FormSection = require("@/components/ui/FormSection").default;
const Icon = require("@/components/ui/Icon").default;
const InlineAlert = require("@/components/ui/InlineAlert").default;
const PageHeading = require("@/components/ui/PageHeading").default;
const SelectField = require("@/components/ui/SelectField").default;
const TextField = require("@/components/ui/TextField").default;
const { FIELD_APPEARANCES } = require("@/components/ui/TextField");
const { STATE_OPTIONS } = require("@/services/mocks/fixtures/property-form-fixtures");
const PropertyAddressStep = require("../components/PropertyAddressStep").default;
const PropertyContactStep = require("../components/PropertyContactStep").default;
const PropertyDataStep = require("../components/PropertyDataStep").default;
const PropertyForm = require("../components/PropertyForm").default;
const PropertyManagersList = require("../components/PropertyManagersList").default;
const PropertyReviewStep = require("../components/PropertyReviewStep").default;
const { INITIAL_PROPERTY_FORM_VALUES } = require("../property-form-model");
const { colors } = require("@/theme");

const OPTIONS = {
  types: [{ value: "hotel", label: "Hotel" }],
  states: STATE_OPTIONS,
};
const VALUES = Object.freeze({
  ...INITIAL_PROPERTY_FORM_VALUES,
  document: "10.039.558/0001-34",
  name: "Hotel Curitiba",
  type: "hotel",
  zipCode: "80420-100",
  stateCode: "PR",
  city: "Curitiba",
  street: "Rua Bento Viana",
  number: "1200",
  district: "Batel",
  managers: [{ id: "manager-ana-prado", name: "Ana Prado", primary: true }],
});
const FOUND_BY_ZIP_CODE = {
  lookupState: "found",
  lockedFields: ["stateCode", "city", "street", "district"],
  lookupZipCode: () => {},
};

let renderer;

async function render(Component, props) {
  await act(async () => {
    renderer = create(
      React.createElement(Component, {
        errors: {},
        onChange: () => {},
        options: OPTIONS,
        values: VALUES,
        ...props,
      }),
    );
  });
}

const flat = (style) => StyleSheet.flatten(style) ?? {};

function field(label) {
  return renderer.root.find(
    (node) => (node.type === TextField || node.type === SelectField) && node.props.label === label,
  );
}

/** Estilo do primeiro texto com esse conteúdo. */
function textStyle(content) {
  return flat(
    renderer.root.findAll((node) => node.type === Text && node.props.children === content)[0].props
      .style,
  );
}

/** A linha que guarda o campo e o estilo dela. */
function rowStyle(label) {
  let node = field(label).parent;
  while (node && !(node.type === "View" && flat(node.props.style).gap !== undefined)) node = node.parent;
  return flat(node.props.style);
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  Object.assign(mockWindow, { width: 390, fontScale: 1 });
});

describe("campos do Figma nas quatro etapas", () => {
  it.each([
    ["Dados", PropertyDataStep, ["CNPJ", "Nome da propriedade", "Tipo de propriedade"]],
    [
      "Endereço",
      PropertyAddressStep,
      ["CEP", "Estado", "Cidade", "Logradouro", "Número", "Complemento", "Bairro"],
    ],
    ["Contato", PropertyContactStep, ["Telefone de contato", "E-mail"]],
    ["Revisão", PropertyReviewStep, ["Descrição da foto"]],
  ])("%s", async (_step, Component, labels) => {
    await render(Component);

    labels.forEach((label) =>
      expect(field(label).props.appearance).toBe(FIELD_APPEARANCES.FRAME),
    );
    renderer.root
      .findAllByType(FormSection)
      .forEach((section) => expect(section.props.appearance).toBe(FIELD_APPEARANCES.FRAME));
  });

  it("na edição, os campos continuam com a aparência de antes", async () => {
    await render(PropertyAddressStep, { isEditing: true });

    ["CEP", "Estado", "Cidade", "Bairro"].forEach((label) =>
      expect(field(label).props.appearance).toBe(FIELD_APPEARANCES.EDIT),
    );
  });

  it("o erro usa o vermelho dos frames", async () => {
    await render(PropertyContactStep, {
      errors: { managers: "Adicione um responsável." },
      values: { ...VALUES, managers: [] },
    });

    expect(textStyle("Adicione um responsável.").color).toBe(colors.frames.error);
    expect(renderer.root.findAllByType(FieldError).length).toBeGreaterThan(0);
  });

  it("sem principal, a moldura da lista usa o mesmo vermelho da mensagem (PROP 13.05)", async () => {
    await render(PropertyContactStep, {
      errors: { managers: "Escolha quem será o responsável principal." },
      values: { ...VALUES, managers: [{ id: "manager-ana-prado", name: "Ana Prado", primary: false }] },
    });

    const [frame] = renderer.root.findByType(PropertyManagersList).children;
    expect(flat(frame.props.style)).toMatchObject({ borderWidth: 2, borderColor: colors.frames.error });
    expect(textStyle("Escolha quem será o responsável principal.").color).toBe(colors.frames.error);
  });
});

describe("etapa Dados (PROP 05.02)", () => {
  const NOTICE = "A propriedade começa como Ativa. Para mudar, use Inativar ou Reativar.";

  it("o aviso não tem borda nem letra grossa e usa o ícone de informação", async () => {
    await render(PropertyDataStep);

    expect(renderer.root.findAllByType(InlineAlert)).toHaveLength(0);
    const icon = renderer.root.findAllByType(Icon).find((node) => node.props.name === "info");
    expect(icon.props).toMatchObject({ size: 20, color: colors.brand.deep });

    let box = icon.parent;
    while (box.type !== "View") box = box.parent;
    expect(flat(box.props.style)).toMatchObject({ backgroundColor: colors.palette.primary[50] });
    expect(flat(box.props.style)).not.toHaveProperty("borderWidth");
    expect(textStyle(NOTICE)).toMatchObject({ fontSize: 13, color: colors.brand.deep });
    expect(textStyle(NOTICE).fontFamily).toMatch(/Medium/);
  });
});

describe("etapa Contato (PROP 13.03)", () => {
  it("o \"x\" fica na caixa de 32 do frame, com mais de 44 de área de toque", async () => {
    await render(PropertyContactStep);

    const { hitSlop, style } = renderer.root.find(
      (node) =>
        node.props.accessibilityLabel === "Retirar Ana Prado" && node.props.hitSlop !== undefined,
    ).props;
    expect(flat(style)).toMatchObject({ width: 32 });
    expect(flat(style)).not.toHaveProperty("marginRight");
    expect(flat(style).width + 2 * hitSlop).toBeGreaterThanOrEqual(44);
  });
});

describe("etapa Endereço (PROP 05.07)", () => {
  it("o cadeado é preto, de 20, e o estado aparece só pelo nome", async () => {
    await render(PropertyAddressStep, { addressLookup: FOUND_BY_ZIP_CODE });

    const locks = renderer.root.findAllByType(Icon).filter((node) => node.props.name === "lock");
    expect(locks).toHaveLength(4);
    locks.forEach((lock) =>
      expect(lock.props).toMatchObject({ size: 20, color: colors.text.black }),
    );
    expect(field("Estado").props.value).toBe("Paraná");
  });

  it("sem o CEP, a lista de estados também mostra só os nomes", async () => {
    await render(PropertyAddressStep);

    const labels = field("Estado").props.options.map((option) => option.label);
    expect(labels).toContain("Paraná");
    expect(labels.filter((label) => label.includes("—"))).toEqual([]);
  });

  it.each([
    ["Estado", "Cidade"],
    ["Número", "Complemento"],
  ])("%s e %s ficam lado a lado", async (first, second) => {
    await render(PropertyAddressStep);

    expect(rowStyle(first)).toMatchObject({ flexDirection: "row", gap: 10 });
    expect(rowStyle(second)).toMatchObject({ flexDirection: "row", gap: 10 });
  });

  it("o Número tem a largura do frame, e o Complemento fica com o resto", async () => {
    await render(PropertyAddressStep);

    expect(flat(field("Número").props.style).width).toBe(120);
    expect(flat(field("Complemento").props.style).flex).toBe(1);
  });

  it.each([
    ["tela estreita", { width: 320 }],
    ["letra do sistema maior", { fontScale: 1.3 }],
  ])("com %s, ficam um embaixo do outro", async (_name, size) => {
    Object.assign(mockWindow, size);
    await render(PropertyAddressStep);

    ["Estado", "Cidade", "Número", "Complemento"].forEach((label) =>
      expect(rowStyle(label)).toEqual({ gap: 16 }),
    );
    expect(flat(field("Número").props.style).width).toBeUndefined();
  });

  it("numa tela de 360, só Estado e Cidade ficam um embaixo do outro, para o nome não quebrar", async () => {
    Object.assign(mockWindow, { width: 360 });
    await render(PropertyAddressStep);

    ["Estado", "Cidade"].forEach((label) => expect(rowStyle(label)).toEqual({ gap: 16 }));
    ["Número", "Complemento"].forEach((label) =>
      expect(rowStyle(label)).toMatchObject({ flexDirection: "row", gap: 10 }),
    );
  });

  it("na edição, continuam um embaixo do outro", async () => {
    await render(PropertyAddressStep, { isEditing: true });

    expect(rowStyle("Estado")).toEqual({ gap: 16 });
    expect(rowStyle("Número")).toEqual({ gap: 16 });
  });

  it("um estado de nome comprido aparece inteiro na meia linha", async () => {
    await render(PropertyAddressStep, { values: { ...VALUES, stateCode: "RN" } });

    const value = renderer.root.find(
      (node) => node.type === Text && node.props.children === "Rio Grande do Norte",
    );
    expect(value.props.numberOfLines).toBeUndefined();
  });
});

describe("etapa Revisão (PROP 05.52)", () => {
  it("a cidade vem com o nome do estado, sem a sigla", async () => {
    await render(PropertyReviewStep);

    expect(textStyle("Curitiba, Paraná")).toMatchObject({ fontSize: 15, lineHeight: 22 });
  });

  it("os blocos, com o da foto, têm o canto e o título do frame", async () => {
    await render(PropertyReviewStep);

    const blocks = renderer.root.findAllByType(FormSection).slice(1);
    expect(blocks.map((block) => block.props.title)).toEqual([
      "Dados",
      "Endereço",
      "Contato e responsáveis",
      "Foto",
    ]);
    blocks.forEach((block) => {
      expect(flat(block.props.style)).toMatchObject({ borderRadius: 12, padding: 14, gap: 12 });
      expect(textStyle(block.props.title)).toMatchObject({ fontSize: 15, lineHeight: 22 });
    });
  });
});

describe("topo e botões", () => {
  it("usa o \"Voltar\" do Figma, e os botões de continuar não têm seta", async () => {
    await render(PropertyForm, {
      initialValues: VALUES,
      onCancel: () => {},
      onSubmit: () => {},
      title: "Cadastrar nova propriedade",
    });

    expect(renderer.root.findByType(PageHeading).props.variant).toBe("frame");
    expect(textStyle("Voltar")).toMatchObject({ fontSize: 16, color: colors.brand.deep });
    // A etapa que falta é cinza-clara; depois de feita, no fim do teste, escurece.
    expect(textStyle("Contato").color).toBe(colors.palette.grey[500]);

    const seen = [];
    for (let step = 0; step < 4; step += 1) {
      const primary = renderer.root
        .findAllByType(Button)
        .find(({ props }) => props.label?.startsWith("Continuar") || props.label === "Cadastrar propriedade");
      seen.push(primary.props.label);
      expect(primary.props.iconRight).toBeUndefined();
      if (step === 3) break;
      await act(async () => {
        await primary.props.onPress();
      });
      // Espera a animação da troca de etapa, que segura o próximo toque.
      await act(async () => {
        await new Promise((resolve) => setTimeout(resolve, 500));
      });
    }
    expect(textStyle("Contato").color).toBe(colors.palette.grey[600]);
    expect(seen).toEqual([
      "Continuar: Endereço",
      "Continuar: Contato",
      "Continuar: Revisão",
      "Cadastrar propriedade",
    ]);
  }, 20000);
});
