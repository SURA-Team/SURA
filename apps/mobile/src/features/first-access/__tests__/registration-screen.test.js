// Autocadastro do primeiro acesso (SPEC-017, US1 e US2; USR 17.01 a 17.06 e
// 17.20). O Serviço de Usuários é simulado em cada teste.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

jest.mock("expo-router", () => ({
  router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => false },
  useFocusEffect: () => {},
}));
jest.mock("expo-image", () => ({ Image: "ExpoImage" }));
jest.mock("expo-image-picker", () => ({
  requestMediaLibraryPermissionsAsync: jest.fn(async () => ({ granted: true })),
  launchImageLibraryAsync: jest.fn(async () => ({ canceled: true })),
}));
jest.mock("react-native-safe-area-context", () => ({
  SafeAreaView: ({ children }) => children,
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/components/layout/KeyboardAwareScrollView", () => {
  const React = require("react");
  const { View } = require("react-native");
  return React.forwardRef(function MockScrollView({ children }, ref) {
    React.useImperativeHandle(ref, () => ({ scrollTo: jest.fn() }));
    return React.createElement(View, { testID: "scroll-content" }, children);
  });
});
jest.mock("@/services/users/users-service", () => ({
  completeMyRegistration: jest.fn(),
  lookupAddressByPostalCode: jest.fn(),
  uploadProfilePhoto: jest.fn(),
}));
const mockAuth = {
  accessStage: "registration",
  finishRegistration: jest.fn(),
  signOut: jest.fn(async () => {}),
  user: { id: "user-9", email: "marina.souza@gmail.com" },
};
jest.mock("@/hooks/useAuth", () => () => mockAuth);

const React = require("react");
const { act, create } = require("react-test-renderer");
const { TextInput } = require("react-native");
const { router } = require("expo-router");
const usersService = require("@/services/users/users-service");
const RegistrationScreen = require("../../../app/first-access/registration").default;

let renderer;

async function render() {
  await act(async () => {
    renderer = create(React.createElement(RegistrationScreen));
  });
}

function texts(root = renderer.root) {
  return root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function button(label) {
  const [found] = renderer.root.findAll(
    (node) =>
      node.props.accessibilityRole === "button" &&
      node.props.accessibilityLabel === label &&
      typeof node.props.onPress !== "undefined",
  );
  if (!found) throw new Error(`Botão "${label}" não encontrado`);
  return found;
}

function hasButton(label) {
  return renderer.root.findAll(
    (node) => node.props.accessibilityRole === "button" && node.props.accessibilityLabel === label,
  ).length > 0;
}

async function press(label) {
  await act(async () => {
    await button(label).props.onPress?.();
  });
}

function input(placeholder) {
  return renderer.root.find(
    (node) => node.type === TextInput && node.props.placeholder === placeholder,
  );
}

async function type(placeholder, text) {
  await act(async () => {
    input(placeholder).props.onChangeText(text);
  });
}

async function fillData() {
  await type("Ex.: Marina", "Marina");
  await type("Ex.: Souza", "Souza");
  await type("000.000.000-00", "52998224725");
  await type("(00) 00000-0000", "41987654321");
}

async function fillAddressAndContinue() {
  usersService.lookupAddressByPostalCode.mockResolvedValueOnce({
    postalCode: "80010000",
    street: "Rua XV de Novembro",
    district: "Centro",
    city: "Curitiba",
    state: "PR",
  });
  await type("00000-000", "80010000");
  await type("Ex.: 1200", "1200");
  await press("Continuar: Perfil");
}

async function goToReview() {
  await render();
  await fillData();
  await press("Continuar: Endereço");
  await fillAddressAndContinue();
  await press("Pular por agora");
}

afterEach(() => {
  act(() => renderer?.unmount());
  jest.clearAllMocks();
});

describe("US1 — preencher e criar a conta", () => {
  it("cenário 1: etapa Dados com \"Etapa 1 de 4 · cerca de 3 min\" e só nome, sobrenome, CPF e telefone (T006)", async () => {
    await render();

    expect(texts()).toEqual(expect.arrayContaining([
      "Seus dados pessoais",
      "Seus dados são protegidos e usados só para o seu acesso.",
      "Etapa 1 de 4 · cerca de 3 min",
      "Só do Brasil, com DDD.",
    ]));
    const labels = [...new Set(texts().filter((text) =>
      ["Nome", "Sobrenome", "CPF", "Telefone", "E-mail de acesso"].includes(text),
    ))];
    expect(labels).toEqual(["Nome", "Sobrenome", "CPF", "Telefone"]);
  });

  it("cenário 2: dados válidos e \"Continuar: Endereço\" levam ao Endereço, com Dados concluída (T007)", async () => {
    await render();
    await fillData();
    await press("Continuar: Endereço");

    expect(texts()).toContain("Seu endereço");
    expect(texts()).toContain("Etapa 2 de 4 · cerca de 3 min");
    // O nó de Dados fica liberado para voltar: a etapa foi concluída.
    const dataNode = renderer.root.find(
      (node) => node.props.accessibilityLabel === "Etapa 1 de 4: Dados" && node.props.accessibilityState,
    );
    expect(dataNode.props.accessibilityState.disabled).toBeFalsy();
  });

  it("cenário 3: \"Editar\" de cada bloco volta à etapa com os dados mantidos (T008)", async () => {
    await goToReview();

    await press("Editar dados pessoais");
    expect(input("Ex.: Marina").props.value).toBe("Marina");
    expect(input("(00) 00000-0000").props.value).toBe("(41) 98765-4321");

    await press("Continuar: Endereço");
    await press("Continuar: Perfil");
    await press("Continuar: Revisão");
    await press("Editar endereço");
    expect(input("00000-000").props.value).toBe("80010-000");
    expect(input("Ex.: 1200").props.value).toBe("1200");

    // Caso de borda: voltar uma etapa mantém os dados.
    await press("Voltar");
    expect(input("Ex.: Souza").props.value).toBe("Souza");
  });

  it("cenário 4: só a resposta de sucesso mostra o USR 17.20, com \"Ir para o início\" (T009)", async () => {
    let resolveRegistration;
    usersService.completeMyRegistration.mockImplementationOnce(
      () => new Promise((resolve) => { resolveRegistration = resolve; }),
    );
    await goToReview();

    await act(async () => {
      button("Criar conta").props.onPress();
    });
    expect(texts()).not.toContain("Conta criada!");
    expect(router.replace).not.toHaveBeenCalledWith("/home");

    await act(async () => resolveRegistration({ id: "user-9", status: "active" }));
    expect(texts()).toEqual(expect.arrayContaining([
      "Conta criada!",
      "Sua conta está pronta e você já entrou.",
      "Se você enviou uma foto de perfil, ela passa por uma verificação rápida.",
    ]));
    await press("Ir para o início");
    expect(mockAuth.finishRegistration).toHaveBeenCalled();
  });

  it("caso de borda: fechar o app antes de concluir mantém o cadastro pendente e volta ao formulário vazio (T009)", async () => {
    await render();
    await fillData();
    act(() => renderer.unmount());

    expect(usersService.completeMyRegistration).not.toHaveBeenCalled();
    expect(mockAuth.finishRegistration).not.toHaveBeenCalled();

    await render();
    expect(input("Ex.: Marina").props.value).toBe("");
  });

  it("cenário 5: as ações ficam na barra fixa, fora do conteúdo rolável (T010)", async () => {
    await render();
    const scroll = renderer.root.find((node) => node.props.testID === "scroll-content");
    const footer = renderer.root.find((node) => node.props.testID === "first-access-footer");
    const inside = (root, label) =>
      root.findAll((node) => node.props.accessibilityLabel === label).length > 0;

    for (const label of ["Cancelar", "Continuar: Endereço"]) {
      expect(inside(footer, label)).toBe(true);
      expect(inside(scroll, label)).toBe(false);
    }
  });

  it("cenário 6: \"Cancelar\" encerra a sessão e abre o login, sem guardar o preenchido (T079)", async () => {
    await render();
    await fillData();
    // A etapa Dados não tem "Voltar": a saída é o "Cancelar".
    expect(hasButton("Voltar")).toBe(false);

    await press("Cancelar");

    expect(mockAuth.signOut).toHaveBeenCalled();
    expect(router.replace).toHaveBeenCalledWith("/");

    act(() => renderer.unmount());
    await render();
    expect(input("Ex.: Marina").props.value).toBe("");
    expect(input("000.000.000-00").props.value).toBe("");
  });
});

describe("US2 — dados inválidos e CPF já usado", () => {
  it("cenário 1: nome e sobrenome vazios com as mensagens do USR 17.04, sem avançar (T017)", async () => {
    await render();
    await type("000.000.000-00", "52998224725");
    await type("(00) 00000-0000", "41987654321");
    await press("Continuar: Endereço");

    expect(texts()).toEqual(expect.arrayContaining(["Informe seu nome.", "Informe seu sobrenome."]));
    expect(texts()).toContain("Seus dados pessoais");
  });

  it("cenário 2: telefone fora da regra com \"Informe um telefone com DDD.\", no lugar da ajuda (T017)", async () => {
    await render();
    await fillData();
    await type("(00) 00000-0000", "9876543");
    await press("Continuar: Endereço");

    expect(texts()).toContain("Informe um telefone com DDD.");
    expect(texts()).not.toContain("Só do Brasil, com DDD.");
    expect(texts()).toContain("Seus dados pessoais");
  });

  it.each(["123.456.789-00", "111.111.111-11"])(
    "cenário 3: CPF %p com \"Informe um CPF válido.\" (T017)",
    async (cpf) => {
      await render();
      await fillData();
      await type("000.000.000-00", cpf);
      await press("Continuar: Endereço");

      expect(texts()).toContain("Informe um CPF válido.");
      expect(texts()).toContain("Seus dados pessoais");
    },
  );

  it("cenário 4: CPF já usado volta a Dados com a mensagem e sem \"Já tenho conta — Entrar\" (T018)", async () => {
    usersService.completeMyRegistration.mockRejectedValueOnce({
      status: 409,
      code: "USER_CPF_ALREADY_IN_USE",
    });
    await goToReview();
    await press("Criar conta");

    expect(texts()).toContain("Seus dados pessoais");
    expect(texts()).toContain("Este CPF já tem uma conta na rede.");
    expect(texts().join(" ")).not.toContain("Já tenho conta");
    expect(texts()).not.toContain("A conta não foi criada");
  });

  it("cenário 5: `details.fields` em Dados e Endereço marca todos, abre Dados e mostra o aviso (T019)", async () => {
    usersService.completeMyRegistration.mockRejectedValueOnce({
      status: 400,
      code: "VALIDATION_ERROR",
      details: { field: "phone", reason: "invalid_area_code", fields: ["phone", "address.city"] },
    });
    await goToReview();
    await press("Criar conta");

    expect(texts()).toEqual(expect.arrayContaining([
      "Seus dados pessoais",
      "A conta não foi criada",
      "Corrija os campos destacados para criar a conta.",
      "Informe um telefone com DDD.",
    ]));

    // O campo do Endereço continua marcado ao chegar lá.
    await type("(00) 00000-0000", "41987654321");
    await press("Continuar: Endereço");
    expect(texts()).toContain("Seu endereço");
    expect(texts()).toContain("Campo obrigatório.");
  });

  it("cenário 5, sem `fields`: só o `field` e sem o aviso (T019)", async () => {
    usersService.completeMyRegistration.mockRejectedValueOnce({
      status: 400,
      code: "VALIDATION_ERROR",
      details: { field: "lastName" },
    });
    await goToReview();
    await press("Criar conta");

    expect(texts()).toContain("Informe seu sobrenome.");
    expect(texts()).not.toContain("A conta não foi criada");
  });

  it("cenário 6: o limite de recusas por CPF volta a Dados com o aviso do USR 17.22 (T020)", async () => {
    usersService.completeMyRegistration.mockRejectedValue({
      status: 429,
      code: "USER_CPF_ATTEMPTS_EXCEEDED",
      retryAfterSeconds: 3600,
    });
    await goToReview();
    await press("Criar conta");

    expect(texts()).toEqual(expect.arrayContaining([
      "Seus dados pessoais",
      "Muitas tentativas com CPF já cadastrado",
      "Tente de novo amanhã ou fale com o RH.",
    ]));
    expect(texts()).not.toContain("A conta não foi criada");
    // Os botões seguem disponíveis; o aviso fica só na etapa Dados.
    expect(button("Continuar: Endereço").props.accessibilityState?.disabled).toBeFalsy();
    await press("Continuar: Endereço");
    expect(texts()).not.toContain("Muitas tentativas com CPF já cadastrado");

    // Um novo envio repete a recusa enquanto o servidor a mantiver.
    await press("Continuar: Perfil");
    await press("Pular por agora");
    await press("Criar conta");
    expect(texts()).toContain("Muitas tentativas com CPF já cadastrado");
    expect(usersService.completeMyRegistration).toHaveBeenCalledTimes(2);
  });

  it("cenário 6: outro 429, sem o código do limite, é a falha genérica do USR 17.19 (T020)", async () => {
    usersService.completeMyRegistration.mockRejectedValueOnce({ status: 429, code: "RATE_LIMIT_EXCEEDED" });
    await goToReview();
    await press("Criar conta");

    expect(texts()).toContain("Confira seus dados");
    expect(texts()).not.toContain("Muitas tentativas com CPF já cadastrado");
    expect(hasButton("Tentar novamente")).toBe(true);
  });
});
