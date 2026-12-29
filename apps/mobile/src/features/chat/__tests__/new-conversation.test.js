// Nova conversa sobre o mock de cliente do Chat (SPEC-022, T051 e T056): a
// busca de colegas mostra nome, foto, cargo e propriedade, nunca telefone nem
// e-mail (cenário 1.1); "Nenhum colega encontrado" sem resultado; a busca só
// vai ao servidor com 2 caracteres ou mais; tocar num colega abre a conversa
// existente (cenário 1.3) ou criada; o colega indisponível não ganha conversa
// nova (cenário 1.4); e o colega inativo aparece com "(inativo)" na lista.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: {
      push: jest.fn(),
      replace: jest.fn(),
      back: jest.fn(),
      canGoBack: () => false,
    },
    useFocusEffect: (effect) => useEffect(effect, [effect]),
    useLocalSearchParams: () => ({}),
  };
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const { Text } = require("react-native");
const Avatar = require("@/components/ui/Avatar").default;
const Button = require("@/components/ui/Button").default;
const InlineAlert = require("@/components/ui/InlineAlert").default;
const SearchField = require("@/components/ui/SearchField").default;
const ColleagueRow = require("@/features/chat/components/ColleagueRow").default;
const ConversationRow = require("@/features/chat/components/ConversationRow").default;
const {
  OPEN_FAILURE,
  isSearchable,
  openFailureOf,
} = require("@/features/chat/new-conversation-model");
const chatService = require("@/services/chat/chat-service");
const { resetChatMock } = require("@/services/chat/chat-service.mock");
const { ApiRequestError } = require("@/services/http/errors");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const NewConversationScreen = require("../../../app/chat/new").default;
const ConversationListScreen = require("../../../app/chat/index").default;

const { CHAT_ERROR_CODES } = chatService;

const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const ADMIN = Object.freeze({ id: ADMIN_ACCOUNT.id, roles: [...ADMIN_ACCOUNT.roles] });
// Colegas das fixtures de Usuários: Carlos Menezes e Rafael Costa, ativos, e
// João Pereira, inativo. Carlos não tem conversa com Rafael nem com João.
const CARLOS = Object.freeze({ id: "user-2", roles: ["employee"] });
const RAFAEL_ID = "user-6";
const JOAO_ID = "user-4";

let renderer;

async function render(screen, user = CARLOS) {
  mockSession.user = user;
  await act(async () => {
    renderer = create(React.createElement(screen));
  });
}

// Digita e espera a busca sair do intervalo de digitação.
async function type(value) {
  await act(async () => {
    renderer.root.findByType(SearchField).props.onChangeText(value);
  });
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 350));
  });
}

async function tap(row) {
  await act(async () => {
    await row.props.onPress(row.props.profile);
  });
}

const rows = () => renderer.root.findAllByType(ColleagueRow);
const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);
const alerts = () => renderer.root.findAllByType(InlineAlert);
const buttonWithLabel = (label) =>
  renderer.root.findAllByType(Button).find((node) => node.props.label === label);
const contextOf = (user) => ({ roles: user.roles, userId: user.id });

beforeEach(() => {
  resetChatMock();
});

afterEach(() => {
  jest.restoreAllMocks();
  router.push.mockClear();
  router.replace.mockClear();
  act(() => renderer?.unmount());
  renderer = null;
});

describe("busca de colegas", () => {
  it("(cenário 1.1) mostra nome, cargo e propriedade do colega, sem telefone nem e-mail", async () => {
    const { items } = await chatService.searchChatDirectory({ search: "Rafael" }, contextOf(CARLOS));
    const rafael = items.find((item) => item.id === RAFAEL_ID);
    const spy = jest.spyOn(chatService, "searchChatDirectory");

    await render(NewConversationScreen);
    await type("Rafael");

    expect(spy).toHaveBeenCalledWith({ search: "Rafael", page: 1 }, contextOf(CARLOS));
    expect(rows().map((row) => row.props.profile.id)).toEqual(items.map((item) => item.id));
    expect(texts()).toContain(rafael.name);
    expect(texts()).toContain([rafael.jobTitle?.name, rafael.property?.name].filter(Boolean).join(" · "));
  });

  it("(cenário 1.1) mostra a foto e nunca o telefone nem o e-mail, mesmo que viessem", async () => {
    jest.spyOn(chatService, "searchChatDirectory").mockResolvedValue({
      items: [
        {
          id: "user-9",
          name: "Ana Souza",
          status: "active",
          photoUrl: "https://arquivos.sura.test/fotos/ana.jpg",
          jobTitle: { id: "job-title-recepcionista", name: "Recepcionista" },
          property: { id: "property-2", name: "Hotel Centro" },
          email: "ana@sura.test",
          phone: "11999999999",
        },
      ],
      pagination: { page: 1, pageSize: 20, totalItems: 1, totalPages: 1 },
    });

    await render(NewConversationScreen);
    await type("Ana");

    expect(texts()).toEqual(expect.arrayContaining(["Ana Souza", "Recepcionista · Hotel Centro"]));
    expect(rows()[0].findByType(Avatar).props.uri).toBe("https://arquivos.sura.test/fotos/ana.jpg");
    expect(JSON.stringify(texts())).not.toMatch(/ana@sura\.test|11999999999/);
    expect(
      renderer.root.findAllByProps({ accessibilityLabel: "Ana Souza, Recepcionista · Hotel Centro" }),
    ).not.toHaveLength(0);
  });

  it("(cenário 1.1) sem resultado mostra \"Nenhum colega encontrado\" e limpa a busca (CHAT 22.05)", async () => {
    await render(NewConversationScreen);
    await type("Zzzz inexistente");

    expect(rows()).toHaveLength(0);
    expect(texts()).toContain("Nenhum colega encontrado");

    await act(async () => {
      buttonWithLabel("Limpar busca").props.onPress();
    });
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 50));
    });

    expect(renderer.root.findByType(SearchField).props.value).toBe("");
    expect(rows().length).toBeGreaterThan(0);
  });

  it("(CHAT 22.06) antes de digitar, mostra as sugestões: a lista sem `search`", async () => {
    const spy = jest.spyOn(chatService, "searchChatDirectory");

    await render(NewConversationScreen);

    expect(spy).toHaveBeenCalledWith({ search: "", page: 1 }, contextOf(CARLOS));
    expect(texts()).toContain("SUGESTÕES");
    expect(rows().length).toBeGreaterThan(0);
    expect(rows().map((row) => row.props.profile.id)).not.toContain(CARLOS.id);
  });

  it("só busca pelo nome com 2 caracteres ou mais (contrato, `search`)", async () => {
    const spy = jest.spyOn(chatService, "searchChatDirectory");

    await render(NewConversationScreen);
    await type(" R ");

    // O termo curto não vai ao servidor: a tela continua nas sugestões.
    expect(spy.mock.calls.map(([args]) => args.search)).toEqual([""]);
    expect(texts()).toContain("SUGESTÕES");

    await type("Ra");
    expect(spy).toHaveBeenCalledWith({ search: "Ra", page: 1 }, contextOf(CARLOS));

    expect(isSearchable("a")).toBe(false);
    expect(isSearchable("  ab  ")).toBe(true);
    // O contrato conta caracteres: um emoji é 1, e sozinho teria o 400.
    expect(isSearchable("🙂")).toBe(false);
    await expect(
      chatService.searchChatDirectory({ search: "🙂" }, contextOf(CARLOS)),
    ).rejects.toMatchObject({ status: 400, details: { field: "search" } });
  });

  it("carrega a página seguinte e junta os colegas", async () => {
    const profile = (id) => ({ id, name: `Colega ${id}`, status: "active" });
    await render(NewConversationScreen);
    const spy = jest
      .spyOn(chatService, "searchChatDirectory")
      .mockResolvedValueOnce({
        items: [profile("a"), profile("b")],
        pagination: { page: 1, pageSize: 2, totalItems: 3, totalPages: 2 },
      })
      .mockResolvedValueOnce({
        items: [profile("c")],
        pagination: { page: 2, pageSize: 2, totalItems: 3, totalPages: 2 },
      });

    await type("Colega");
    expect(rows()).toHaveLength(2);
    // O total vem do servidor, não só do que está na tela.
    expect(texts()).toContain("COLEGAS · 3");

    await act(async () => {
      await buttonWithLabel("Carregar mais colegas").props.onPress();
    });

    expect(spy).toHaveBeenLastCalledWith({ search: "Colega", page: 2 }, contextOf(CARLOS));
    expect(rows().map((row) => row.props.profile.id)).toEqual(["a", "b", "c"]);
    expect(buttonWithLabel("Carregar mais colegas")).toBeUndefined();
  });
});

describe("abrir a conversa", () => {
  it("(cenário 1.3) com conversa existente, abre a mesma conversa (200)", async () => {
    await render(NewConversationScreen, ADMIN);
    await type("Carlos");

    const carlos = rows().find((row) => row.props.profile.id === CARLOS.id);
    await tap(carlos);

    expect(router.replace).toHaveBeenCalledWith(`/chat/${encodeURIComponent(IDS.direct)}`);
  });

  it("sem conversa, cria e abre a conversa nova (201), que aparece na lista de quem abriu", async () => {
    const spy = jest.spyOn(chatService, "openDirectConversation");

    await render(NewConversationScreen);
    await type("Rafael");
    await tap(rows().find((row) => row.props.profile.id === RAFAEL_ID));

    expect(spy).toHaveBeenCalledWith({ userId: RAFAEL_ID }, contextOf(CARLOS));
    const created = await spy.mock.results[0].value;
    expect(created).toMatchObject({ type: "direct", counterpart: { id: RAFAEL_ID } });
    expect(router.replace).toHaveBeenCalledWith(`/chat/${encodeURIComponent(created.id)}`);

    const { items } = await chatService.listConversations({}, contextOf(CARLOS));
    expect(items.map((item) => item.id)).toContain(created.id);
  });

  it("(cenário 1.4) colega inativado depois da busca: não abre conversa nova e explica o motivo", async () => {
    // O colega estava ativo na busca e foi inativado antes do toque: o
    // servidor recusa com 409 `CONVERSATION_USER_UNAVAILABLE`.
    jest.spyOn(chatService, "searchChatDirectory").mockResolvedValue({
      items: [{ id: JOAO_ID, name: "João Pereira", status: "active" }],
      pagination: { page: 1, pageSize: 20, totalItems: 1, totalPages: 1 },
    });
    const open = jest.spyOn(chatService, "openDirectConversation");

    await render(NewConversationScreen);
    await type("João");
    await tap(rows()[0]);

    await expect(open.mock.results[0].value).rejects.toMatchObject({
      status: 409,
      code: CHAT_ERROR_CODES.CONVERSATION_USER_UNAVAILABLE,
    });
    expect(router.replace).not.toHaveBeenCalled();
    expect(alerts()[0].props).toMatchObject({
      title: "Não é possível iniciar esta conversa",
      description: "João Pereira não está disponível para conversas. O cadastro pode ter sido inativado.",
    });
    // A busca é refeita, e o colega pode ser tocado de novo, sem bloqueio.
    const searches = chatService.searchChatDirectory.mock.calls.filter(([args]) => args.search === "João");
    expect(searches).toHaveLength(2);
    expect(rows()[0].props.disabled).toBe(false);
  });

  it("colaborador ainda não ativo recebe o aviso de acesso inativo", async () => {
    jest
      .spyOn(chatService, "openDirectConversation")
      .mockRejectedValueOnce(
        new ApiRequestError("Ação não permitida", {
          status: 409,
          code: CHAT_ERROR_CODES.CONVERSATION_ACTION_NOT_ALLOWED,
        }),
      );

    await render(NewConversationScreen);
    await type("Rafael");
    await tap(rows()[0]);

    expect(alerts()[0].props.title).toBe("Não é possível iniciar conversas");
    expect(router.replace).not.toHaveBeenCalled();
  });

  it("classifica as recusas", () => {
    expect(openFailureOf(null)).toBeNull();
    expect(openFailureOf({ status: 0, code: "NETWORK_ERROR" })).toBe(OPEN_FAILURE.OFFLINE);
    expect(openFailureOf({ status: 409, code: CHAT_ERROR_CODES.CONVERSATION_USER_UNAVAILABLE })).toBe(
      OPEN_FAILURE.USER_UNAVAILABLE,
    );
    expect(openFailureOf({ status: 409, code: CHAT_ERROR_CODES.CONVERSATION_ACTION_NOT_ALLOWED })).toBe(
      OPEN_FAILURE.NOT_ALLOWED,
    );
    const forbidden = (requiredPermission) => ({ status: 403, code: "FORBIDDEN", details: { requiredPermission } });
    expect(openFailureOf(forbidden("chat.restrictedProfiles.contact"))).toBe(OPEN_FAILURE.RESTRICTED_PROFILE);
    expect(openFailureOf(forbidden("chat.channels.create"))).toBe(OPEN_FAILURE.ERROR);
    expect(openFailureOf({ status: 400, code: "VALIDATION_ERROR" })).toBe(OPEN_FAILURE.ERROR);
  });
});

describe("estados", () => {
  it("erro na busca mostra a falha com Tentar novamente", async () => {
    await render(NewConversationScreen);
    const spy = jest
      .spyOn(chatService, "searchChatDirectory")
      .mockRejectedValueOnce(
        new ApiRequestError("Indisponível", { status: 503, code: "SERVICE_UNAVAILABLE" }),
      );
    await type("Rafael");

    expect(texts()).toContain("Não foi possível buscar os colegas");
    expect(rows()).toHaveLength(0);

    await act(async () => {
      buttonWithLabel("Tentar novamente").props.onPress();
    });

    expect(spy).toHaveBeenCalledTimes(2);
    expect(rows().length).toBeGreaterThan(0);
  });

  it("sem conexão na busca, nenhum colega pode ser tocado", async () => {
    await render(NewConversationScreen);
    jest
      .spyOn(chatService, "searchChatDirectory")
      .mockRejectedValueOnce(new ApiRequestError("Falha de rede", { status: 0, code: "NETWORK_ERROR" }));
    await type("Rafael");

    expect(texts()).toContain("Sem conexão");
    expect(rows()).toHaveLength(0);
  });

  it("sem conexão ao abrir, a criação fica bloqueada até a busca voltar a responder", async () => {
    const open = jest
      .spyOn(chatService, "openDirectConversation")
      .mockRejectedValueOnce(new ApiRequestError("Falha de rede", { status: 0, code: "NETWORK_ERROR" }));

    await render(NewConversationScreen);
    await type("Rafael");
    await tap(rows()[0]);

    expect(alerts()[0].props.title).toBe("Sem conexão");
    expect(rows().every((row) => row.props.disabled)).toBe(true);

    // O toque bloqueado não chega ao servidor.
    await tap(rows()[0]);
    expect(open).toHaveBeenCalledTimes(1);

    await act(async () => {
      buttonWithLabel("Tentar novamente").props.onPress();
    });

    expect(alerts()).toHaveLength(0);
    expect(rows().every((row) => !row.props.disabled)).toBe(true);
  });
});

describe("lista de conversas", () => {
  it("o colega inativo aparece com \"(inativo)\" na lista", async () => {
    await render(ConversationListScreen, ADMIN);

    const inactive = renderer.root
      .findAllByType(ConversationRow)
      .find((row) => row.props.conversation.id === IDS.directInactive);

    expect(inactive.props.conversation.counterpart).toMatchObject({ status: "inactive" });
    expect(texts()).toContain("João Pereira (inativo)");
  });

  it("\"Nova conversa\" abre a busca de colegas", async () => {
    await render(ConversationListScreen);

    await act(async () => {
      buttonWithLabel("Nova conversa").props.onPress();
    });

    expect(router.push).toHaveBeenCalledWith("/chat/new");
  });

  it("sem conexão, \"Nova conversa\" fica bloqueada", async () => {
    jest
      .spyOn(chatService, "listConversations")
      .mockRejectedValueOnce(new ApiRequestError("Falha de rede", { status: 0, code: "NETWORK_ERROR" }));

    await render(ConversationListScreen);

    expect(buttonWithLabel("Nova conversa").props.disabled).toBe(true);
  });
});
