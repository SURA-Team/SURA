// SPEC-014, cenário 1.5 (FR-008): "Cancelar" sai sem pedir confirmação e
// mantém o rascunho, que é oferecido de novo.
jest.mock("expo-secure-store", () => require("../__fixtures__/draft-test-env").secureStoreMock);
jest.mock("expo-file-system", () => require("../__fixtures__/draft-test-env").fileSystemMock);
jest.mock("expo-crypto", () => require("../__fixtures__/draft-test-env").cryptoMock);
jest.mock(
  "../../../services/drafts/draft-config",
  () => require("../__fixtures__/draft-test-env").enabledConfigMock,
);

const React = require("react");
const { Alert } = require("react-native");
const { act, create } = require("react-test-renderer");
const env = require("../__fixtures__/draft-test-env");
const DraftTestForm = require("../__fixtures__/DraftTestForm").default;

beforeEach(() => env.resetDraftEnv());

async function mount(props = {}) {
  let renderer;
  await act(async () => {
    renderer = create(React.createElement(DraftTestForm, props));
  });
  await env.flush();
  return renderer;
}

function byTestId(renderer, testID) {
  return renderer.root.findAll((node) => node.props.testID === testID && typeof node.type !== "string")[0]
    ?? renderer.root.findByProps({ testID });
}

function textOf(renderer, testID) {
  const nodes = renderer.root.findAllByProps({ testID });
  if (nodes.length === 0) return null;
  return nodes[0].findAllByType(require("react-native").Text)
    .map((node) => [].concat(node.props.children).join(""))
    .join(" ") || [].concat(nodes[0].props.children).join("");
}

async function type(renderer, testID, value) {
  const input = byTestId(renderer, testID);
  await act(async () => input.props.onChangeText(value));
  await act(async () => input.props.onBlur());
  await env.flush();
}

async function press(renderer, testID) {
  await act(async () => byTestId(renderer, testID).props.onPress());
  await env.flush();
}

describe("Cancelar no formulário de teste", () => {
  it("cenário 1.5: sai sem confirmação e o rascunho é oferecido de novo", async () => {
    const alert = jest.spyOn(Alert, "alert");
    const onCancel = jest.fn();
    const first = await mount({ onCancel });
    await type(first, "name", "Hotel Blumenau");
    await type(first, "city", "Blumenau");
    expect(textOf(first, "badge")).toBe("Rascunho salvo");

    await press(first, "cancel");
    await act(async () => first.unmount());

    expect(onCancel).toHaveBeenCalledTimes(1);
    expect(alert).not.toHaveBeenCalled();
    expect(env.storedDraft("u-1", "property").values).toEqual({
      name: "Hotel Blumenau",
      city: "Blumenau",
    });

    const second = await mount();
    expect(second.root.findAllByProps({ testID: "offer" })).not.toHaveLength(0);
    expect(textOf(second, "offer")).toContain('"Hotel Blumenau"');

    await press(second, "accept");
    expect(byTestId(second, "name").props.value).toBe("Hotel Blumenau");
    expect(byTestId(second, "city").props.value).toBe("Blumenau");
    alert.mockRestore();
  });

  it("enviar com sucesso apaga o rascunho (FR-010)", async () => {
    const form = await mount({ onSubmit: async () => true });
    await type(form, "name", "Hotel Blumenau");

    await press(form, "submit");

    expect(env.storedDraft("u-1", "property")).toBeNull();
  });

  it("envio que falha mantém o rascunho (FR-010; PROP 14.08)", async () => {
    const form = await mount({ onSubmit: async () => false });
    await type(form, "name", "Hotel Blumenau");

    await press(form, "submit");

    expect(env.storedDraft("u-1", "property").values).toEqual({ name: "Hotel Blumenau" });
  });
});
