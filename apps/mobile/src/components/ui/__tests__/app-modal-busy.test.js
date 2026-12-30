// Carregamento que pode terminar num aviso (AJUSTE-040): os dois usam a mesma janela. No iPhone, uma segunda janela
// não abre enquanto a primeira está na tela ou fechando, e o aviso não aparecia.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockRoute = { params: {} };
const mockSession = {
  user: { id: "user-admin", roles: ["admin"] },
  // Abre a Entrada já no login.
  loginNotice: { id: 1 },
  signIn: () => {},
  changeTemporaryPassword: () => {},
};

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => false },
    useFocusEffect: (effect) => useEffect(effect, [effect]),
    useLocalSearchParams: () => mockRoute.params,
  };
});
jest.mock("expo-image", () => ({ Image: "ExpoImage" }));
jest.mock("expo-linear-gradient", () => ({ LinearGradient: "LinearGradient" }));
jest.mock("react-native-safe-area-context", () => ({
  SafeAreaView: ({ children }) => children,
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/components/layout/KeyboardAwareScrollView", () => {
  const { createElement, useImperativeHandle } = require("react");
  const { View } = require("react-native");
  return function MockKeyboardAwareScrollView({ children, ref }) {
    useImperativeHandle(ref, () => ({ scrollTo: jest.fn() }));
    return createElement(View, null, children);
  };
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => mockSession);

const React = require("react");
const { Modal, Platform } = require("react-native");
const { act, create } = require("react-test-renderer");
const AppModal = require("@/components/ui/AppModal").default;
const { openWindows } = require("@/components/ui/__fixtures__/open-windows");
const ForgotPasswordScreen = require("@/features/auth/components/ForgotPasswordScreen").default;
const ResetNewPasswordScreen = require("@/features/auth/components/ResetNewPasswordScreen").default;
const VerifyResetCodeScreen = require("@/features/auth/components/VerifyResetCodeScreen").default;
const authService = require("@/services/auth/auth-service");
const { ApiRequestError } = require("@/services/http/errors");
const jobTitlesService = require("@/services/job-titles/job-titles-service");
const { MOCK_PROPERTIES } = require("@/services/mocks/fixtures/properties-fixtures");
const propertiesService = require("@/services/properties/properties-service");
const sectorsService = require("@/services/sectors/sectors-service");
const FirstAccessPasswordScreen = require("../../../app/first-access/password").default;
const HomeScreen = require("../../../app/index").default;
const JobTitleDetailsScreen = require("../../../app/job-titles/[id]/index").default;
const TypeSectorsScreen = require("../../../app/links/properties/[type]").default;
const SectorJobTitlesScreen = require("../../../app/links/sectors/[id]").default;
const PropertyDetailsScreen = require("../../../app/properties/[id]/index").default;
const SectorDetailsScreen = require("../../../app/sectors/[id]/index").default;

let renderer;

/** O que aparece numa janela: o rótulo do carregamento ou o título do aviso. */
const labelIn = (root) =>
  root.findAll(({ props }) => ["progressbar", "alert"].includes(props.accessibilityRole))[0]?.props.accessibilityLabel;
const shown = () => openWindows(renderer).map(labelIn);

beforeEach(() => jest.useFakeTimers());

afterEach(() => {
  act(() => renderer.unmount());
  renderer = null;
  jest.restoreAllMocks();
  jest.useRealTimers();
});

describe("a janela do AppModal", () => {
  const LOADING = { busyLabel: "Entrando" };
  const NOTICE = { title: "Não foi possível entrar", visible: true };
  const CLOSED = {};
  const onRequestClose = jest.fn();

  async function show(props) {
    const element = <AppModal onRequestClose={onRequestClose} visible={false} {...props} />;
    await act(async () => {
      if (renderer) renderer.update(element);
      else renderer = create(element);
    });
  }

  it("é a mesma no carregamento, no aviso e na nova tentativa", async () => {
    await show(LOADING);
    const [opened] = openWindows(renderer);
    expect(shown()).toEqual(["Entrando"]);

    await show(NOTICE);
    expect(shown()).toEqual(["Não foi possível entrar"]);

    // Com o aviso ainda pedido, vale o carregamento.
    await show({ ...NOTICE, ...LOADING });
    expect(shown()).toEqual(["Entrando"]);
    expect(openWindows(renderer)[0] === opened).toBe(true);
  });

  it("no carregamento, o voltar do aparelho não faz nada; no aviso, ele fecha", async () => {
    const goBack = () => act(() => openWindows(renderer)[0].props.onRequestClose());

    await show(LOADING);
    goBack();
    expect(onRequestClose).not.toHaveBeenCalled();

    await show(NOTICE);
    goBack();
    expect(onRequestClose).toHaveBeenCalledTimes(1);
  });

  // No iPhone, fechar no meio da animação de abrir não tem efeito. No Android, trocar a animação recriaria a janela.
  it.each([
    ["ios", "none"],
    ["android", "fade"],
  ])("%s: abre o carregamento com \"%s\"; o aviso e o fechamento são suaves", async (platform, opening) => {
    jest.replaceProperty(Platform, "OS", platform);
    const animations = [];

    for (const step of [LOADING, NOTICE, LOADING, CLOSED]) {
      await show(step);
      animations.push(renderer.root.findByType(Modal).props.animationType);
    }

    expect(animations).toEqual([opening, "fade", opening, "fade"]);
  });

  it("sem aviso, some com o indicador, e não com um cartão vazio", async () => {
    await show(LOADING);
    await show(CLOSED);
    expect(shown()).toEqual([]);

    // O iPhone continua desenhando o conteúdo enquanto a janela some; o `Modal` do Jest, não. Por isso, aqui ele é
    // desenhado à parte.
    const { children } = renderer.root.findByType(Modal).props;
    act(() => renderer.unmount());
    act(() => {
      renderer = create(children);
    });
    expect(labelIn(renderer.root)).toBe("Entrando");
  });
});

describe("nas telas", () => {
  const PASSWORD = "NovaSenha@1";
  const NEW_PASSWORD = { "Nova senha": PASSWORD, "Confirmar nova senha": PASSWORD };
  const UNAVAILABLE = { status: 503 };

  /** As propriedades do primeiro elemento com esse rótulo e essa ação. */
  const find = (label, action, root = renderer.root) =>
    root.findAll(({ props }) => [props.label, props.accessibilityLabel].includes(label) && props[action])[0].props;

  /** Toca sem esperar a resposta, que fica pendente com a chamada. */
  const press = (label, root) =>
    act(async () => {
      find(label, "onPress", root).onPress();
    });

  it.each([
    ["login com a senha errada", {
      Screen: HomeScreen,
      typed: { "E-mail": "admin@sura.test", Senha: PASSWORD },
      start: "Entrar",
      call: [mockSession, "signIn"],
      failure: { status: 401, code: "AUTH_LOGIN_FAILED" },
      loading: "Entrando",
      notice: "Não foi possível entrar",
    }],
    ["primeiro acesso", {
      Screen: FirstAccessPasswordScreen,
      typed: NEW_PASSWORD,
      start: "Criar nova senha",
      call: [mockSession, "changeTemporaryPassword"],
      loading: "Criando nova senha",
      notice: "Não foi possível criar a senha",
    }],
    ["pedido do código", {
      Screen: ForgotPasswordScreen,
      typed: { "E-mail": "admin@sura.test" },
      start: "Enviar código",
      call: [authService, "forgotPassword"],
      loading: "Enviando código",
      notice: "Não foi possível enviar",
    }],
    ["verificação do código", {
      Screen: VerifyResetCodeScreen,
      typed: { "Código de verificação": "123456" },
      start: "Verificar código",
      call: [authService, "verifyPasswordCode"],
      loading: "Verificando código",
      notice: "Não foi possível verificar o código",
    }],
    ["reenvio do código", {
      Screen: VerifyResetCodeScreen,
      start: "Reenviar código",
      call: [authService, "forgotPassword"],
      loading: "Enviando código",
      notice: "Não foi possível enviar",
    }],
    ["nova senha", {
      Screen: ResetNewPasswordScreen,
      typed: NEW_PASSWORD,
      start: "Criar nova senha",
      call: [authService, "resetPassword"],
      loading: "Criando nova senha",
      notice: "Não foi possível criar a senha",
    }],
    ["inativar propriedade", {
      Screen: PropertyDetailsScreen,
      params: { id: MOCK_PROPERTIES.find(({ status }) => status === "active").id },
      start: "Inativar",
      call: [propertiesService, "getPropertyInactivationImpact"],
      loading: "Verificando a inativação",
      notice: "Não foi possível inativar agora",
    }],
    ["inativar setor", {
      Screen: SectorDetailsScreen,
      params: { id: "sector-qualidade" },
      start: "Inativar",
      call: [sectorsService, "getSectorInactivationImpact"],
      loading: "Verificando a inativação",
      notice: "Não foi possível inativar agora",
    }],
    ["inativar cargo", {
      Screen: JobTitleDetailsScreen,
      params: { id: "job-title-concierge" },
      start: "Inativar",
      call: [jobTitlesService, "getJobTitleInactivationImpact"],
      loading: "Verificando a inativação",
      notice: "Não foi possível inativar agora",
    }],
    ["retirar setor do tipo de propriedade", {
      Screen: TypeSectorsScreen,
      params: { type: "hotel" },
      unchecked: "Recepção",
      start: "Salvar alterações (1)",
      call: [sectorsService, "getPropertyTypeSectorsRemovalImpact"],
      loading: "Verificando a retirada",
      notice: "Não foi possível salvar agora",
    }],
    ["retirar cargo do setor", {
      Screen: SectorJobTitlesScreen,
      params: { id: "sector-recepcao" },
      unchecked: "Recepcionista",
      start: "Salvar alterações (1)",
      call: [sectorsService, "getSectorJobTitlesRemovalImpact"],
      loading: "Verificando a retirada",
      notice: "Não foi possível salvar agora",
    }],
  ])("%s: o aviso aparece na janela do carregamento, a única aberta, e fecha", async (_name, screen) => {
    const { Screen, params = {}, typed = {}, unchecked, start, call, failure = UNAVAILABLE, loading, notice } = screen;
    let refuse;
    jest.spyOn(...call).mockReturnValue(new Promise((_resolve, reject) => { refuse = reject; }));
    mockRoute.params = params;
    await act(async () => {
      renderer = create(<Screen />);
    });
    await act(async () => {});
    for (const [label, text] of Object.entries(typed)) {
      await act(async () => find(label, "onChangeText").onChangeText(text));
    }
    if (unchecked) await press(unchecked);

    await press(start);
    const [opened] = openWindows(renderer);
    expect(shown()).toEqual([loading]);

    await act(async () => refuse(new ApiRequestError("Texto do servidor.", failure)));
    expect(shown()).toEqual([notice]);
    expect(openWindows(renderer)[0] === opened).toBe(true);

    await press("Fechar", opened);
    expect(shown()).toEqual([]);
  });
});
