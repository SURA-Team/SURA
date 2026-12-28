// Barra do cabeçalho do app (AJUSTE-003; NOTIF 40.01), com as medidas do frame.
jest.mock("expo-router", () => ({
  router: { push: jest.fn(), replace: jest.fn() },
  usePathname: () => "/home",
}));
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 24, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/hooks/useAuth", () => () => ({ user: {} }));

const { LinearGradient } = require("expo-linear-gradient");
const React = require("react");
const { Modal, StyleSheet, Text } = require("react-native");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const AppHeader = require("@/components/layout/AppHeader").default;
const Icon = require("@/components/ui/Icon").default;
const Logo = require("@/components/ui/Logo").default;
const {
  DEFAULT_NOTIFICATIONS_VALUE,
  NotificationsContext,
} = require("@/providers/notifications-context");

let renderer;

const header = (props) =>
  React.createElement(
    NotificationsContext.Provider,
    { value: { ...DEFAULT_NOTIFICATIONS_VALUE, unreadCount: 3 } },
    React.createElement(AppHeader, { permissions: [], user: {}, ...props }),
  );

beforeEach(async () => {
  jest.useFakeTimers();
  jest.clearAllMocks();
  await act(async () => {
    renderer = create(header());
  });
});

afterEach(() => {
  act(() => renderer.unmount());
  jest.useRealTimers();
});

const hostOf = (props) =>
  renderer.root.find(
    (node) =>
      typeof node.type === "string" &&
      Object.entries(props).every(([key, value]) => node.props[key] === value),
  );
const bar = () => hostOf({ testID: "app-header-bar" });
const styleOf = (node) => StyleSheet.flatten(node.props.style);
const textOf = (content) =>
  bar().find((node) => node.type === Text && node.props.children === content);
const button = (accessibilityLabel) => hostOf({ accessibilityLabel, accessibilityRole: "button" });
const press = (label) =>
  act(() => {
    renderer.root
      .find((node) => node.props.label === label && typeof node.props.onPress === "function")
      .props.onPress();
  });
const isMenuOpen = () => renderer.root.findAllByType(Modal)[0].props.visible;

it("tem cor lisa, sem degradê, com os cantos e a sombra do frame", () => {
  expect(bar().findAllByType(LinearGradient)).toHaveLength(0);
  expect(styleOf(bar())).toMatchObject({
    backgroundColor: "#1A1265",
    borderBottomLeftRadius: 16,
    borderBottomRightRadius: 16,
    shadowColor: "#000000",
    shadowOffset: { width: 0, height: 12 },
    shadowOpacity: 0.12,
    shadowRadius: 24,
  });
  // Cortaria a sombra no iOS.
  expect(styleOf(bar()).overflow).toBeUndefined();
});

it("fica sem sombra quando a tela pede, sem mudar o resto", () => {
  act(() => renderer.update(header({ hasShadow: false })));
  const style = styleOf(bar());
  expect(style).toMatchObject({ backgroundColor: "#1A1265", borderBottomLeftRadius: 16 });
  expect(style.shadowOpacity).toBeUndefined();
  expect(style.elevation).toBeUndefined();
});

it("mantém a altura de 104 e não fica embaixo da barra do celular", () => {
  expect(styleOf(bar()).height).toBe(24 + 104);
  expect(styleOf(bar().props.children)).toMatchObject({
    height: 24 + 104,
    paddingTop: 24,
    paddingHorizontal: 30,
  });
});

it("mostra o logo e o nome com o tamanho e as cores do frame", () => {
  expect(bar().findByType(Logo).props).toMatchObject({
    size: 46,
    backgroundRadius: 15,
    backgroundColor: "#F9F5EA",
    iconColor: "#7668FF",
  });
  expect(styleOf(textOf("S.U.R.A."))).toMatchObject({ fontSize: 20, color: "#FFFFFF" });
  expect(styleOf(textOf("Rede Andrade"))).toMatchObject({ fontSize: 13, color: "#C9C7F7" });
});

it("com a letra grande do sistema, o nome não quebra nem empurra os botões", () => {
  for (const content of ["S.U.R.A.", "Rede Andrade"]) {
    expect(textOf(content).props).toMatchObject({ adjustsFontSizeToFit: true, numberOfLines: 1 });
    expect(textOf(content).props.allowFontScaling).not.toBe(false);
  }
});

it("os botões têm 44, com o ícone de 20", () => {
  const buttons = [hostOf({ testID: "notification-bell" }), button("Abrir menu")];
  for (const node of buttons) {
    expect(styleOf(node)).toMatchObject({ width: 44, height: 44, borderRadius: 22 });
    expect(node.findByType(Icon).props.size).toBe(20);
  }
});

it("o sino mostra o contador e abre a central", () => {
  const counter = hostOf({ testID: "notification-bell-counter" });
  expect(counter.findByType(Text).props.children).toBe("3");
  act(() => {
    renderer.root.findByProps({ testID: "notification-bell" }).props.onPress();
  });
  expect(router.push).toHaveBeenCalledWith("/notifications");
});

it("abre e fecha o menu, que parte da cor e dos cantos da barra", () => {
  expect(isMenuOpen()).toBe(false);
  press("Abrir menu");
  expect(isMenuOpen()).toBe(true);

  const [menu] = renderer.root.findAll(
    (node) =>
      typeof node.type === "string" &&
      styleOf(node)?.overflow === "hidden" &&
      styleOf(node)?.height === 24 + 104,
  );
  expect(styleOf(menu)).toMatchObject({
    backgroundColor: "#1A1265",
    borderBottomLeftRadius: 16,
    borderBottomRightRadius: 16,
  });
  // O degradê do menu aberto começa invisível, para a cor não pular.
  let layer = menu.findByType(LinearGradient).parent;
  while (typeof layer.type !== "string") layer = layer.parent;
  expect(styleOf(layer).opacity).toBe(0);

  act(() => jest.advanceTimersByTime(1000));
  press("Fechar menu");
  act(() => jest.advanceTimersByTime(1000));
  expect(isMenuOpen()).toBe(false);
});
