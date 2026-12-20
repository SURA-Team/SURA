// Estados das opções no convite (SPEC-019, história 2; T026): carregando
// (USR 19.05), indisponível (USR 19.06), sem internet (USR 19.07), sem opção no
// alcance (USR 19.22) e sem permissão ao abrir (USR 15.22, H2.6).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: { id: "user-quem-convida", roles: ["admin"] }, back: null };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    Stack: { Screen: () => null },
    router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => false },
    useFocusEffect: (effect) => useEffect(effect, [effect]),
  };
});
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/components/layout/KeyboardAwareScrollView", () => {
  const { View } = require("react-native");
  return ({ children }) => require("react").createElement(View, null, children);
});
jest.mock("@/hooks/useHardwareBack", () => (handler) => {
  mockSession.back = handler;
});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { Text } = require("react-native");
const { router } = require("expo-router");
const AppModal = require("@/components/ui/AppModal").default;
const InvitationForm = require("@/features/users/components/InvitationForm").default;
const LockedField = require("@/features/users/components/LockedField").default;
const usersService = require("@/services/users/users-service");
const { resetUsersMock } = require("@/services/users/users-service.mock");
const InviteUserScreen = require("../../../app/users/invite").default;

const FORBIDDEN_TITLE = "Sem permissão para esta ação";

let renderer;
let property;
let sector;

async function render() {
  await act(async () => {
    renderer = create(React.createElement(InviteUserScreen));
  });
  await act(async () => {});
}

const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);
const form = () => renderer.root.findByType(InvitationForm).props;
const hasForm = () => renderer.root.findAllByType(InvitationForm).length > 0;

/** O elemento tocável do botão ou do link, pelo rótulo ou pelo texto. */
function pressable(label) {
  return renderer.root.findAll(
    (node) =>
      typeof node.props.onPress === "function" &&
      node.props.accessibilityRole &&
      (node.props.accessibilityLabel === label ||
        node.findAllByType(Text).some((text) => text.props.children === label)),
  )[0];
}

async function press(label) {
  await act(async () => {
    await pressable(label).props.onPress();
  });
}

const openDialogs = () =>
  renderer.root
    .findAllByType(AppModal)
    .filter((node) => node.props.visible)
    .map((node) => node.props.title);

const OptionsLoadingField = require("@/features/users/components/OptionsLoadingField").default;

const sendButton = () =>
  renderer.root.findAll(
    (node) =>
      typeof node.props.onPress === "function" &&
      node.props.label !== undefined &&
      ["Enviar convite", "Enviando convite…"].includes(node.props.label),
  )[0];
const lockedValues = () =>
  renderer.root.findAllByType(LockedField).map((node) => [node.props.label, node.props.value]);
const fail = (code, status) => Object.assign(new Error(code), { code, status });

beforeEach(async () => {
  const options = await usersService.getInvitationOptions({ roles: ["admin"] });
  [property] = options.properties;
  [sector] = property.sectors;
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
  jest.clearAllMocks();
  resetUsersMock();
});

describe("opções do convite vindas do servidor (SPEC-019, história 2)", () => {
  it("pede as opções uma vez, com o contexto de quem convida", async () => {
    const spy = jest.spyOn(usersService, "getInvitationOptions");
    await render();

    expect(spy).toHaveBeenCalledTimes(1);
    expect(hasForm()).toBe(true);
  });

  it("carregando, mostra os campos de onde trabalha com esqueleto e o envio bloqueado (USR 19.05)", async () => {
    jest.spyOn(usersService, "getInvitationOptions").mockReturnValue(new Promise(() => {}));
    await render();

    expect(renderer.root.findAllByType(OptionsLoadingField)).toHaveLength(3);
    expect(texts()).toContain("Carregando as opções…");
    expect(sendButton().props.disabled).toBe(true);
    // E-mail e data continuam editáveis.
    await act(async () => form().onChange("email", "novo@exemplo.com"));
    expect(form().values.email).toBe("novo@exemplo.com");
  });

  it("indisponível, mostra o alerta com nova tentativa e os campos travados (USR 19.06)", async () => {
    const spy = jest
      .spyOn(usersService, "getInvitationOptions")
      .mockRejectedValueOnce(fail("SERVICE_UNAVAILABLE", 503));
    await render();

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Opções indisponíveis",
        "Não foi possível carregar propriedades, setores e cargos agora. Os campos ficam bloqueados até as opções voltarem.",
      ]),
    );
    expect(lockedValues()).toEqual([
      ["Propriedade", "Indisponível"],
      ["Setor", "Indisponível"],
      ["Cargo", "Indisponível"],
    ]);
    expect(sendButton().props.disabled).toBe(true);

    await press("Tentar novamente");
    expect(spy).toHaveBeenCalledTimes(2);
    expect(lockedValues()).toEqual([]);
    expect(sendButton().props.disabled).toBe(false);
  });

  it("sem internet, mostra o aviso sem a frase do rascunho (USR 19.07, DEC-114 q5)", async () => {
    jest
      .spyOn(usersService, "getInvitationOptions")
      .mockRejectedValueOnce(fail("NETWORK_ERROR", 0));
    await render();

    expect(texts()).toContain(
      "Sem internet. Os campos de onde trabalha voltam quando a internet voltar.",
    );
    expect(texts().join(" ")).not.toContain("rascunho");
    expect(lockedValues().map(([, value]) => value)).toEqual([
      "Indisponível",
      "Indisponível",
      "Indisponível",
    ]);
    expect(sendButton().props.disabled).toBe(true);
  });

  it("com o 403 das opções ao abrir, mostra o \"Sem permissão\" e \"Entendi\" volta à lista (H2.6)", async () => {
    jest
      .spyOn(usersService, "getInvitationOptions")
      .mockRejectedValueOnce(fail("FORBIDDEN", 403));
    await render();

    expect(openDialogs()).toEqual([FORBIDDEN_TITLE]);
    expect(texts()).toContain(
      "Você não tem permissão para convidar colaboradores. Fale com o administrador do SURA.",
    );
    const dialog = renderer.root
      .findAllByType(AppModal)
      .find((node) => node.props.title === FORBIDDEN_TITLE);
    await act(async () => dialog.props.onRequestClose());
    expect(router.replace).toHaveBeenCalledWith("/users");
  });

  it("setor sem cargo abaixo do de quem convida trava o cargo e o envio (USR 19.22)", async () => {
    jest.spyOn(usersService, "getInvitationOptions").mockResolvedValue({
      scope: {},
      properties: [
        { id: property.id, name: property.name, sectors: [{ id: sector.id, name: sector.name, jobTitles: [] }] },
      ],
    });
    await render();
    await act(async () => form().onChange("propertyId", property.id));
    await act(async () => form().onChange("sectorId", sector.id));

    expect(lockedValues()).toEqual([["Cargo", "Nenhuma opção disponível"]]);
    expect(texts()).toContain("Não há cargos abaixo do seu neste setor.");
    expect(sendButton().props.disabled).toBe(true);
  });
});
