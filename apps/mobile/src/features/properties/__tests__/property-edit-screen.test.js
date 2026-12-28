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
const Icon = require("@/components/ui/Icon").default;
const SelectField = require("@/components/ui/SelectField").default;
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

/** O campo "O que editar", ausente durante a revisão do conflito. */
function sectionSelects() {
  return renderer.root
    .findAllByType(SelectField)
    .filter((select) => select.props.label === "O que editar");
}

async function openSection(key) {
  await act(async () => {
    sectionSelects()[0].props.onChange(key);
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
      managers: [{ id: "manager-ana-prado", primary: true }],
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
    "em Dados gerais, a situação %s aparece só para leitura, com o texto do PROP 05.29 (cenário 4)",
    async (status, label) => {
      await render({ id: propertyWith(status).id });

      const statusField = field("Situação");

      expect(statusField.props.locked).toBe(true);
      expect(statusField.props.value).toBe(label);
      expect(statusField.props.hint).toBe("Para mudar a situação, use Inativar ou Reativar.");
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
    expect(texts()).toContain("Alterações salvas. O histórico da propriedade foi atualizado.");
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
    ["Logradouro", "Número", "Complemento", "Bairro"].forEach((label) => {
      expect(field(label).props.value).toBe("");
    });
    // PROP 05.31: a referência do endereço salvo antes, que só muda ao salvar.
    expect(texts()).toEqual(expect.arrayContaining([
      "Preencha o endereço nos campos novos",
      'Endereço salvo antes: "Rua XV de Novembro 300 - Centro". Preencha os campos abaixo. Ele só muda quando você salvar.',
    ]));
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
    expect(texts()).not.toContain("Preencha o endereço nos campos novos");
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
    expect(field("Logradouro").props.error).toBe("Informe o logradouro.");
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
      managers: property.managers.map(({ id, primary }) => ({ id, primary })),
      phone: property.phone,
      ...changes,
    },
    { etag, roles: ["admin"] },
  );
}

describe("edição de propriedade — seções e estados (SPEC-005, história 4)", () => {
  it("mostra o resumo, o seletor com as quatro seções e a barra fixa (cenário 1; PROP 05.29; FR-027)", async () => {
    const property = propertyWith("active", 3);
    await render({ id: property.id });
    const select = sectionSelects()[0].props;
    const Button = require("@/components/ui/Button").default;
    const ScrollView = require("@/components/layout/KeyboardAwareScrollView");
    const save = renderer.root.find(
      (node) => node.type === Button && node.props.label === "Salvar alterações",
    );

    expect(texts()).toContain(property.name);
    expect(texts()).toContain(`Atualize os dados da ${property.name}.`);
    expect(texts()).toContain("As mudanças ficam no histórico da propriedade.");
    expect(save.props.loadingLabel).toBe("Salvando…");
    // A barra fica fora da rolagem (FR-027).
    expect(
      renderer.root.findByType(ScrollView).findAll(
        (node) => node.type === Button && node.props.label === "Salvar alterações",
      ),
    ).toHaveLength(0);
    expect(select.label).toBe("O que editar");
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

  it("na seção Foto, os sinais de certo das orientações são verdes (PROP 05.33)", async () => {
    await render({ id: propertyWith("active").id });
    await openSection("photo");

    const checks = renderer.root.findAllByType(Icon).filter((icon) => icon.props.name === "check");

    expect(checks.map((icon) => icon.props.color)).toEqual(["#2E7D4F", "#2E7D4F", "#2E7D4F"]);
  });

  it("a seção Foto pede confirmação para remover; sem foto, avisa (cenário 7; PROP 05.46 e 05.47)", async () => {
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

    // PROP 05.43.
    expect(texts()).toContain(
      "Sem internet. Suas mudanças continuam aqui e podem ser salvas quando a internet voltar.",
    );
    expect(field("Nome da propriedade").props.value).toBe("Nome digitado");
  });
});

describe("edição em conflito e \"Ver alterações\" (SPEC-005, história 4, cenários 5 e 9)", () => {
  it("o 412 mostra o PROP 05.39 sem reenviar (cenário 5)", async () => {
    const property = propertyWith("active", 8);
    await render({ id: property.id });
    await saveAsAnotherPerson(property.id, { phone: "41988880002" });

    await act(async () => {
      field("Nome da propriedade").props.onChangeText("Nome meu");
    });
    await pressButton("Salvar alterações");

    expect(propertiesService.updateProperty).toHaveBeenCalledTimes(1);
    expect(openModalProps().title).toBe("Outra pessoa salvou antes de você");
    expect(openModalProps().primaryAction.label).toBe("Ver alterações");
    expect(openModalProps().secondaryAction.label).toBe("Carregar a versão mais nova");
  });

  it("\"Ver alterações\" abre o HIST 12.22 e \"Revisar\" mantém o digitado sobre a versão atual (cenário 9)", async () => {
    const property = propertyWith("active", 9);
    await render({ id: property.id });
    await saveAsAnotherPerson(property.id, { phone: "41988880002" });

    await act(async () => {
      field("Nome da propriedade").props.onChangeText("Nome meu");
    });
    await pressButton("Salvar alterações");
    await pressModal("primaryAction");
    // O `AppModal` fecha depois da ação.
    await act(async () => {
      openModalProps().onRequestClose();
    });

    expect(openModalProps()).toBeUndefined();
    expect(texts()).toEqual(expect.arrayContaining([
      "Ver alterações",
      "Campos que outra pessoa mudou depois que você abriu a edição.",
      "Telefone de contato",
      "Quando você abriu",
      "Versão atual",
      "(41) 98888-0002",
      "Escolha como continuar. Suas mudanças ainda não foram salvas.",
    ]));

    await pressButton("Revisar com a versão mais nova");
    expect(field("Nome da propriedade").props.value).toBe("Nome meu");

    await pressButton("Salvar alterações");

    expect(propertiesService.updateProperty).toHaveBeenCalledTimes(2);
    const [, input, { etag }] = propertiesService.updateProperty.mock.calls[1];
    expect(input).toEqual(expect.objectContaining({ name: "Nome meu", phone: "41988880002" }));
    expect(etag).not.toBe(propertiesService.updateProperty.mock.calls[0][2].etag);
    expect(texts()).toContain("Alterações salvas. O histórico da propriedade foi atualizado.");
  });

  it("\"descartar\", depois de confirmar, fecha a edição, e o detalhe mostra a versão atual (cenário 9; HIST 12.24)", async () => {
    const property = propertyWith("active", 10);
    await render({ id: property.id });
    await saveAsAnotherPerson(property.id, { name: `${property.name} (outra pessoa)` });

    await act(async () => {
      field("Nome da propriedade").props.onChangeText("Nome meu");
    });
    await pressButton("Salvar alterações");
    await pressModal("primaryAction");
    await pressButton("Descartar minhas alterações");

    expect(openModalProps().title).toBe("Descartar suas alterações?");
    await pressModal("primaryAction");

    const { router } = require("expo-router");
    expect(router.replace).toHaveBeenCalledWith(`/properties/${property.id}`);
    expect(propertiesService.updateProperty).toHaveBeenCalledTimes(1);
  });
});
