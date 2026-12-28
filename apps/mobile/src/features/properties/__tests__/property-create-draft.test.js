// Rascunho no cadastro de propriedade (SPEC-041; DEC-127 e DEC-129): só os
// dados da propriedade vão para o aparelho, com o aviso, o selo e as faixas da
// SPEC-014 (PROP 14.01 a 14.10).
jest.mock("expo-secure-store", () => require("@/features/drafts/__fixtures__/draft-test-env").secureStoreMock);
jest.mock("expo-file-system", () => require("@/features/drafts/__fixtures__/draft-test-env").fileSystemMock);
jest.mock("expo-crypto", () => require("@/features/drafts/__fixtures__/draft-test-env").cryptoMock);
jest.mock("expo-network", () => ({
  getNetworkStateAsync: jest.fn(async () => ({ isConnected: true, isInternetReachable: true })),
  addNetworkStateListener: jest.fn(() => ({ remove: jest.fn() })),
}));
jest.mock("expo-router", () => ({
  router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => false },
  useFocusEffect: () => {},
}));
jest.mock("expo-image", () => ({ Image: "ExpoImage" }));
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/components/layout/KeyboardAwareScrollView", () => {
  const React = require("react");
  const { View } = require("react-native");
  return React.forwardRef(function MockScrollView({ children }, ref) {
    React.useImperativeHandle(ref, () => ({ scrollTo: jest.fn() }));
    return React.createElement(View, null, children);
  });
});

jest.setTimeout(20000);

const React = require("react");
const { act, create } = require("react-test-renderer");
const Network = require("expo-network");
const env = require("@/features/drafts/__fixtures__/draft-test-env");
const PropertyForm = require("@/features/properties/components/PropertyForm").default;
const PropertyDataStep = require("@/features/properties/components/PropertyDataStep").default;
const DraftOfferCard = require("@/features/drafts/components/DraftOfferCard").default;
const DraftSavedBadge = require("@/features/drafts/components/DraftSavedBadge").default;
const DraftOfflineBanner = require("@/features/drafts/components/DraftOfflineBanner").default;
const InlineAlert = require("@/components/ui/InlineAlert").default;
const StepProgress = require("@/components/ui/StepProgress").default;
const Button = require("@/components/ui/Button").default;
const Toast = require("@/components/ui/Toast").default;
const TextField = require("@/components/ui/TextField").default;
const { DISCARDED, SUBMIT_FAILED } = require("@/features/drafts/draft-messages");
const { INITIAL_PROPERTY_FORM_VALUES } = require("@/features/properties/property-form-model");

const OPTIONS = {
  types: [{ value: "hotel", label: "Hotel" }],
  states: [{ value: "PR", label: "Paraná" }],
};

const VALID_VALUES = {
  ...INITIAL_PROPERTY_FORM_VALUES,
  name: "Hotel Joinville",
  type: "hotel",
  document: "11.222.333/0001-81",
  zipCode: "80420-100",
  stateCode: "PR",
  city: "Curitiba",
  street: "Rua Bento Viana",
  managers: [{ id: "p-1", name: "Marina", primary: true }],
};

let renderer;

async function render(props = {}) {
  await act(async () => {
    renderer = create(
      React.createElement(PropertyForm, {
        draftUserId: "u-1",
        onSubmit: jest.fn(async () => true),
        onCancel: jest.fn(),
        options: OPTIONS,
        ...props,
      }),
    );
  });
  await env.flush();
}

function dataStep() {
  return renderer.root.findByType(PropertyDataStep).props;
}

function field(label) {
  return renderer.root.find((node) => node.type === TextField && node.props.label === label).props;
}

async function type(label, value) {
  await act(async () => field(label).onChangeText(value));
  await act(async () => field(label).onBlur());
  await env.flush();
}

function stored() {
  return env.storedDraft("u-1", "property");
}

beforeEach(() => env.resetDraftEnv());

afterEach(async () => {
  await act(async () => renderer?.unmount());
  await env.unmountAll();
  jest.clearAllMocks();
});

describe("o que entra no rascunho (DEC-127)", () => {
  it("nome e CNPJ são gravados ao sair do campo, e o selo aparece (PROP 14.06)", async () => {
    await render();
    expect(renderer.root.findAllByType(DraftSavedBadge)).toHaveLength(0);

    await type("Nome da propriedade", "Hotel Joinville");
    await type("CNPJ", "11222333000181");

    expect(stored().values).toEqual({ name: "Hotel Joinville", document: "11.222.333/0001-81" });
    expect(renderer.root.findAllByType(DraftSavedBadge)).toHaveLength(1);
  });

  it("o tipo é gravado ao ser escolhido, e o endereço da busca do CEP ao chegar (FR-004)", async () => {
    await render();

    await act(async () => dataStep().onChange("type", "hotel"));
    await act(async () =>
      dataStep().onChange({ street: "Rua Bento Viana", district: "Batel", city: "Curitiba", stateCode: "PR" }),
    );
    await env.flush();

    expect(stored().values).toEqual({
      type: "hotel",
      street: "Rua Bento Viana",
      district: "Batel",
      city: "Curitiba",
      stateCode: "PR",
    });
  });

  it("contato, responsáveis, observações e foto nunca vão para o aparelho (DEC-127 q2)", async () => {
    await render();

    await act(async () => {
      dataStep().onChange("phone", "(41) 99999-0000");
      dataStep().onChange("email", "contato@exemplo.com");
      dataStep().onChange("notes", "Falar com a Marina");
      dataStep().onChange({ managers: [{ id: "p-1", name: "Marina", primary: true }] });
      dataStep().onChange({ photo: { fileId: "f-1", uri: "file:///foto.jpg" }, photoDescription: "Fachada" });
    });
    ["phone", "email", "notes", "managers", "photo", "photoDescription"].forEach((name) =>
      dataStep().onFieldBlur(name),
    );
    await type("Nome da propriedade", "Hotel Joinville");

    expect(stored().values).toEqual({ name: "Hotel Joinville" });
    expect(stored().attachments).toEqual([]);
  });
});

describe("retomar o cadastro", () => {
  // Uma hora atrás: dentro dos 7 dias de validade.
  const SAVED_AT = new Date(Date.now() - 60 * 60 * 1000);
  const pad = (number) => String(number).padStart(2, "0");
  const WHEN = `${pad(SAVED_AT.getDate())}/${pad(SAVED_AT.getMonth() + 1)}/${SAVED_AT.getFullYear()}, às ${pad(SAVED_AT.getHours())}:${pad(SAVED_AT.getMinutes())}`;

  function saveDraft(values, label = values.name ?? null) {
    env.writeStoredDraft({
      formType: "property",
      userId: "u-1",
      updatedAt: SAVED_AT.getTime(),
      label,
      values,
      attachments: [],
    });
  }

  it("abre vazio com o aviso, sem o selo, e aceitar devolve os campos com o selo (PROP 14.01 e 14.03)", async () => {
    saveDraft({ name: "Hotel Joinville", document: "11.222.333/0001-81", city: "Curitiba" });
    await render();

    const card = renderer.root.findByType(DraftOfferCard).props;
    expect(card.body).toBe(
      `Encontramos um rascunho da propriedade "Hotel Joinville", salvo neste celular em ${WHEN}.`,
    );
    expect(field("Nome da propriedade").value).toBe("");
    expect(renderer.root.findAllByType(DraftSavedBadge)).toHaveLength(0);

    await act(async () => card.onAccept());
    await env.flush();

    expect(field("Nome da propriedade").value).toBe("Hotel Joinville");
    expect(field("CNPJ").value).toBe("11.222.333/0001-81");
    expect(renderer.root.findAllByType(DraftOfferCard)).toHaveLength(0);
    expect(renderer.root.findAllByType(DraftSavedBadge)).toHaveLength(1);
  });

  it("sem nome, o aviso não mostra aspas vazias (DEC-129)", async () => {
    saveDraft({ document: "11.222.333/0001-81" }, null);
    await render();

    expect(renderer.root.findByType(DraftOfferCard).props.body).toBe(
      `Encontramos um rascunho de propriedade, salvo neste celular em ${WHEN}.`,
    );
  });

  it("preencher qualquer campo com o aviso aberto descarta o rascunho, mesmo fora dele (FR-006; PROP 14.04)", async () => {
    saveDraft({ name: "Hotel Joinville" });
    await render();

    await act(async () => dataStep().onChange("phone", "4"));
    await env.flush();

    expect(stored()).toBeNull();
    expect(renderer.root.findAllByType(DraftOfferCard)).toHaveLength(0);
    expect(renderer.root.findByType(Toast).props.message).toBe(DISCARDED);
  });
});

describe("cancelar, concluir e falhar", () => {
  function pressButton(label) {
    const button = renderer.root.find((node) => node.type === Button && node.props.label === label);
    return act(async () => button.props.onPress());
  }

  it("\"Cancelar\" informa se há campos fora do rascunho preenchidos (DEC-129)", async () => {
    const onCancel = jest.fn();
    await render({ onCancel });

    await type("Nome da propriedade", "Hotel Joinville");
    await pressButton("Cancelar");
    expect(onCancel).toHaveBeenLastCalledWith({ hasDraft: true, hasFieldsOutsideDraft: false });
    expect(stored().values).toEqual({ name: "Hotel Joinville" });

    await act(async () => dataStep().onChange("email", "contato@exemplo.com"));
    await pressButton("Cancelar");
    expect(onCancel).toHaveBeenLastCalledWith({ hasDraft: true, hasFieldsOutsideDraft: true });
  });

  async function submit(onSubmit) {
    await render({ initialValues: VALID_VALUES, onSubmit });
    await type("Nome da propriedade", "Hotel Joinville Centro");
    await act(async () => renderer.root.findByType(StepProgress).props.onStepPress(3));
    await pressButton("Cadastrar propriedade");
    await env.flush();
  }

  it("o rascunho é apagado quando o servidor confirma o cadastro (FR-008)", async () => {
    await submit(jest.fn(async () => true));

    expect(stored()).toBeNull();
  });

  it("sem a confirmação do servidor, o rascunho fica", async () => {
    await submit(jest.fn(async () => undefined));

    expect(stored().values).toEqual({ name: "Hotel Joinville Centro" });
  });

  it("o envio que falha mantém o rascunho e mostra a faixa do PROP 14.08", async () => {
    await submit(jest.fn(async () => {
      throw new Error("falhou");
    }));

    expect(stored().values).toEqual({ name: "Hotel Joinville Centro" });
    const alert = renderer.root
      .findAllByType(InlineAlert)
      .find((node) => node.props.title === SUBMIT_FAILED);
    expect(alert.props.action.label).toBe("Tentar novamente");
  });
});

describe("sem internet e sem rascunho", () => {
  it("mostra a faixa do PROP 14.10 quando o aparelho está sem conexão", async () => {
    Network.getNetworkStateAsync.mockResolvedValueOnce({ isConnected: false, isInternetReachable: false });
    await render();

    expect(renderer.root.findAllByType(DraftOfflineBanner)).toHaveLength(1);
  });

  it("sem usuário, o formulário não lê nem grava rascunho", async () => {
    await render({ draftUserId: null });

    await type("Nome da propriedade", "Hotel Joinville");

    expect(stored()).toBeNull();
    expect(renderer.root.findAllByType(DraftSavedBadge)).toHaveLength(0);
  });
});
