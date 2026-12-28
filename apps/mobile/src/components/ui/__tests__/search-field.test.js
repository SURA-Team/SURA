// Altura e largura do `SearchField` (AJUSTE-020): sozinho numa coluna, ele tem 48 de
// altura; ao lado de um botão, é a linha que manda ele crescer.
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
// O controle usa o Reanimated, que não roda no Jest.
jest.mock("@/components/ui/SegmentedControl", () => ({
  __esModule: true,
  ...jest.requireActual("@/components/ui/SegmentedControl/tones"),
  default: () => null,
}));

const React = require("react");
const { StyleSheet } = require("react-native");
const { act, create } = require("react-test-renderer");
const SearchField = require("@/components/ui/SearchField").default;
const SearchFilterBar = require("@/components/ui/SearchFilterBar").default;
const {
  SEARCH_FILTER_APPEARANCES,
  SEARCH_FILTER_VARIANTS,
} = require("@/components/ui/SearchFilterBar");
const GrantForm = require("@/features/files/components/GrantForm").default;
const PropertyManagersSheet =
  require("@/features/properties/components/PropertyManagersSheet").default;
const { TransferSearchField } = require("@/features/properties/components/TransferParts");
const UserSearchBar = require("@/features/users/components/UserSearchBar").default;

let renderer;

function render(element) {
  act(() => {
    renderer = create(element);
  });
}

/** Estilo da moldura do campo, já com o que a tela passou. */
function boxStyle() {
  const [box] = renderer.root.findByType(SearchField).children;
  return StyleSheet.flatten(box.props.style);
}

/** O campo não encolhe com o conteúdo da coluna: a altura é a dele. */
function expectOwnHeight(height) {
  const style = boxStyle();

  expect(style.height).toBe(height);
  expect(style).not.toHaveProperty("flex");
  expect(style).not.toHaveProperty("flexGrow");
  expect(style).not.toHaveProperty("flexShrink");
  expect(style).not.toHaveProperty("flexBasis");
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
});

describe("SearchField numa coluna", () => {
  it("nasce com 48 de altura, sem crescer nem encolher", () => {
    render(<SearchField placeholder="Buscar em Contratos" />);
    expectOwnHeight(48);
  });

  it("aparece inteiro em \"Adicionar responsáveis\" (PROP 13.02)", () => {
    render(
      <PropertyManagersSheet
        initialItems={[{ id: "manager-ana-prado", name: "Ana Prado" }]}
        onClose={() => {}}
        onConfirm={() => {}}
        onSearch={() => Promise.resolve([])}
        visible
      />,
    );
    expectOwnHeight(48);
    expect(boxStyle().borderRadius).toBe(12);
  });

  it("aparece inteiro em \"Dar acesso\" (ARQ 02.22)", () => {
    render(
      <GrantForm
        onClose={() => {}}
        onConfirm={() => {}}
        onPerson={() => {}}
        options={{ roles: [], properties: [], sectors: [] }}
        targetName="Contratos"
        visible
      />,
    );
    expectOwnHeight(48);
  });
});

describe("SearchField ao lado de um botão", () => {
  it.each([
    ["padrão", {}],
    ["pílula dos cargos", { appearance: SEARCH_FILTER_APPEARANCES.PILL }],
    ["pílula das propriedades", { variant: SEARCH_FILTER_VARIANTS.PILL }],
  ])("ocupa o que sobra da linha com \"Filtros\" (%s)", (_name, props) => {
    render(<SearchFilterBar onFilterPress={() => {}} {...props} />);
    expect(boxStyle()).toMatchObject({ flex: 1, minWidth: 0, height: 48 });
  });

  it("ocupa o que sobra da linha na lista de usuários", () => {
    render(<UserSearchBar filtersLabel="Filtros" onChangeText={() => {}} value="" />);
    expect(boxStyle()).toMatchObject({ flex: 1, minWidth: 0, height: 48 });
  });

  it("ocupa a linha na transferência de colaboradores", () => {
    render(
      <TransferSearchField
        list={{ search: "", setSearch: () => {}, clearSearch: () => {} }}
        placeholder="Buscar por nome"
      />,
    );
    expect(boxStyle()).toMatchObject({ flex: 1, minWidth: 0, height: 48 });
  });
});
