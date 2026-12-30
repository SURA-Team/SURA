// Barra do cabeçalho do app (AJUSTE-003; NOTIF 40.01) e menu aberto (AJUSTE-015; TAR
// 37.07 e 38.07), com as medidas dos frames.
let mockPathname = "/home";
const mockSession = { user: {} };

jest.mock("expo-router", () => ({
  router: { push: jest.fn(), replace: jest.fn() },
  usePathname: () => mockPathname,
}));
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 24, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));
jest.mock("@/services/users/users-service", () => ({ getMyProfile: jest.fn() }));

const { LinearGradient } = require("expo-linear-gradient");
const React = require("react");
const { Modal, StyleSheet, Text } = require("react-native");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const AppHeader = require("@/components/layout/AppHeader").default;
const { openWindows } = require("@/components/ui/__fixtures__/open-windows");
const Icon = require("@/components/ui/Icon").default;
const Logo = require("@/components/ui/Logo").default;
const {
  DEFAULT_NOTIFICATIONS_VALUE,
  NotificationsContext,
} = require("@/providers/notifications-context");
const permissionsService = require("@/services/permissions/permissions-service");
const { forgetMyName } = require("@/services/users/my-name");
const { getMyProfile } = require("@/services/users/users-service");

let renderer;

const header = (props) =>
  React.createElement(
    NotificationsContext.Provider,
    { value: { ...DEFAULT_NOTIFICATIONS_VALUE, unreadCount: 3 } },
    React.createElement(AppHeader, { permissions: [], user: {}, ...props }),
  );

beforeEach(async () => {
  mockPathname = "/home";
  mockSession.user = {};
  forgetMyName();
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
  act(async () => {
    renderer.root
      .find((node) => node.props.label === label && typeof node.props.onPress === "function")
      .props.onPress();
  });
const openAccountOptions = () =>
  act(() => {
    renderer.root
      .findAll(
        (node) =>
          node.props.accessibilityLabel === "Sair da conta" &&
          typeof node.props.onPress === "function",
      )[0]
      .props.onPress();
  });
const isMenuOpen = () => renderer.root.findAllByType(Modal)[0].props.visible;
const hasText = (content, root = renderer.root) =>
  root.findAll((node) => node.type === Text && node.props.children === content).length > 0;
const isAccountOpen = () => hasText("Opções da conta");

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

it("abre e fecha o menu, que parte da cor e dos cantos da barra", async () => {
  expect(isMenuOpen()).toBe(false);
  await press("Abrir menu");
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
  await press("Fechar menu");
  act(() => jest.advanceTimersByTime(1000));
  expect(isMenuOpen()).toBe(false);
});

// O cabeçalho é um só no app inteiro: ele não é montado de novo quando a tela muda.
describe("menu e troca de tela (AJUSTE-037)", () => {
  const permissions = ["structures.sectors.read", "tasks.tasks.read"];

  async function goTo(pathname) {
    mockPathname = pathname;
    await act(async () => renderer.update(header({ permissions })));
  }
  const wait = (time) => act(() => jest.advanceTimersByTime(time));
  const pressItem = (label) =>
    act(() => {
      let node = renderer.root
        .findAllByType(Modal)[0]
        .find((item) => item.type === Text && item.props.children === label);
      while (typeof node.props.onPress !== "function") node = node.parent;
      node.props.onPress();
    });
  const hasItem = (label) =>
    renderer.root
      .findAllByType(Modal)[0]
      .findAll((node) => node.type === Text && node.props.children === label).length > 0;

  it("abre sempre na seção da tela atual", async () => {
    await goTo("/sectors");
    await press("Abrir menu");
    expect([hasItem("Setores"), hasItem("Minhas tarefas")]).toEqual([true, false]);

    pressItem("Estruturas");
    expect(hasItem("Setores")).toBe(false);
    await press("Fechar menu");
    wait(1000);

    await goTo("/tasks/task-1");
    await press("Abrir menu");
    expect([hasItem("Setores"), hasItem("Minhas tarefas")]).toEqual([false, true]);
  });

  it("ao escolher outra tela, o menu fecha por cima dela, com o movimento inteiro", async () => {
    await goTo("/tasks");
    await press("Abrir menu");
    wait(1000);
    pressItem("Chat");
    expect(router.replace).toHaveBeenCalledWith("/chat");

    // A tela nova chega 200 ms depois. O fechamento, de 260 ms, recomeça a partir dela.
    wait(200);
    await goTo("/chat");
    wait(200);
    expect(isMenuOpen()).toBe(true);
    wait(200);
    expect(isMenuOpen()).toBe(false);
  });

  it("fecha também quando a tela não muda", async () => {
    await goTo("/tasks");
    await press("Abrir menu");
    wait(1000);
    pressItem("Minhas tarefas");
    expect(router.replace).not.toHaveBeenCalled();
    wait(1000);
    expect(isMenuOpen()).toBe(false);

    // A tela com um envio em andamento segura a saída.
    await press("Abrir menu");
    wait(1000);
    pressItem("Chat");
    wait(1000);
    expect(isMenuOpen()).toBe(false);
  });

  it("se um aviso leva a outra tela, fecham o menu e as opções da conta", async () => {
    await goTo("/tasks");
    await press("Abrir menu");
    wait(1000);
    openAccountOptions();
    expect(isAccountOpen()).toBe(true);

    await goTo("/chat/conversation-1");
    // As opções somem enquanto o menu fecha.
    wait(230);
    expect([isMenuOpen(), isAccountOpen()]).toEqual([true, false]);
    wait(1000);
    expect([isMenuOpen(), isAccountOpen()]).toEqual([false, false]);
  });

  it("vê as permissões de novo a cada abertura, sem esvaziar o menu enquanto isso", async () => {
    const getUserGrants = jest.spyOn(permissionsService, "getUserGrants");
    getUserGrants.mockResolvedValue([{ code: "users.users.read" }]);
    mockSession.user = { id: "user-9" };
    await act(async () => renderer.update(header({ permissions: undefined })));
    expect(getUserGrants).toHaveBeenCalledTimes(1);

    let answer;
    getUserGrants.mockReturnValue(new Promise((resolve) => { answer = resolve; }));
    await press("Abrir menu");
    expect(getUserGrants).toHaveBeenCalledTimes(2);
    expect([hasItem("Usuários"), hasItem("Arquivos")]).toEqual([true, false]);

    await act(async () => answer([{ code: "files.files.read" }]));
    expect([hasItem("Usuários"), hasItem("Arquivos")]).toEqual([false, true]);
    getUserGrants.mockRestore();
  });
});

describe("menu aberto (TAR 37.07 e 38.07)", () => {
  // Como na sessão, que não traz o nome: ele vem do perfil.
  const PERSON = { id: "user-3", email: "fernanda@sura.test" };
  const OTHER = { id: "user-4", email: "bruno@sura.test" };
  const NAMES = { [PERSON.id]: "Fernanda Rocha", [OTHER.id]: "Bruno Lima" };

  beforeEach(() => {
    getMyProfile.mockImplementation(async ({ userId }) => ({ id: userId, name: NAMES[userId] }));
  });

  /** Troca a conta do aparelho, ou sai dela (`null`), com o menu na tela. */
  async function signInAs(user) {
    mockSession.user = user;
    await act(async () => renderer.update(header({ user })));
  }

  async function openMenuAt(pathname, props) {
    act(() => renderer.unmount());
    mockPathname = pathname;
    mockSession.user = PERSON;
    await act(async () => {
      renderer = create(header({ user: PERSON, ...props }));
    });
    await press("Abrir menu");
    act(() => jest.advanceTimersByTime(1000));
  }

  const openedText = (content) =>
    renderer.root.findAllByType(Modal)[0].find(
      (node) => node.type === Text && node.props.children === content,
    );
  /** A linha do menu com esse rótulo: o elemento nativo mais próximo que é um botão. */
  function itemOf(label) {
    let node = openedText(label);
    while (typeof node.type !== "string" || node.props.accessibilityRole !== "button") {
      node = node.parent;
    }
    return node;
  }
  const iconSizesOf = (node) => node.findAllByType(Icon).map((icon) => icon.props.size);
  /** O elemento nativo que envolve o avatar, o texto e o botão de sair. */
  function userCard() {
    let node = button("Sair da conta").parent;
    while (typeof node.type !== "string") node = node.parent;
    return node;
  }

  it("o fundo vai da esquerda para a direita, com as cores do frame", async () => {
    await openMenuAt("/home");
    expect(renderer.root.findByType(LinearGradient).props).toMatchObject({
      colors: ["#1A0F6F", "#130A57"],
      start: { x: 0, y: 0.5 },
      end: { x: 1, y: 0.5 },
    });
  });

  it("o botão de fechar tem 42, e a área de toque, 44 ou mais", async () => {
    await openMenuAt("/home");
    const close = button("Fechar menu");
    expect(styleOf(close)).toMatchObject({ width: 42, height: 42, borderRadius: 21 });
    expect(iconSizesOf(close)).toEqual([20]);

    const { hitSlop } = renderer.root.findAll(
      (node) => node.props.accessibilityLabel === "Fechar menu" && node.props.hitSlop,
    )[0].props;
    expect(42 + hitSlop.left + hitSlop.right).toBeGreaterThanOrEqual(44);
    expect(42 + hitSlop.top + hitSlop.bottom).toBeGreaterThanOrEqual(44);
  });

  it("os itens têm 56, letra 16 e ícones de 20, e o marcado não tem borda", async () => {
    await openMenuAt("/home", { permissions: ["structures.properties.read"] });
    for (const label of ["Tela Inicial", "Estruturas", "Chat"]) {
      expect(styleOf(itemOf(label))).toMatchObject({ minHeight: 56, borderRadius: 28 });
      expect(styleOf(itemOf(label)).borderWidth).toBeUndefined();
      expect(styleOf(openedText(label))).toMatchObject({ fontSize: 16, color: "#FFFFFF" });
    }
    // Em "Estruturas", o segundo ícone é a seta de abrir.
    expect(iconSizesOf(itemOf("Estruturas"))).toEqual([20, 20]);
    expect(iconSizesOf(itemOf("Chat"))).toEqual([20]);
    expect(itemOf("Tela Inicial").props.accessibilityState.selected).toBe(true);
    expect(styleOf(itemOf("Tela Inicial")).backgroundColor).toBe("rgba(74,61,168,0.75)");
    expect(styleOf(itemOf("Chat")).backgroundColor).toBeUndefined();
  });

  it("os subitens têm 48 e letra 16, e o marcado muda o fundo e o peso", async () => {
    await openMenuAt("/properties", {
      permissions: ["structures.properties.read", "structures.sectors.read"],
    });
    expect(styleOf(itemOf("Propriedades"))).toMatchObject({
      minHeight: 48,
      paddingLeft: 60,
      backgroundColor: "rgba(74,61,168,0.75)",
    });
    expect(styleOf(openedText("Propriedades"))).toMatchObject({ fontSize: 16, color: "#FFFFFF" });
    expect(styleOf(itemOf("Setores")).backgroundColor).toBeUndefined();
    expect(styleOf(openedText("Setores"))).toMatchObject({ fontSize: 16, color: "#C9C7F7" });
    expect(styleOf(openedText("Propriedades")).fontFamily).not.toBe(
      styleOf(openedText("Setores")).fontFamily,
    );
  });

  it("o cartão da pessoa tem 84, com o avatar de 52 e a letra do frame", async () => {
    await openMenuAt("/home");
    expect(styleOf(userCard())).toMatchObject({
      minHeight: 84,
      borderRadius: 24,
      borderColor: "rgba(255,255,255,0.14)",
      backgroundColor: "rgba(255,255,255,0.08)",
    });
    expect(styleOf(openedText("Fernanda Rocha"))).toMatchObject({ fontSize: 16, color: "#FFFFFF" });
    expect(styleOf(openedText("fernanda@sura.test"))).toMatchObject({
      fontSize: 14,
      color: "#C9C7F7",
    });
    let avatar = openedText("FR").parent;
    while (typeof avatar.type !== "string") avatar = avatar.parent;
    expect(styleOf(avatar)).toMatchObject({
      width: 52,
      height: 52,
      borderRadius: 26,
      backgroundColor: "#7866F0",
    });
    expect(styleOf(openedText("FR")).fontSize).toBe(20);
  });

  it("sem o nome, por falha ou antes do fim do cadastro, fica \"Usuário\"", async () => {
    getMyProfile.mockRejectedValue(new Error("fora do ar"));
    await openMenuAt("/home");
    expect(openedText("Usuário")).toBeTruthy();
    expect(openedText("U")).toBeTruthy();
    expect(openedText("fernanda@sura.test")).toBeTruthy();

    forgetMyName();
    getMyProfile.mockImplementation(async ({ userId }) => ({ id: userId }));
    await openMenuAt("/home");
    expect(openedText("Usuário")).toBeTruthy();
  });

  it("na troca de conta e na saída, o nome anterior não fica no menu", async () => {
    await openMenuAt("/home");
    const names = () =>
      renderer.root
        .findAll((node) => node.type === Text)
        .map((node) => node.props.children)
        .filter((text) => ["Usuário", ...Object.values(NAMES)].includes(text));
    expect(names()).toEqual(["Fernanda Rocha"]);

    let answer;
    getMyProfile.mockReturnValue(new Promise((resolve) => { answer = resolve; }));
    await signInAs(OTHER);
    expect(names()).toEqual(["Usuário"]);
    await act(async () => answer({ id: OTHER.id, name: NAMES[OTHER.id] }));
    expect(names()).toEqual(["Bruno Lima"]);

    await signInAs(null);
    expect(names()).toEqual(["Usuário"]);
  });

  it("o botão de sair é redondo, tem 42 e abre as opções da conta", async () => {
    await openMenuAt("/home");
    const logout = button("Sair da conta");
    expect(styleOf(logout)).toMatchObject({ width: 42, height: 42, borderRadius: 21 });
    expect(iconSizesOf(logout)).toEqual([20]);

    openAccountOptions();
    expect(isAccountOpen()).toBe(true);
  });
});

// No iPhone, uma janela não abre por cima de outra: as opções ficam dentro da janela do menu.
describe("opções da conta (AJUSTE-040)", () => {
  const wait = (time) => act(() => jest.advanceTimersByTime(time));
  const goBack = () => act(() => openWindows(renderer)[0].props.onRequestClose());
  const isLeaving = () =>
    renderer.root.findAll((node) => node.props.accessibilityLabel === "Saindo da conta").length > 0;
  /** O elemento nativo da camada das opções. */
  function layer() {
    let node = hostOf({ accessibilityRole: "alert" }).parent;
    while (typeof node.type !== "string") node = node.parent;
    return node;
  }

  /** Toca num botão das opções, se ele ainda estiver na tela. */
  const tap = (label) =>
    act(async () => {
      const [target] = renderer.root.findAll(
        (node) => typeof node.props.onPress === "function" && !node.props.accessibilityLabel && hasText(label, node),
      );
      target?.props.onPress()?.catch(() => {});
    });

  async function openOptions(props) {
    await act(async () => renderer.update(header(props)));
    await press("Abrir menu");
    wait(1000);
    openAccountOptions();
    wait(1000);
  }

  it("abrem por cima do menu, sem outra janela, e só elas são lidas pelo leitor de tela", async () => {
    await openOptions();

    expect([isAccountOpen(), openWindows(renderer).length]).toEqual([true, 1]);
    expect(layer().props.accessibilityViewIsModal).toBe(true);
    const menu = hostOf({ "aria-hidden": true });
    expect([hasText("Tela Inicial", menu), hasText("Opções da conta", menu)]).toEqual([true, false]);

    await tap("Fechar");
    wait(1000);
    expect([isAccountOpen(), isMenuOpen()]).toEqual([false, true]);
    expect(hasText("Tela Inicial", hostOf({ "aria-hidden": false }))).toBe(true);
  });

  it("aparecem e somem aos poucos", async () => {
    const opacity = () => styleOf(layer()).opacity;
    await press("Abrir menu");
    wait(1000);

    openAccountOptions();
    wait(100);
    expect([opacity() > 0, opacity() < 1]).toEqual([true, true]);
    wait(1000);
    expect(opacity()).toBe(1);

    await tap("Fechar");
    wait(100);
    expect([opacity() > 0, opacity() < 1]).toEqual([true, true]);
    // De saída, não respondem mais ao toque.
    expect(layer().props.pointerEvents).toBe("none");
  });

  it("o voltar do aparelho fecha primeiro as opções e depois o menu", async () => {
    await openOptions();

    goBack();
    wait(1000);
    expect([isAccountOpen(), isMenuOpen()]).toEqual([false, true]);

    goBack();
    wait(1000);
    expect(isMenuOpen()).toBe(false);
  });

  it("sair chama a saída uma vez, mesmo com dois toques, e o voltar não a interrompe", async () => {
    let finish;
    const onLogout = jest.fn(() => new Promise((resolve) => { finish = resolve; }));
    await openOptions({ onLogout });

    await tap("Sair da conta");
    await tap("Sair da conta");
    expect(onLogout).toHaveBeenCalledTimes(1);
    expect([isLeaving(), isAccountOpen(), openWindows(renderer).length]).toEqual([true, false, 1]);

    goBack();
    wait(1000);
    expect([isLeaving(), isMenuOpen()]).toEqual([true, true]);

    await act(async () => finish());
    // Some com o que mostrava, sem piscar o cartão.
    expect(isAccountOpen()).toBe(false);
    wait(1000);
    expect([isLeaving(), isMenuOpen()]).toEqual([false, false]);
  });

  it("se a saída falhar, as opções continuam na tela", async () => {
    await openOptions({ onLogout: jest.fn().mockRejectedValue(new Error("sem resposta")) });

    await tap("Sair da conta");
    wait(1000);

    expect([isAccountOpen(), isMenuOpen()]).toEqual([true, true]);
  });
});
