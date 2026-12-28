// Lista dos colaboradores vinculados à propriedade (SPEC-018, T013 e T042;
// cenários 1.1, 1.2, 4.1 e 4.2; PROP 18.01 a 18.03). Nenhuma chamada de rede acontece.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: { id: "user-1", roles: ["admin"] }, params: { id: "property-4" } };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => false },
    Stack: { Screen: () => null },
    useFocusEffect: (effect) => useEffect(effect, [effect]),
    useLocalSearchParams: () => mockSession.params,
    usePreventRemove: () => {},
  };
});
jest.mock("expo-image", () => ({ Image: "ExpoImage" }));
jest.mock("@/components/layout/KeyboardAwareScrollView", () => {
  const { View } = require("react-native");
  return ({ children }) => require("react").createElement(View, null, children);
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));
// A espera da busca é do hook, que tem o próprio teste.
jest.mock("@/hooks/useDebouncedValue", () => (value) => value);

const React = require("react");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const Button = require("@/components/ui/Button").default;
const SearchField = require("@/components/ui/SearchField").default;
const propertiesService = require("@/services/properties/properties-service");
const { countPropertyLinks, resetUsersMock } = require("@/services/users/users-service.mock");
const CollaboratorsScreen = require("../../../app/properties/[id]/collaborators").default;

const TOTAL = 23;
let renderer;

function person(index, overrides = {}) {
  return {
    id: `user-${index}`,
    name: `Pessoa ${index}`,
    sector: { id: "sector-1", name: "Recepção" },
    jobTitle: { id: "jt-1", name: "Recepcionista" },
    ...overrides,
  };
}

/**
 * Serve `people` em páginas, com a busca no nome, como o servidor. A contagem de
 * convites só vem na primeira página sem busca.
 */
function serve(
  people = Array.from({ length: TOTAL }, (_, index) => person(index + 1)),
  pendingInvitationsCount,
) {
  return jest
    .spyOn(propertiesService, "listPropertyLinkedUsers")
    .mockImplementation(async (_, { page, pageSize, search }) => {
      const found = people.filter((item) => !search || item.name?.includes(search));
      return {
        items: found.slice((page - 1) * pageSize, page * pageSize),
        pagination: {
          page,
          pageSize,
          totalItems: found.length,
          totalPages: Math.max(1, Math.ceil(found.length / pageSize)),
        },
        ...(page === 1 && !search ? { pendingInvitationsCount } : null),
      };
    });
}

async function render() {
  await act(async () => {
    renderer = create(React.createElement(CollaboratorsScreen));
  });
  await act(async () => {});
}

function texts() {
  return renderer.root
    .findAll((node) => typeof node.type === "string" && typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function button(prefix) {
  return renderer.root.findAll(
    (node) => node.type === Button && String(node.props.label).startsWith(prefix),
  )[0];
}

function checkbox(name) {
  return renderer.root.findAll(
    (node) =>
      node.props.accessibilityRole === "checkbox" &&
      node.props.accessibilityLabel?.startsWith(`${name},`) &&
      typeof node.props.onPress === "function",
  )[0];
}

async function press(node) {
  await act(async () => {
    await node.props.onPress();
  });
}

async function search(value) {
  await act(async () => {
    renderer.root.findByType(SearchField).props.onChangeText(value);
  });
  await act(async () => {});
}

beforeEach(() => {
  jest.spyOn(propertiesService, "getProperty").mockResolvedValue({
    property: { id: "property-4", name: "Hotel Praia Grande" },
  });
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
  jest.clearAllMocks();
});

describe("lista (cenário 1.1)", () => {
  it("mostra o total, a orientação, o nome, o cargo, o setor e as caixas", async () => {
    const list = serve();
    await render();

    expect(list).toHaveBeenCalledWith(
      "property-4",
      { page: 1, pageSize: 10, search: "" },
      { roles: ["admin"], userId: "user-1" },
    );
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Colaboradores vinculados",
        "Hotel Praia Grande tem 23 colaboradores ativos. Para inativar, transfira todos para outra propriedade.",
        "Marque quem será transferido. A propriedade só pode ser inativada quando não restar ninguém.",
        "0 de 23 selecionados",
        "Pessoa 1",
        "Recepcionista · Recepção",
      ]),
    );
    expect(checkbox("Pessoa 1").props.accessibilityState).toEqual({ checked: false });
  });

  it("não tem \"Selecionar todos\" (DEC-075 q4)", async () => {
    serve();
    await render();

    expect(texts().some((text) => /selecionar todos/i.test(text))).toBe(false);
  });

  it("quem não fez o autocadastro aparece como \"Cadastro pendente\", com o cargo e o setor", async () => {
    serve([person(1, { name: undefined })]);
    await render();

    expect(texts()).toEqual(expect.arrayContaining(["Cadastro pendente", "Recepcionista · Recepção"]));
    expect(texts()).toContain(
      "Hotel Praia Grande tem 1 colaborador ativo. Para inativar, transfira todos para outra propriedade.",
    );
  });

  it("sem o nome da propriedade, a lista funciona com a orientação", async () => {
    propertiesService.getProperty.mockRejectedValue(new Error("falha"));
    serve();
    await render();

    expect(texts()).toContain("Para inativar, transfira todos para outra propriedade.");
    expect(texts()).toContain("Pessoa 1");
  });

  it("pagina de 10 em 10 com \"Mostrar mais\"", async () => {
    serve();
    await render();
    expect(texts()).toContain("Mostrando 1–10 de 23 colaboradores");
    expect(texts()).not.toContain("Pessoa 11");

    await press(button("Mostrar mais"));
    expect(texts()).toContain("Mostrando 1–20 de 23 colaboradores");
    expect(button("Mostrar mais").props.label).toBe("Mostrar mais 3");

    await press(button("Mostrar mais"));
    expect(texts()).toContain("Pessoa 23");
    expect(button("Mostrar mais")).toBeUndefined();
  });
});

describe("seleção", () => {
  it("\"N de M selecionados\" acompanha as caixas", async () => {
    serve();
    await render();

    await press(checkbox("Pessoa 2"));
    expect(texts()).toContain("1 de 23 selecionado");
    await press(checkbox("Pessoa 3"));
    expect(texts()).toContain("2 de 23 selecionados");
    expect(checkbox("Pessoa 3").props.accessibilityState).toEqual({ checked: true });
    await press(checkbox("Pessoa 2"));
    expect(texts()).toContain("1 de 23 selecionado");
  });

  it("continua ao paginar e ao buscar, com o total sem a busca (PROP 18.03)", async () => {
    const list = serve();
    await render();
    await press(checkbox("Pessoa 2"));
    await press(button("Mostrar mais"));
    await press(checkbox("Pessoa 15"));

    await search("Pessoa 23");
    expect(list).toHaveBeenLastCalledWith(
      "property-4",
      { page: 1, pageSize: 10, search: "Pessoa 23" },
      expect.anything(),
    );
    expect(texts()).toContain("2 de 23 selecionados");
    expect(texts()).toContain("Mostrando 1 de 1 colaborador");
    await press(checkbox("Pessoa 23"));
    expect(button("Transferir").props.label).toBe("Transferir (3)");

    await search("");
    expect(checkbox("Pessoa 2").props.accessibilityState).toEqual({ checked: true });
    expect(texts()).toContain("3 de 23 selecionados");
  });

  it("sem ninguém marcado, Transferir não avança (cenário 1.2)", async () => {
    serve();
    await render();

    expect(button("Transferir").props).toMatchObject({ label: "Transferir", disabled: true });

    await press(checkbox("Pessoa 1"));
    expect(button("Transferir").props).toMatchObject({ label: "Transferir (1)", disabled: false });
  });
});

describe("convites pendentes (cenários 4.1 e 4.2; DEC-075 q2)", () => {
  const WARNING = "Convites não são transferidos. Serão cancelados ao inativar a propriedade.";

  it("no mock, ficam fora da lista, da seleção e do \"M\", com a quantidade e o aviso", async () => {
    resetUsersMock();
    const { linkedUsersCount, pendingInvitationsCount } = countPropertyLinks("property-4");
    expect(pendingInvitationsCount).toBeGreaterThan(0);
    await render();
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 20));
    });

    expect(texts()).toEqual(
      expect.arrayContaining([
        `0 de ${linkedUsersCount} selecionados`,
        `Convites pendentes (${pendingInvitationsCount})`,
        WARNING,
      ]),
    );
    const boxes = renderer.root.findAll(
      (node) => typeof node.type === "string" && node.props.accessibilityRole === "checkbox",
    );
    expect(boxes).toHaveLength(linkedUsersCount);
    // Só a quantidade: nenhum e-mail de convidado na tela (D5).
    expect(texts().some((text) => text.includes("@"))).toBe(false);
  });

  it("na busca, o bloco sai, e volta ao limpar a busca (PROP 18.03)", async () => {
    serve(undefined, 2);
    await render();
    await search("Pessoa 23");

    expect(texts()).toContain("Pessoa 23");
    expect(texts()).not.toContain("Convites pendentes (2)");

    await search("");

    expect(texts()).toContain("Convites pendentes (2)");
  });

  it.each([undefined, 0])("com a contagem %p, não há bloco", async (count) => {
    serve(undefined, count);
    await render();

    expect(texts()).toContain("Pessoa 1");
    expect(texts()).not.toContain(WARNING);
  });

  it("com convites e nenhum colaborador, vale o estado vazio (PROP 18.05)", async () => {
    serve([], 2);
    await render();

    expect(texts()).toContain("Nenhum colaborador nesta propriedade");
    expect(texts()).not.toContain(WARNING);
    expect(button("Transferir").props.disabled).toBe(true);
  });
});

it("\"Voltar\" leva ao detalhe da propriedade", async () => {
  serve();
  await render();

  await press(button("Voltar"));

  expect(router.replace).toHaveBeenCalledWith("/properties/property-4");
});
