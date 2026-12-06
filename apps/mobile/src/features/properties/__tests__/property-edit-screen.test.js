// Edição de propriedade por seções (SPEC-005; PROP 04.1 a 04.9), sobre o mock
// de cliente. As propriedades não têm `reset` no mock, então cada teste que
// salva usa uma propriedade diferente.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: { roles: ["admin"] }, params: {} };

jest.mock("expo-router", () => ({
  router: {
    push: jest.fn(),
    replace: jest.fn(),
    back: jest.fn(),
    dismissTo: jest.fn(),
    canGoBack: () => false,
  },
  useFocusEffect: () => {},
  useLocalSearchParams: () => mockSession.params,
}));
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
jest.mock("@/services/properties/properties-service", () => {
  const actual = jest.requireActual("@/services/properties/properties-service");
  return {
    ...actual,
    updateProperty: jest.fn(actual.updateProperty),
    lookupPropertyAddress: jest.fn(actual.lookupPropertyAddress),
  };
});

const React = require("react");
const { act, create } = require("react-test-renderer");
const SectionSelect = require("@/components/ui/SectionSelect").default;
const TextField = require("@/components/ui/TextField").default;
const { MOCK_PROPERTIES } = require("@/services/mocks/fixtures/properties-fixtures");
const propertiesService = require("@/services/properties/properties-service");
const EditPropertyScreen = require("../../../app/properties/[id]/edit").default;

let renderer;

async function render({ id, roles = ["admin"] }) {
  mockSession.user = { roles };
  mockSession.params = { id };
  await act(async () => {
    renderer = create(React.createElement(EditPropertyScreen));
  });
}

function texts() {
  return renderer.root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function field(label) {
  return renderer.root.find(
    (node) => node.type === TextField && node.props.label === label,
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

function propertyWith(status, index = 0) {
  return MOCK_PROPERTIES.filter((property) => property.status === status)[index];
}

async function openSection(key) {
  await act(async () => {
    renderer.root.findByType(SectionSelect).props.onChange(key);
  });
}

let documentCounter = 0;

/** Propriedade nova no mock, com o `addressLine` informado. */
async function createWithAddress(addressLine) {
  documentCounter += 1;
  const digit = (values, weights) => {
    const sum = values.reduce((total, value, index) => total + value * weights[index], 0);
    const remainder = sum % 11;
    return remainder < 2 ? 0 : 11 - remainder;
  };
  const base = [...`88888${String(documentCounter).padStart(7, "0")}`].map(Number);
  const first = digit(base, [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]);
  const second = digit([...base, first], [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]);
  const actual = jest.requireActual("@/services/properties/properties-service");

  return actual.createProperty(
    {
      name: `Hotel Endereço ${documentCounter}`,
      type: "hotel",
      document: `${base.join("")}${first}${second}`,
      zipCode: "80420100",
      stateCode: "PR",
      city: "Curitiba",
      addressLine,
      managerId: "manager-ana-prado",
    },
    { roles: ["admin"] },
  );
}

afterEach(() => {
  act(() => renderer?.unmount());
  jest.clearAllMocks();
});

describe("edição de propriedade — situação (SPEC-005, história 1)", () => {
  it.each([
    ["active", "Ativa"],
    ["inactive", "Inativa"],
  ])(
    "em Dados gerais, a situação %s aparece só para leitura, com o texto do PROP 04.1 (cenário 4)",
    async (status, label) => {
      await render({ id: propertyWith(status).id });

      const statusField = field("Status");

      expect(statusField.props.locked).toBe(true);
      expect(statusField.props.value).toBe(label);
      expect(statusField.props.hint).toBe("A situação muda apenas por Inativar ou Reativar.");
      expect(texts().join(" ")).not.toContain("Em implantação");
      expect(texts()).not.toContain("Selecione o status");
    },
  );

  it("o envio da edição não leva `status` (cenário 4)", async () => {
    const property = propertyWith("active", 1);
    await render({ id: property.id });

    await act(async () => {
      field("Nome da propriedade").props.onChangeText(`${property.name} Centro`);
    });
    await pressButton("Salvar alterações");

    expect(propertiesService.updateProperty).toHaveBeenCalledTimes(1);
    const [, input] = propertiesService.updateProperty.mock.calls[0];
    expect(input).not.toHaveProperty("status");
    expect(input.name).toBe(`${property.name} Centro`);
    expect(texts()).toContain("Alterações salvas");
  });
});

describe("edição de propriedade — endereço (SPEC-005, história 2)", () => {
  it("abrir a seção Endereço não consulta o CEP nem troca os valores (cenário 5)", async () => {
    const property = propertyWith("active", 2);
    await render({ id: property.id });

    await openSection("address");

    expect(propertiesService.lookupPropertyAddress).not.toHaveBeenCalled();
    expect(field("Logradouro").props.value).toBe("Avenida Central");
    expect(field("Número").props.value).toBe(property.addressLine.match(/, (\d+) —/)[1]);
    expect(field("Bairro").props.value).toBe("Centro");
    expect(texts().join(" ")).not.toContain("Endereço atual:");
  });

  it("endereço fora do formato aparece com os campos vazios e a referência (cenário 8)", async () => {
    const created = await createWithAddress("Rua XV de Novembro 300 - Centro");
    await render({ id: created.id });

    await openSection("address");

    expect(field("CEP").props.value).toBe("80420-100");
    expect(field("Cidade").props.value).toBe("Curitiba");
    ["Logradouro", "Número", "Complemento (opcional)", "Bairro"].forEach((label) => {
      expect(field(label).props.value).toBe("");
    });
    expect(texts()).toContain("Endereço atual: Rua XV de Novembro 300 - Centro");
  });

  it("salvar outra seção reenvia o `addressLine` lido (cenário 7)", async () => {
    const created = await createWithAddress("Rua XV de Novembro 300 - Centro");
    await render({ id: created.id });

    await act(async () => {
      field("Nome da propriedade").props.onChangeText(`${created.name} Centro`);
    });
    await pressButton("Salvar alterações");

    const [, input] = propertiesService.updateProperty.mock.calls[0];
    expect(input.addressLine).toBe("Rua XV de Novembro 300 - Centro");
  });

  it("salvar a seção Endereço envia o texto composto e substitui o antigo (cenário 7)", async () => {
    const created = await createWithAddress("Rua XV de Novembro 300 - Centro");
    await render({ id: created.id });
    await openSection("address");

    await act(async () => {
      field("Logradouro").props.onChangeText("Rua XV de Novembro");
      field("Número").props.onChangeText("300");
      field("Bairro").props.onChangeText("Centro");
    });
    await pressButton("Salvar alterações");

    const [, input] = propertiesService.updateProperty.mock.calls[0];
    expect(input.addressLine).toBe("Rua XV de Novembro, 300 — Centro");
    expect(texts().join(" ")).not.toContain("Endereço atual:");
  });

  it("salvar a seção Endereço sem Logradouro aponta o campo e não envia (FR-011)", async () => {
    const created = await createWithAddress("Rua XV de Novembro 300 - Centro");
    await render({ id: created.id });
    await openSection("address");

    await act(async () => {
      field("Número").props.onChangeText("300");
    });
    await pressButton("Salvar alterações");

    expect(propertiesService.updateProperty).not.toHaveBeenCalled();
    expect(field("Logradouro").props.error).toBe("Campo obrigatório.");
  });
});

function openModalProps() {
  const AppModal = require("@/components/ui/AppModal").default;
  return renderer.root.findAllByType(AppModal).find((modal) => modal.props.visible)?.props;
}

async function pressModal(action) {
  await act(async () => {
    await openModalProps()[action].onPress();
  });
}

/** Outra pessoa salva a propriedade, como no conflito em dois aparelhos. */
async function saveAsAnotherPerson(id, changes) {
  const actual = jest.requireActual("@/services/properties/properties-service");
  const { property, etag } = await actual.getProperty(id);
  await actual.updateProperty(
    id,
    {
      name: property.name,
      document: property.document,
      zipCode: property.zipCode,
      stateCode: property.stateCode,
      city: property.city,
      addressLine: property.addressLine,
      managerId: property.managerId,
      phone: property.phone,
      ...changes,
    },
    { etag, roles: ["admin"] },
  );
}

describe("edição de propriedade — seções e estados (SPEC-005, história 4)", () => {
  it("mostra o resumo, o seletor com as quatro seções e a barra de ação (cenário 1)", async () => {
    const property = propertyWith("active", 3);
    await render({ id: property.id });
    const select = renderer.root.findByType(SectionSelect).props;

    expect(texts()).toContain(property.name);
    expect(select.label).toBe("Seção da edição");
    expect(select.options.map((option) => option.label)).toEqual([
      "Dados gerais",
      "Endereço",
      "Contato",
      "Foto",
    ]);
    expect(texts()).toEqual(expect.arrayContaining(["Cancelar", "Salvar alterações"]));
  });

  it("o tipo fica bloqueado com a explicação, e o CNPJ é editável (cenário 2)", async () => {
    await render({ id: propertyWith("active", 3).id });

    expect(field("Tipo de propriedade").props).toEqual(
      expect.objectContaining({
        locked: true,
        hint: "O tipo não pode ser alterado depois do cadastro.",
      }),
    );
    expect(field("CNPJ").props.locked).toBeFalsy();
  });

  it("CNPJ de outra propriedade aparece no campo, sem gravar (cenário 4)", async () => {
    const property = propertyWith("active", 4);
    const other = propertyWith("active", 5);
    await render({ id: property.id });

    await act(async () => {
      field("CNPJ").props.onChangeText(other.document);
    });
    await pressButton("Salvar alterações");

    expect(field("CNPJ").props.error).toBe("Este CNPJ já está cadastrado em outra propriedade.");
    expect(texts()).not.toContain("Alterações salvas");
  });

  it("\"Cancelar\" com alterações pergunta antes de descartar; sem alterações, sai (cenário 6)", async () => {
    const { router } = require("expo-router");
    const property = propertyWith("active", 6);
    await render({ id: property.id });

    await pressButton("Cancelar");
    expect(router.replace).toHaveBeenCalledWith(`/properties/${property.id}`);
    router.replace.mockClear();

    await act(async () => {
      field("Nome da propriedade").props.onChangeText(`${property.name} 2`);
    });
    await pressButton("Cancelar");

    expect(openModalProps().title).toBe("Descartar alterações?");
    expect(router.replace).not.toHaveBeenCalled();
  });

  it("a seção Foto pede confirmação para remover; sem foto, mostra o PROP 04.9 (cenário 7)", async () => {
    const PhotoField = require("@/components/ui/PhotoField").default;
    const withPhoto = MOCK_PROPERTIES.find((item) => item.status === "active" && item.photoFileId);
    await render({ id: withPhoto.id });
    await openSection("photo");

    await act(async () => {
      renderer.root.findByType(PhotoField).props.onRemove();
    });
    expect(openModalProps().title).toBe("Remover foto?");
    act(() => renderer.unmount());

    const created = await createWithAddress("Avenida Central, 120 — Centro");
    await render({ id: created.id });
    await openSection("photo");

    expect(texts()).toContain("Esta propriedade ainda não tem foto.");
    expect(
      renderer.root.find(
        (node) => node.props.label === "Salvar alterações" && typeof node.props.onPress === "function",
      ).props.disabled,
    ).toBe(true);
  });

  it("sem conexão, avisa sem perder o que foi digitado (caso de borda)", async () => {
    const { ApiRequestError } = require("@/services/http/errors");
    const property = propertyWith("active", 7);
    propertiesService.updateProperty.mockRejectedValueOnce(
      new ApiRequestError("Sem conexão", { status: 0, code: "NETWORK_ERROR" }),
    );
    await render({ id: property.id });

    await act(async () => {
      field("Nome da propriedade").props.onChangeText("Nome digitado");
    });
    await pressButton("Salvar alterações");

    expect(texts()).toContain(
      "Não foi possível conectar. Verifique sua internet e tente novamente.",
    );
    expect(field("Nome da propriedade").props.value).toBe("Nome digitado");
  });
});

describe("edição em conflito e \"Ver alterações\" (SPEC-005, história 4, cenários 5 e 9)", () => {
  it("o 412 mostra \"Edição em conflito\" sem reenviar (cenário 5)", async () => {
    const property = propertyWith("active", 8);
    await render({ id: property.id });
    await saveAsAnotherPerson(property.id, { phone: "41988880002" });

    await act(async () => {
      field("Nome da propriedade").props.onChangeText("Nome meu");
    });
    await pressButton("Salvar alterações");

    expect(propertiesService.updateProperty).toHaveBeenCalledTimes(1);
    expect(openModalProps().title).toBe("Edição em conflito");
  });

  it("\"Ver alterações\" mostra os valores e \"revisar\" mantém o digitado sobre a versão atual (cenário 9)", async () => {
    const property = propertyWith("active", 9);
    await render({ id: property.id });
    await saveAsAnotherPerson(property.id, { phone: "41988880002" });

    await act(async () => {
      field("Nome da propriedade").props.onChangeText("Nome meu");
    });
    await pressButton("Salvar alterações");
    await pressModal("primaryAction");

    expect(openModalProps().title).toBe("Ver alterações");
    expect(openModalProps().description).toContain("Telefone:");
    expect(openModalProps().description).toContain("(41) 98888-0002");

    await pressModal("primaryAction");
    expect(field("Nome da propriedade").props.value).toBe("Nome meu");

    await pressButton("Salvar alterações");

    expect(propertiesService.updateProperty).toHaveBeenCalledTimes(2);
    const [, input, { etag }] = propertiesService.updateProperty.mock.calls[1];
    expect(input).toEqual(expect.objectContaining({ name: "Nome meu", phone: "41988880002" }));
    expect(etag).not.toBe(propertiesService.updateProperty.mock.calls[0][2].etag);
    expect(texts()).toContain("Alterações salvas");
  });

  it("\"descartar\" deixa o formulário com a versão atual (cenário 9)", async () => {
    const property = propertyWith("active", 10);
    await render({ id: property.id });
    await saveAsAnotherPerson(property.id, { name: `${property.name} (outra pessoa)` });

    await act(async () => {
      field("Nome da propriedade").props.onChangeText("Nome meu");
    });
    await pressButton("Salvar alterações");
    await pressModal("primaryAction");
    await pressModal("secondaryAction");

    expect(field("Nome da propriedade").props.value).toBe(`${property.name} (outra pessoa)`);
  });
});
