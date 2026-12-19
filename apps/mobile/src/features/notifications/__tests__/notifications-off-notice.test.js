// Notificações desligadas no celular (SPEC-040, T035 e T057; cenário 1.5;
// NOTIF 40.11). O registro sem permissão está em `push-registration.test.js`.
jest.mock("expo-router", () => ({ router: { replace: jest.fn() } }));
jest.mock("expo-status-bar", () => ({ StatusBar: () => null }));
jest.mock("@/components/layout/AppHeader", () => "AppHeader");
jest.mock("@/hooks/useAuth", () => () => ({ signOut: jest.fn(), user: null }));

const React = require("react");
const { Linking, Platform, Text } = require("react-native");
const { act, create } = require("react-test-renderer");
const NotificationsOffNotice = require("@/features/notifications/components/NotificationsOffNotice").default;
const {
  DEFAULT_NOTIFICATIONS_VALUE,
  NotificationsContext,
} = require("@/providers/notifications-context");

const HomeScreen = require("@/app/home").default;

let renderer;

function render(permission, Screen = NotificationsOffNotice) {
  act(() => {
    renderer = create(
      React.createElement(
        NotificationsContext.Provider,
        { value: { ...DEFAULT_NOTIFICATIONS_VALUE, permission } },
        React.createElement(Screen),
      ),
    );
  });
}

function notices() {
  return renderer.root.findAll(
    (node) => node.props.testID === "notifications-off-notice" && typeof node.type !== "string",
  );
}

function texts() {
  return renderer.root.findAllByType(Text).map((node) => [].concat(node.props.children).join(""));
}

beforeEach(() => {
  Platform.OS = "ios";
});

afterEach(() => act(() => renderer?.unmount()));

it("sem permissão, mostra o 40.11, e o botão abre os ajustes do celular", () => {
  const openSettings = jest.spyOn(Linking, "openSettings").mockResolvedValue();
  render("denied");
  expect(texts()).toEqual(
    expect.arrayContaining([
      "As notificações do S.U.R.A. estão desligadas",
      "Você não vai saber quando chegar um aviso de conversa, tarefa, arquivo ou convite. Para ligar: Ajustes do celular › S.U.R.A. › Notificações › Permitir.",
    ]),
  );
  const button = renderer.root.findAll(
    (node) => node.props.accessibilityLabel === "Abrir ajustes do celular" && node.props.onPress,
  )[0];
  act(() => button.props.onPress());
  expect(openSettings).toHaveBeenCalled();
  openSettings.mockRestore();
});

it("some quando a permissão volta", () => {
  render("denied");
  expect(renderer.toJSON()).not.toBeNull();
  render("granted");
  expect(renderer.toJSON()).toBeNull();
});

it("nada na web", () => {
  Platform.OS = "web";
  render("denied");
  expect(renderer.toJSON()).toBeNull();
});

// DEC-115 q3: a Tela Inicial mostra o mesmo aviso, com a mesma regra do Chat.
describe("na Tela Inicial", () => {
  it("aparece sem permissão e some quando ela volta", () => {
    render("denied", HomeScreen);
    expect(notices().length).toBeGreaterThan(0);
    expect(texts()).toContain("As notificações do S.U.R.A. estão desligadas");
    render("granted", HomeScreen);
    expect(notices()).toHaveLength(0);
  });

  it("não aparece com a permissão ainda não pedida nem na web", () => {
    render("undetermined", HomeScreen);
    expect(notices()).toHaveLength(0);
    Platform.OS = "web";
    render("denied", HomeScreen);
    expect(notices()).toHaveLength(0);
  });
});
