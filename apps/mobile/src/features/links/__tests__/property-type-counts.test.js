// SPEC-011, história 3 (VINC 11.01, 11.02 e 11.04): a quantidade de
// propriedades de cada tipo em Vínculos, com e sem o número (DEC-067 q2).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => false },
    usePathname: () => "/links",
    useFocusEffect: (effect) => useEffect(effect, [effect]),
    useLocalSearchParams: () => ({}),
  };
});
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/components/layout/KeyboardAwareScrollView", () => {
  const { View } = require("react-native");
  return ({ children }) => require("react").createElement(View, null, children);
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => {
  const user = { id: "user-admin", roles: ["admin"] };
  return () => ({ user });
});

const React = require("react");
const { act, create } = require("react-test-renderer");
const { sectorJobTitlesRemovalDialog, typeSectorsScopeDialog } = require("../link-dialogs");
const { MOCK_PROPERTIES } = require("@/services/mocks/fixtures/properties-fixtures");
const { getPropertyTypeSectors } = require("@/services/sectors/sectors-service");
const LinkCard = require("@/features/links/components/LinkCard").default;
const TypeChoiceScreen = require("../../../app/links/properties/index").default;

let renderer;

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
});

const countOfType = (type) => MOCK_PROPERTIES.filter((property) => property.type === type).length;

describe("quantidade de propriedades do tipo", () => {
  it("a consulta do tipo conta ativas e inativas (cenário 3.1; DEC-067 q1)", async () => {
    const result = await getPropertyTypeSectors("hotel");

    expect(result.propertiesCount).toBe(countOfType("hotel"));
  });

  it("a escolha do tipo mostra \"N propriedades · M setores\" (VINC 11.01)", async () => {
    await act(async () => {
      renderer = create(React.createElement(TypeChoiceScreen));
    });
    await act(async () => {});
    const { sectors } = await getPropertyTypeSectors("hotel");
    const metas = renderer.root.findAllByType(LinkCard).map((card) => card.props.meta);

    expect(metas).toContain(`${countOfType("hotel")} propriedades · ${sectors.length} setores`);
  });

  it("o aviso de alcance diz quantas propriedades mudam (VINC 11.02)", () => {
    expect(typeSectorsScopeDialog("Hotéis", { propertiesCount: 8 }, jest.fn()).description).toBe(
      "Os setores marcados passam a valer nas 8 propriedades do tipo Hotéis.",
    );
    expect(typeSectorsScopeDialog("Sede", { propertiesCount: 1 }, jest.fn()).description).toBe(
      "Os setores marcados passam a valer na única propriedade do tipo Sede.",
    );
  });

  it("sem setor saindo nem convite, o aviso não leva a caixa de efeitos (VINC 11.02; AJUSTE-034)", () => {
    expect(typeSectorsScopeDialog("Hotéis", { propertiesCount: 8 }, jest.fn()).sections).toBeUndefined();
    expect(
      sectorJobTitlesRemovalDialog("Recepção", ["Concierge"], {}, jest.fn()).sections,
    ).toBeUndefined();
  });

  it("com setor saindo do tipo, o aviso traz a quantidade e o que sai (VINC 10.01 e 11.02)", () => {
    const dialog = typeSectorsScopeDialog(
      "Hotéis",
      { removedSectorNames: ["Tecnologia"], pendingInvitationsCount: 4, propertiesCount: 8 },
      jest.fn(),
    );

    expect(dialog.description).toBe(
      "Os setores marcados passam a valer nas 8 propriedades do tipo Hotéis.",
    );
    expect(dialog.sections[0].rows.map((row) => row.text)).toEqual([
      "Tecnologia sai do tipo Hotéis.",
      "4 convites pendentes serão cancelados.",
    ]);
  });

  it.each([undefined, 0])(
    "sem o número (%s), o aviso usa o texto sem quantidade (VINC 11.04; cenário 3.2)",
    (count) => {
      expect(typeSectorsScopeDialog("Hotéis", { propertiesCount: count }, jest.fn()).description).toBe(
        "Os setores marcados passam a valer em todas as propriedades do tipo Hotéis.",
      );
    },
  );
});
