// Endereço da propriedade pelo CEP no modo real (SPEC-005, história 2; seção
// 5.2.1 da especificação de UX/UI), com o cliente HTTP simulado: o CEP completo
// chama `GET /properties/address-lookup`, do Serviço de Estrutura Organizacional
// (DOC-058 e ADR-027), o resultado preenche e bloqueia os campos, o CEP não
// encontrado e o servidor indisponível liberam o preenchimento manual, e só a
// consulta mais recente vale.
process.env.EXPO_PUBLIC_USE_MOCKS = "false";

jest.mock("@/services/http/client", () => ({ apiRequest: jest.fn() }));
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/hooks/useHardwareBack", () => () => {});

const React = require("react");
const { act, create } = require("react-test-renderer");
const { apiRequest } = require("@/services/http/client");
const { ApiRequestError } = require("@/services/http/errors");
const PropertyEditForm = require("@/features/properties/components/PropertyEditForm").default;
const Icon = require("@/components/ui/Icon").default;
const TextField = require("@/components/ui/TextField").default;
const { STATE_OPTIONS } = require("@/services/mocks/fixtures/property-form-fixtures");
const {
  INITIAL_PROPERTY_FORM_VALUES,
  toPropertyUpdateInput,
} = require("@/features/properties/property-form-model");

const SAVED = Object.freeze({
  ...INITIAL_PROPERTY_FORM_VALUES,
  name: "Hotel Curitiba",
  type: "hotel",
  document: "46.905.193/0001-20",
  status: "active",
  zipCode: "80420-100",
  stateCode: "PR",
  city: "Curitiba",
  street: "Rua Bento Viana",
  number: "1250",
  district: "Batel",
  managers: [{ id: "manager-ana-prado", name: "Ana Prado", primary: true }],
});

const FOUND = Object.freeze({
  postalCode: "01310100",
  street: "Avenida Paulista",
  district: "Bela Vista",
  city: "São Paulo",
  stateCode: "SP",
});

function notFound() {
  return new ApiRequestError("Não encontrado", { status: 404, code: "ADDRESS_NOT_FOUND" });
}

let renderer;
let onSubmit;

async function render() {
  onSubmit = jest.fn().mockResolvedValue();
  await act(async () => {
    renderer = create(
      React.createElement(PropertyEditForm, {
        options: { states: STATE_OPTIONS, types: [] },
        savedValues: SAVED,
        section: "address",
        onSectionChange: jest.fn(),
        onSubmit,
        onCancel: jest.fn(),
      }),
    );
  });
}

function field(label) {
  return renderer.root.find((node) => node.type === TextField && node.props.label === label);
}

async function type(label, value) {
  await act(async () => {
    field(label).props.onChangeText(value);
  });
}

function saveButton() {
  return renderer.root.find(
    (node) => node.props.label === "Salvar alterações" && typeof node.props.onPress === "function",
  );
}

beforeEach(() => {
  apiRequest.mockReset();
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
});

describe("endereço da propriedade pelo CEP", () => {
  it("abrir a seção não consulta o CEP e separa o endereço gravado", async () => {
    await render();

    expect(apiRequest).not.toHaveBeenCalled();
    expect(field("Logradouro").props.value).toBe("Rua Bento Viana");
    expect(field("Número").props.value).toBe("1250");
  });

  it("não consulta CEP incompleto, aponta o erro e desabilita \"Salvar alterações\" (cenário 4)", async () => {
    await render();
    await type("CEP", "01310");

    expect(apiRequest).not.toHaveBeenCalled();
    expect(field("CEP").props.error).toBe("Confira o CEP: são 8 números.");
    expect(saveButton().props.disabled).toBe(true);
  });

  it("sessão recusada não apaga o endereço nem diz que o CEP não existe", async () => {
    apiRequest.mockRejectedValue(
      new ApiRequestError("Sessão", { status: 401, code: "AUTH_ACCESS_TOKEN_FAILED" }),
    );
    await render();
    await type("CEP", "01310100");

    expect(field("Logradouro").props.value).toBe("Rua Bento Viana");
    expect(field("Número").props.value).toBe("1250");
    expect(field("CEP").props.error).toBeUndefined();
  });

  it("logradouro e bairro que o CEP novo não traz não ficam do endereço anterior", async () => {
    apiRequest.mockResolvedValue({ postalCode: "89990000", street: "", district: "", city: "Cidade X", stateCode: "SC" });
    await render();
    await type("CEP", "89990000");

    expect(field("Cidade").props.value).toBe("Cidade X");
    expect(field("Logradouro").props.value).toBe("");
    expect(field("Bairro").props.value).toBe("");
    expect(field("Logradouro").props.locked).toBeFalsy();
  });

  it("consulta o CEP completo, preenche e bloqueia os campos encontrados (cenário 1)", async () => {
    apiRequest.mockResolvedValue(FOUND);
    await render();
    await type("CEP", "01310100");

    expect(apiRequest).toHaveBeenCalledWith("/properties/address-lookup?postalCode=01310-100", {
      authenticated: true,
    });
    expect(apiRequest).not.toHaveBeenCalledWith(
      expect.stringContaining("/users/address-lookup"),
      expect.anything(),
    );
    expect(field("CEP").props.hint).toBe("Endereço encontrado");
    // Com ícone e cor, como no autocadastro (USR 03.2 e 03.12).
    expect(field("CEP").props.hintTone).toBe("success");
    // Com o círculo do Figma (PROP 05.07; AJUSTE-002).
    expect(field("CEP").findAllByType(Icon).map((icon) => icon.props.name)).toContain(
      "check-circle",
    );
    expect(field("Estado").props).toEqual(expect.objectContaining({ locked: true, value: "SP — São Paulo" }));
    expect(field("Cidade").props).toEqual(expect.objectContaining({ locked: true, value: "São Paulo" }));
    expect(field("Logradouro").props).toEqual(
      expect.objectContaining({ locked: true, value: "Avenida Paulista" }),
    );
    expect(field("Bairro").props).toEqual(expect.objectContaining({ locked: true, value: "Bela Vista" }));
    expect(field("Número").props.locked).toBeFalsy();
    expect(field("Complemento").props.locked).toBeFalsy();
  });

  it("desabilita \"Salvar alterações\" enquanto a consulta não volta (cenário 2)", async () => {
    let answer;
    apiRequest.mockReturnValue(new Promise((resolve) => (answer = resolve)));
    await render();
    await type("CEP", "01310100");

    expect(field("CEP").props.hint).toBe("Buscando o endereço…");
    // Com ícone e cor, como no autocadastro (USR 03.2 e 03.12).
    expect(field("CEP").props.hintTone).toBe("info");
    expect(saveButton().props.disabled).toBe(true);

    await act(async () => answer(FOUND));

    expect(saveButton().props.disabled).toBe(false);
  });

  it("com `ADDRESS_NOT_FOUND`, avisa e libera o preenchimento manual (cenário 3)", async () => {
    apiRequest.mockRejectedValue(notFound());
    await render();
    await type("CEP", "99999999");

    expect(field("CEP").props).toEqual(
      expect.objectContaining({
        error: "CEP não encontrado. Preencha o endereço abaixo.",
        errorTone: "warning",
      }),
    );
    expect(field("Logradouro").props).toEqual(expect.objectContaining({ locked: false, value: "" }));
    expect(field("Cidade").props.value).toBe("");
  });

  it("com o servidor indisponível, o preenchimento manual segue até salvar", async () => {
    apiRequest.mockRejectedValue(
      new ApiRequestError("Indisponível", { status: 503, code: "SERVICE_UNAVAILABLE" }),
    );
    await render();
    await type("CEP", "99999999");
    // Aviso próprio da busca indisponível, sem dizer que o CEP não existe.
    expect(field("CEP").props).toEqual(
      expect.objectContaining({
        error: "Não foi possível buscar o endereço agora. Preencha abaixo.",
        errorTone: "warning",
      }),
    );
    await act(async () => {
      renderer.root
        .find((node) => node.props.label === "Estado" && typeof node.props.onChange === "function")
        .props.onChange("SC");
    });
    await type("Cidade", "Joinville");
    await type("Logradouro", "Rua do Príncipe");
    await type("Número", "330");
    await act(async () => {
      await saveButton().props.onPress();
    });

    expect(onSubmit).toHaveBeenCalledTimes(1);
    expect(toPropertyUpdateInput(onSubmit.mock.calls[0][0])).toEqual(
      expect.objectContaining({
        zipCode: "99999999",
        stateCode: "SC",
        city: "Joinville",
        addressLine: "Rua do Príncipe, 330",
      }),
    );
  });

  it("descarta a resposta de um CEP que já foi trocado", async () => {
    const answers = [];
    apiRequest.mockImplementation(() => new Promise((resolve) => answers.push(resolve)));
    await render();
    await type("CEP", "01310100");
    await type("CEP", "80010000");

    await act(async () =>
      answers[1]({ postalCode: "80010000", street: "Rua XV de Novembro", district: "Centro", city: "Curitiba", stateCode: "PR" }),
    );
    await act(async () => answers[0](FOUND));

    expect(field("Logradouro").props.value).toBe("Rua XV de Novembro");
    expect(field("Cidade").props.value).toBe("Curitiba");
  });
});
