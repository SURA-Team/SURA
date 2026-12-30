// Categorias pessoais (SPEC-034, T061 e T062, só a lógica): a validação do
// nome pelo contrato, a leitura das recusas, as trocas na lista e no
// `viewerMarks`, e `useMessageCategories` — lista com `maxCategories` (cenário
// 3.1), criar, nome repetido (CHAT 34.13, cenário 3.5), a 21ª (cenário 3.6),
// renomear (3.3), excluir (3.4), categorizar com várias (CHAT 34.15, 3.2), as
// recusas de quem saiu e da mensagem inexistente (D-034-3 e D-034-4) e sem
// conexão (CHAT 34.18). As telas ficam nos blocos do fim (T061, T063 e T064):
// aba Categorias vazia e preenchida (CHAT 34.11 e 34.12), nova categoria e nome
// repetido (CHAT 34.13), excluir com confirmação (CHAT 34.14), categorizar pelo
// menu de ações (CHAT 34.15) e a lista da categoria (CHAT 34.16 e 34.17).
// Renomear (T065, CHAT 34.19), o limite de 20 (T066, CHAT 34.20), o contador do
// nome e o carregamento (CHAT 34.22) seguem as respostas da UX/UI (Suricato
// ef322258, de 2026-12-15).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null };
const mockParams = { id: undefined, categoryId: undefined };
// Sem conexão nas telas: o estado que `useRealtimeStatus` devolve.
const mockRealtimeStatus = { isOffline: false, hide: () => {} };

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
    useLocalSearchParams: () => mockParams,
  };
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));
jest.mock("@/features/chat/useRealtimeStatus", () => () => ({
  isOffline: mockRealtimeStatus.isOffline,
  reconnectedNotice: null,
  hideReconnectedNotice: mockRealtimeStatus.hide,
}));

jest.mock("expo-network", () => ({
  getNetworkStateAsync: jest.fn(async () => ({ isConnected: true, isInternetReachable: true })),
  addNetworkStateListener: jest.fn(() => ({ remove: jest.fn() })),
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const {
  CATEGORY_NAME_PROBLEM,
  CATEGORY_REFUSAL,
  categoryIdsOf,
  categoryNameLength,
  categoryRefsFor,
  categoryRefusalOf,
  hasCategorySelectionChanged,
  toggleCategoryId,
  validateCategoryName,
  withCategories,
  withCategoryAdded,
  withCategoryRenamed,
  withCategoryReplaced,
  withMessagesCountAdjusted,
  withoutCategory,
  withoutCategoryMark,
} = require("@/features/chat/message-categories-model");
const useMessageCategories = require("@/features/chat/useMessageCategories").default;
const { createMessageCategoriesStore } = require("@/features/chat/useMessageCategories");
const { LOAD_STATUS } = require("@/features/chat/useConversationMessages");
const saved = require("@/services/chat/saved-messages-service");
const chat = require("@/services/chat/chat-service");
const { resetChatMock } = require("@/services/chat/chat-service.mock");
const { resetSavedMessagesMock } = require("@/services/chat/saved-messages-service.mock");
const { realtimeClient } = require("@/services/chat/realtime/realtime-client");
const { ApiRequestError } = require("@/services/http/errors");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");

const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const ADMIN = { roles: [...ADMIN_ACCOUNT.roles], userId: ADMIN_ACCOUNT.id };
const CARLOS = { roles: ["employee"], userId: "user-2" };

const category = (id, name, messagesCount = 0) => ({
  id,
  name,
  messagesCount,
  createdAt: "2026-12-01T10:00:00Z",
});
const apiError = (status, code) => new ApiRequestError("recusa", { status, code });

function deferred() {
  let resolve;
  let reject;
  const promise = new Promise((ok, fail) => {
    resolve = ok;
    reject = fail;
  });

  return { promise, resolve, reject };
}

async function flush() {
  for (let round = 0; round < 3; round += 1) {
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 0));
    });
  }
}

describe("nome da categoria pelo contrato (MessageCategoryInput)", () => {
  it("tira os espaços das pontas e aceita de 1 a 40 caracteres", () => {
    expect(validateCategoryName("  Escalas  ")).toEqual({ name: "Escalas", problem: null });
    expect(validateCategoryName("a".repeat(40)).problem).toBeNull();
  });

  it("recusa tabulação ou quebra de linha numa ponta, como o servidor", () => {
    expect(validateCategoryName("\tEscalas").problem).toBe(CATEGORY_NAME_PROBLEM.CONTROL_CHARACTER);
    expect(validateCategoryName("Escalas\n").problem).toBe(CATEGORY_NAME_PROBLEM.CONTROL_CHARACTER);
  });

  it("recusa vazio, só espaços e nome que não é texto", () => {
    expect(validateCategoryName("").problem).toBe(CATEGORY_NAME_PROBLEM.EMPTY);
    expect(validateCategoryName("   ").problem).toBe(CATEGORY_NAME_PROBLEM.EMPTY);
    expect(validateCategoryName(undefined).problem).toBe(CATEGORY_NAME_PROBLEM.EMPTY);
  });

  it("recusa mais de 40, contando por ponto de código", () => {
    expect(validateCategoryName("a".repeat(41)).problem).toBe(CATEGORY_NAME_PROBLEM.TOO_LONG);
    // Cada emoji é 1 ponto de código e 2 unidades de UTF-16.
    expect(validateCategoryName("😀".repeat(40)).problem).toBeNull();
    expect(categoryNameLength(" 😀😀 ")).toBe(2);
  });

  it("recusa caractere de controle no meio do nome", () => {
    expect(validateCategoryName("Esca\nlas").problem).toBe(
      CATEGORY_NAME_PROBLEM.CONTROL_CHARACTER,
    );
    expect(validateCategoryName("Esca\u0085las").problem).toBe(
      CATEGORY_NAME_PROBLEM.CONTROL_CHARACTER,
    );
  });
});

describe("recusas e trocas puras das categorias", () => {
  it("lê as recusas conhecidas pelo código e ignora as outras", () => {
    expect(categoryRefusalOf(apiError(409, "MESSAGE_CATEGORY_NAME_TAKEN"))).toBe(
      CATEGORY_REFUSAL.NAME_TAKEN,
    );
    expect(categoryRefusalOf(apiError(409, "MESSAGE_CATEGORY_LIMIT_REACHED"))).toBe(
      CATEGORY_REFUSAL.LIMIT_REACHED,
    );
    expect(categoryRefusalOf(apiError(404, "MESSAGE_CATEGORY_NOT_FOUND"))).toBe(
      CATEGORY_REFUSAL.CATEGORY_NOT_FOUND,
    );
    expect(categoryRefusalOf(apiError(404, "CONVERSATION_NOT_FOUND"))).toBe(
      CATEGORY_REFUSAL.CONVERSATION_NOT_FOUND,
    );
    expect(categoryRefusalOf(apiError(404, "MESSAGE_NOT_FOUND"))).toBe(
      CATEGORY_REFUSAL.MESSAGE_NOT_FOUND,
    );
    expect(categoryRefusalOf(apiError(503, "SERVICE_UNAVAILABLE"))).toBeNull();
    expect(categoryRefusalOf(new Error("rede"))).toBeNull();
  });

  it("acrescenta ao fim, troca no lugar e tira da lista, sem copiar quando nada muda", () => {
    const items = [category("c1", "Escalas"), category("c2", "Fornecedores")];

    expect(withCategoryAdded(items, category("c3", "Hóspedes")).map((c) => c.id)).toEqual([
      "c1",
      "c2",
      "c3",
    ]);
    expect(withCategoryAdded(items, category("c1", "Escalas"))).toBe(items);
    expect(withCategoryReplaced(items, category("c1", "Plantões"))[0].name).toBe("Plantões");
    expect(withCategoryReplaced(items, category("c9", "X"))).toBe(items);
    expect(withoutCategory(items, "c1").map((c) => c.id)).toEqual(["c2"]);
    expect(withoutCategory(items, "c9")).toBe(items);
  });

  it("ajusta o messagesCount pela diferença, sem ficar negativo", () => {
    const items = [category("c1", "A", 2), category("c2", "B", 0), category("c3", "C", 5)];

    const adjusted = withMessagesCountAdjusted(items, ["c1", "c2"], ["c2", "c3"]);
    expect(adjusted.map((c) => c.messagesCount)).toEqual([1, 0, 6]);
    expect(withMessagesCountAdjusted(items, ["c2"], ["c2"])).toBe(items);
    expect(withMessagesCountAdjusted([category("c1", "A", 0)], ["c1"], [])[0].messagesCount).toBe(
      0,
    );
  });

  it("marca e desmarca na seleção e diz se ela mudou, sem contar a ordem", () => {
    expect(toggleCategoryId(["c1"], "c2")).toEqual(["c1", "c2"]);
    expect(toggleCategoryId(["c1", "c2"], "c1")).toEqual(["c2"]);
    expect(hasCategorySelectionChanged(["c1", "c2"], ["c2", "c1"])).toBe(false);
    expect(hasCategorySelectionChanged(["c1"], ["c2"])).toBe(true);
    expect(hasCategorySelectionChanged([], ["c1"])).toBe(true);
  });

  it("troca as categorias da mensagem na ordem da lista, mantendo a favorita", () => {
    const items = [category("c1", "Escalas"), category("c2", "Fornecedores")];
    const message = { id: "m1", viewerMarks: { favorite: true, categories: [] } };

    const refs = categoryRefsFor(items, ["c2", "c1", "c9"]);
    expect(refs).toEqual([
      { id: "c1", name: "Escalas" },
      { id: "c2", name: "Fornecedores" },
    ]);
    const categorized = withCategories(message, refs);
    expect(categorized.viewerMarks).toEqual({ favorite: true, categories: refs });
    expect(categoryIdsOf(categorized)).toEqual(["c1", "c2"]);
    expect(categoryIdsOf({ id: "m2" })).toEqual([]);
  });

  it("leva o nome novo e a exclusão da categoria ao viewerMarks (cenários 3.3 e 3.4)", () => {
    const message = {
      id: "m1",
      viewerMarks: { favorite: false, categories: [{ id: "c1", name: "Escalas" }] },
    };

    expect(withCategoryRenamed(message, category("c1", "Plantões")).viewerMarks.categories).toEqual(
      [{ id: "c1", name: "Plantões" }],
    );
    expect(withCategoryRenamed(message, category("c9", "X"))).toBe(message);
    expect(withoutCategoryMark(message, "c1").viewerMarks.categories).toEqual([]);
    expect(withoutCategoryMark(message, "c9")).toBe(message);
  });
});

describe("createMessageCategoriesStore", () => {
  let deps;
  let store;

  beforeEach(() => {
    deps = {
      listMessageCategories: jest.fn(async () => ({
        items: [category("c1", "Escalas", 2), category("c2", "Fornecedores", 1)],
        maxCategories: 20,
      })),
      createMessageCategory: jest.fn(async ({ name }) => category("c3", name)),
      renameMessageCategory: jest.fn(async (id, { name }) => category(id, name, 2)),
      deleteMessageCategory: jest.fn(async () => null),
      setMessageCategories: jest.fn(async () => null),
      isOffline: jest.fn(() => false),
      subscribeResync: jest.fn(() => () => {}),
    };
    store = createMessageCategoriesStore(ADMIN, { deps });
  });

  afterEach(() => store.dispose());

  async function started() {
    store.start();
    await flush();
  }

  it("começa carregando e fica preenchida com o maxCategories do servidor (cenário 3.1)", async () => {
    expect(store.getSnapshot().status).toBe(LOAD_STATUS.LOADING);
    await started();

    const state = store.getSnapshot();
    expect(state.status).toBe(LOAD_STATUS.READY);
    expect(state.items.map((c) => c.name)).toEqual(["Escalas", "Fornecedores"]);
    expect(state.maxCategories).toBe(20);
    expect(deps.listMessageCategories).toHaveBeenCalledWith(ADMIN);
  });

  it("com a lista na tela, a recarga que falha a mantém; sem lista, fica em erro (CHAT 34.18)", async () => {
    deps.listMessageCategories.mockRejectedValueOnce(new Error("rede"));
    await started();
    expect(store.getSnapshot().status).toBe(LOAD_STATUS.ERROR);

    store.load();
    await flush();
    expect(store.getSnapshot().items).toHaveLength(2);
    deps.listMessageCategories.mockRejectedValueOnce(new Error("rede"));
    store.load();
    await flush();
    expect(store.getSnapshot()).toMatchObject({ status: LOAD_STATUS.READY });
    expect(store.getSnapshot().items).toHaveLength(2);
  });

  it("cria com o nome sem espaços nas pontas e põe a categoria ao fim (cenário 3.1)", async () => {
    await started();

    const result = await store.createCategory("  Hóspedes VIP ");
    expect(deps.createMessageCategory).toHaveBeenCalledWith({ name: "Hóspedes VIP" }, ADMIN);
    expect(result).toEqual({ ok: true, category: category("c3", "Hóspedes VIP") });
    expect(store.getSnapshot().items.map((c) => c.id)).toEqual(["c1", "c2", "c3"]);
  });

  it("nome inválido não chama o servidor e devolve o problema", async () => {
    await started();

    await expect(store.createCategory("   ")).resolves.toEqual({
      ok: false,
      refusal: CATEGORY_REFUSAL.INVALID_NAME,
      problem: CATEGORY_NAME_PROBLEM.EMPTY,
    });
    await expect(store.renameCategory("c1", "a".repeat(41))).resolves.toMatchObject({
      refusal: CATEGORY_REFUSAL.INVALID_NAME,
      problem: CATEGORY_NAME_PROBLEM.TOO_LONG,
    });
    expect(deps.createMessageCategory).not.toHaveBeenCalled();
    expect(deps.renameMessageCategory).not.toHaveBeenCalled();
  });

  it("devolve a quem chamou o nome repetido e o limite de 20, sem mudar a lista (cenários 3.5 e 3.6)", async () => {
    await started();
    const taken = apiError(409, "MESSAGE_CATEGORY_NAME_TAKEN");
    deps.createMessageCategory.mockRejectedValueOnce(taken);

    await expect(store.createCategory("escalas")).resolves.toEqual({
      ok: false,
      refusal: CATEGORY_REFUSAL.NAME_TAKEN,
      error: taken,
    });
    deps.createMessageCategory.mockRejectedValueOnce(apiError(409, "MESSAGE_CATEGORY_LIMIT_REACHED"));
    await expect(store.createCategory("Nova")).resolves.toMatchObject({
      ok: false,
      refusal: CATEGORY_REFUSAL.LIMIT_REACHED,
    });
    expect(store.getSnapshot().items).toHaveLength(2);
  });

  it("rejeita com o erro do serviço nas falhas que não são recusa", async () => {
    await started();
    const failure = apiError(503, "SERVICE_UNAVAILABLE");
    deps.createMessageCategory.mockRejectedValueOnce(failure);

    await expect(store.createCategory("Nova")).rejects.toBe(failure);
  });

  it("sem conexão, não chama nada e devolve a recusa (CHAT 34.18)", async () => {
    await started();
    deps.isOffline.mockReturnValue(true);
    const message = { id: "m1", conversationId: "conv-1" };

    for (const result of [
      await store.createCategory("Nova"),
      await store.renameCategory("c1", "Plantões"),
      await store.deleteCategory("c1"),
      await store.setMessageCategories(message, ["c1"]),
    ]) {
      expect(result).toEqual({ ok: false, refusal: CATEGORY_REFUSAL.OFFLINE });
    }
    expect(deps.createMessageCategory).not.toHaveBeenCalled();
    expect(deps.renameMessageCategory).not.toHaveBeenCalled();
    expect(deps.deleteMessageCategory).not.toHaveBeenCalled();
    expect(deps.setMessageCategories).not.toHaveBeenCalled();
    expect(store.getSnapshot().items).toHaveLength(2);
  });

  it("ignora o segundo toque enquanto a mesma operação está em curso", async () => {
    await started();
    const pending = deferred();
    deps.createMessageCategory.mockReturnValueOnce(pending.promise);

    const first = store.createCategory("Nova");
    await expect(store.createCategory("Nova")).resolves.toEqual({
      ok: false,
      refusal: CATEGORY_REFUSAL.BUSY,
    });
    pending.resolve(category("c3", "Nova"));
    await expect(first).resolves.toMatchObject({ ok: true });
    expect(deps.createMessageCategory).toHaveBeenCalledTimes(1);
  });

  it("renomeia no mesmo lugar, com o nome gravado pelo servidor (cenário 3.3)", async () => {
    await started();

    const result = await store.renameCategory("c1", " Plantões ");
    expect(deps.renameMessageCategory).toHaveBeenCalledWith("c1", { name: "Plantões" }, ADMIN);
    expect(result).toMatchObject({ ok: true, category: { id: "c1", name: "Plantões" } });
    expect(store.getSnapshot().items.map((c) => c.name)).toEqual(["Plantões", "Fornecedores"]);
  });

  it("exclui e tira da lista (cenário 3.4); a que já sumiu também sai, com a recusa", async () => {
    await started();

    await expect(store.deleteCategory("c1")).resolves.toEqual({ ok: true });
    expect(deps.deleteMessageCategory).toHaveBeenCalledWith("c1", ADMIN);
    expect(store.getSnapshot().items.map((c) => c.id)).toEqual(["c2"]);

    deps.renameMessageCategory.mockRejectedValueOnce(apiError(404, "MESSAGE_CATEGORY_NOT_FOUND"));
    await expect(store.renameCategory("c2", "Outro")).resolves.toMatchObject({
      refusal: CATEGORY_REFUSAL.CATEGORY_NOT_FOUND,
    });
    expect(store.getSnapshot().items).toEqual([]);
  });

  it("categoriza com várias, devolve a mensagem marcada e ajusta as contagens (cenário 3.2)", async () => {
    await started();
    const message = {
      id: "m1",
      conversationId: "conv-1",
      viewerMarks: { favorite: true, categories: [{ id: "c1", name: "Escalas" }] },
    };

    const result = await store.setMessageCategories(message, ["c2", "c1", "c2"]);
    expect(deps.setMessageCategories).toHaveBeenCalledWith(
      "conv-1",
      "m1",
      { categoryIds: ["c2", "c1"] },
      ADMIN,
    );
    expect(result.ok).toBe(true);
    expect(result.message.viewerMarks).toEqual({
      favorite: true,
      categories: [
        { id: "c1", name: "Escalas" },
        { id: "c2", name: "Fornecedores" },
      ],
    });
    expect(store.getSnapshot().items.map((c) => c.messagesCount)).toEqual([2, 2]);

    await store.setMessageCategories(result.message, []);
    expect(store.getSnapshot().items.map((c) => c.messagesCount)).toEqual([1, 1]);
  });

  it("sem viewerMarks conhecido, busca a lista de novo para as contagens", async () => {
    await started();
    deps.listMessageCategories.mockClear();

    await store.setMessageCategories({ id: "m1", conversationId: "conv-1" }, ["c1"]);
    await flush();
    expect(deps.listMessageCategories).toHaveBeenCalledTimes(1);
  });

  it("devolve a recusa de quem saiu e da mensagem excluída (D-034-3 e D-034-4)", async () => {
    await started();
    const message = { id: "m1", conversationId: "conv-1", viewerMarks: { favorite: false, categories: [] } };
    deps.setMessageCategories.mockRejectedValueOnce(apiError(404, "CONVERSATION_NOT_FOUND"));
    await expect(store.setMessageCategories(message, ["c1"])).resolves.toMatchObject({
      ok: false,
      refusal: CATEGORY_REFUSAL.CONVERSATION_NOT_FOUND,
    });
    deps.setMessageCategories.mockRejectedValueOnce(apiError(404, "MESSAGE_NOT_FOUND"));
    await expect(store.setMessageCategories(message, ["c1"])).resolves.toMatchObject({
      refusal: CATEGORY_REFUSAL.MESSAGE_NOT_FOUND,
    });
    expect(store.getSnapshot().items.map((c) => c.messagesCount)).toEqual([2, 1]);
  });

  it("descarta a resposta e a assinatura ao sair", async () => {
    const pending = deferred();
    const unsubscribe = jest.fn();
    deps.subscribeResync.mockReturnValue(unsubscribe);
    deps.listMessageCategories.mockReturnValueOnce(pending.promise);
    store.start();
    store.dispose();

    pending.resolve({ items: [category("c1", "Escalas")], maxCategories: 20 });
    await flush();
    expect(unsubscribe).toHaveBeenCalled();
    expect(store.getSnapshot().status).toBe(LOAD_STATUS.LOADING);
  });
});

describe("categorias sobre o mock de cliente", () => {
  let renderer;
  let result;

  function Probe({ context }) {
    result = useMessageCategories(context);
    return null;
  }

  async function render(context) {
    await act(async () => {
      renderer = create(React.createElement(Probe, { context }));
    });
    await flush();
  }

  async function run(operation) {
    let outcome;
    await act(async () => {
      outcome = await operation();
    });

    return outcome;
  }

  beforeEach(() => {
    resetChatMock();
    resetSavedMessagesMock();
  });

  afterEach(() => {
    act(() => renderer?.unmount());
    renderer = null;
    realtimeClient.stop();
  });

  it("fica vazia e, depois de criar, preenchida só para quem criou (cenário 3.1)", async () => {
    await render(ADMIN);
    expect(result).toMatchObject({ isEmpty: true, maxCategories: 20, canEdit: true });

    const created = await run(() => result.createCategory("Escalas"));
    expect(created.ok).toBe(true);
    expect(result.items.map((c) => c.name)).toEqual(["Escalas"]);

    const ofCarlos = await saved.listMessageCategories(CARLOS);
    expect(ofCarlos.items).toEqual([]);
  });

  it("recusa o nome repetido com outras maiúsculas e a 21ª categoria (cenários 3.5 e 3.6)", async () => {
    await render(ADMIN);
    await run(() => result.createCategory("Escalas"));

    const taken = await run(() => result.createCategory("ESCALAS"));
    expect(taken).toMatchObject({ ok: false, refusal: CATEGORY_REFUSAL.NAME_TAKEN });

    for (let index = 2; index <= 20; index += 1) {
      await run(() => result.createCategory(`Categoria ${index}`));
    }
    expect(result.items).toHaveLength(20);
    const limit = await run(() => result.createCategory("Vigésima primeira"));
    expect(limit).toMatchObject({ ok: false, refusal: CATEGORY_REFUSAL.LIMIT_REACHED });
    expect(result.items).toHaveLength(20);
  });

  it("categoriza uma mensagem com duas, renomeia e exclui sem apagar a mensagem (cenários 3.2 a 3.4)", async () => {
    await render(ADMIN);
    const first = (await run(() => result.createCategory("Escalas"))).category;
    const second = (await run(() => result.createCategory("Fornecedores"))).category;
    const page = await chat.listConversationMessages(IDS.group, {}, ADMIN);
    const message = page.items[page.items.length - 1];

    const categorized = await run(() =>
      result.setMessageCategories(message, [second.id, first.id]),
    );
    expect(categorized.ok).toBe(true);
    expect(categorized.message.viewerMarks.categories.map((c) => c.name)).toEqual([
      "Escalas",
      "Fornecedores",
    ]);
    expect(result.items.map((c) => c.messagesCount)).toEqual([1, 1]);
    const inSecond = await saved.listCategoryMessages(second.id, {}, ADMIN);
    expect(inSecond.items.map((item) => item.message.id)).toEqual([message.id]);

    await run(() => result.renameCategory(first.id, "Plantões"));
    const inFirst = await saved.listCategoryMessages(first.id, {}, ADMIN);
    expect(inFirst.items[0].message.viewerMarks.categories.map((c) => c.name)).toEqual([
      "Plantões",
      "Fornecedores",
    ]);

    await expect(run(() => result.deleteCategory(first.id))).resolves.toEqual({ ok: true });
    expect(result.items.map((c) => c.name)).toEqual(["Fornecedores"]);
    const after = await chat.listConversationMessages(IDS.group, {}, ADMIN);
    expect(after.items.some((item) => item.id === message.id)).toBe(true);
  });

  it("quem saiu da conversa não categoriza mais (404, D-034-3)", async () => {
    await render(CARLOS);
    const own = (await run(() => result.createCategory("Escalas"))).category;
    const page = await chat.listConversationMessages(IDS.group, {}, CARLOS);
    const message = page.items[page.items.length - 1];
    await chat.leaveConversation(IDS.group, {}, CARLOS);

    const refusal = await run(() => result.setMessageCategories(message, [own.id]));
    expect(refusal).toMatchObject({ ok: false, refusal: CATEGORY_REFUSAL.CONVERSATION_NOT_FOUND });
  });

  it("a categoria de outra pessoa responde como inexistente", async () => {
    const ofCarlos = await saved.createMessageCategory({ name: "Escalas" }, CARLOS);
    await render(ADMIN);
    const page = await chat.listConversationMessages(IDS.group, {}, ADMIN);
    const message = page.items[page.items.length - 1];

    const refusal = await run(() => result.setMessageCategories(message, [ofCarlos.id]));
    expect(refusal).toMatchObject({ ok: false, refusal: CATEGORY_REFUSAL.CATEGORY_NOT_FOUND });
  });
});

// --- Telas (T063 e T064) ---------------------------------------------------------

const {
  DeviceEventEmitter,
  KeyboardAvoidingView,
  Platform,
  StyleSheet,
  Text,
  TextInput,
  View,
} = require("react-native");
const { router } = require("expo-router");
const AppModal = require("@/components/ui/AppModal").default;
const CategorizeSheet = require("@/features/chat/components/CategorizeSheet").default;
const CategoryNameSheet = require("@/features/chat/components/CategoryNameSheet").default;
const {
  CATEGORY_NAME_TAKEN_MESSAGE,
  categoryLimitMessageOf,
  categoryNameCounterOf,
} = require("@/features/chat/components/CategoryNameSheet");
const { CATEGORY_FAILURES } = require("../../../app/chat/saved/index");
const { SAVED_ACTION_FAILURES } = require("@/features/chat/components/MessageActions/saved-sections");
const { ActionBar } = require("@/features/chat/components/ChatParts");
const {
  categoriesCountLabelOf,
  categoryMessagesLabelOf,
  deleteCategoryDescriptionOf,
} = require("@/features/chat/components/CategoryRow");
const MessageBubble = require("@/features/chat/components/MessageBubble").default;
const { SAVED_OFFLINE_NOTICE } = require("../../../app/chat/saved/index");
const SavedMessagesScreen = require("../../../app/chat/saved/index").default;
const CategoryMessagesScreen = require("../../../app/chat/saved/categories/[categoryId]").default;
const { categorySubtitleOf } = require("../../../app/chat/saved/categories/[categoryId]");
const ConversationScreen = require("../../../app/chat/[id]/index").default;
const { markUserInteraction, resetUserActivity } = require("@/services/chat/realtime/user-activity");

const ADMIN_USER = Object.freeze({ id: ADMIN_ACCOUNT.id, roles: [...ADMIN_ACCOUNT.roles] });

describe("textos das categorias", () => {
  it("monta o total, as mensagens, a frase de excluir e o subtítulo da lista (CHAT 34.11, 34.14, 34.16 e 34.17)", () => {
    expect(categoriesCountLabelOf(4, 20)).toBe("4 de 20 categorias");
    expect(categoryMessagesLabelOf(6)).toBe("6 mensagens");
    expect(categoryMessagesLabelOf(1)).toBe("1 mensagem");
    expect(categoryMessagesLabelOf(0)).toBe("0 mensagens");
    expect(deleteCategoryDescriptionOf(3)).toBe(
      "As 3 mensagens marcadas só perdem esta categoria. Elas continuam nas conversas.",
    );
    expect(deleteCategoryDescriptionOf(1)).toBe(
      "A mensagem marcada só perde esta categoria. Ela continua na conversa.",
    );
    expect(deleteCategoryDescriptionOf(0)).toBe("Nenhuma mensagem está nesta categoria.");
    expect(categorySubtitleOf(6)).toBe("6 mensagens · categoria pessoal");
    expect(categorySubtitleOf(1)).toBe("1 mensagem · categoria pessoal");
    expect(categorySubtitleOf(0)).toBe("Categoria pessoal");
  });

  it("aviso do limite, contador do nome e avisos de falha (Suricato ef322258)", () => {
    expect(categoryLimitMessageOf(20)).toBe("Você chegou a 20 categorias. Exclua uma para criar outra.");
    expect(categoryLimitMessageOf(null)).toBe("Você chegou a 20 categorias. Exclua uma para criar outra.");
    expect(categoryNameCounterOf("Contatos úteis")).toBe("14/40");
    expect(categoryNameCounterOf("  Escalas ")).toBe("7/40");
    expect(categoryNameCounterOf("")).toBe("0/40");
    expect(CATEGORY_FAILURES).toEqual({
      create: "Não deu para criar a categoria. Confira a internet e tente de novo.",
      rename: "Não deu para renomear a categoria. Confira a internet e tente de novo.",
      delete: "Não deu para excluir a categoria. Confira a internet e tente de novo.",
    });
    expect(SAVED_ACTION_FAILURES.categorize.title).toBe(
      "Não deu para salvar as categorias da mensagem. Confira a internet e tente de novo.",
    );
    expect(SAVED_ACTION_FAILURES.createCategory.title).toBe(CATEGORY_FAILURES.create);
  });
});

describe("telas das categorias", () => {
  let screen;

  async function renderScreen(Screen, user, params = {}) {
    mockSession.user = user;
    mockParams.id = params.id;
    mockParams.categoryId = params.categoryId;
    realtimeClient.start({ roles: user.roles, userId: user.id });
    await act(async () => {
      screen = create(React.createElement(Screen));
    });
    await flush();
  }

  const texts = () =>
    screen.root.findAllByType(Text).map((node) => node.props.children).filter((text) => typeof text === "string");
  const pressablesByLabel = (label) =>
    screen.root.findAll((node) => node.props.accessibilityLabel === label && typeof node.props.onPress === "function");
  const pressableByLabel = (label) => pressablesByLabel(label)[0];
  const nameInput = () =>
    screen.root.findAllByType(TextInput).find((node) => node.props.accessibilityLabel === "NOME DA CATEGORIA");
  const modalTitled = (title) => screen.root.findAllByType(AppModal).find((modal) => modal.props.title === title);
  const bubbleOf = (messageId) =>
    screen.root
      .findAllByType(MessageBubble)
      .find((bubble) => bubble.props.message.id === messageId && bubble.props.onLongPress);

  async function press(label) {
    await act(async () => {
      await pressableByLabel(label).props.onPress();
    });
    await flush();
  }

  async function type(text) {
    await act(async () => nameInput().props.onChangeText(text));
  }

  async function openCategoriesTab(user = ADMIN_USER) {
    await renderScreen(SavedMessagesScreen, user);
    await press("Categorias");
  }

  beforeEach(() => {
    resetChatMock();
    resetSavedMessagesMock();
    resetUserActivity();
    markUserInteraction();
    mockRealtimeStatus.isOffline = false;
    router.push.mockClear();
  });

  afterEach(() => {
    act(() => screen?.unmount());
    screen = null;
    realtimeClient.stop();
    jest.restoreAllMocks();
  });

  describe("Mensagens salvas, aba Categorias", () => {
    it("vazia: Nenhuma categoria ainda e a barra Nova categoria (CHAT 34.12)", async () => {
      await openCategoriesTab();

      const tab = pressableByLabel("Categorias");
      expect(tab.props.accessibilityState).toEqual({ selected: true });
      expect(texts()).toEqual(
        expect.arrayContaining([
          "Nenhuma categoria ainda",
          "Crie até 20 categorias pessoais para organizar mensagens importantes.",
        ]),
      );
      expect(texts()).not.toContain("Nenhuma mensagem favorita");
      expect(pressablesByLabel("Nova categoria")).toHaveLength(1);
    });

    it("preenchida: total, nomes e mensagens de cada uma, só para quem criou (CHAT 34.11, cenário 3.1)", async () => {
      const escalas = await saved.createMessageCategory({ name: "Escalas" }, ADMIN);
      await saved.createMessageCategory({ name: "Fornecedores" }, ADMIN);
      await saved.setMessageCategories(IDS.group, "msg-group-1", { categoryIds: [escalas.id] }, ADMIN);
      await openCategoriesTab();

      expect(texts()).toEqual(
        expect.arrayContaining([
          "2 de 20 categorias",
          "+ Nova categoria",
          "Escalas",
          "1 mensagem",
          "Fornecedores",
          "0 mensagens",
        ]),
      );
      expect(texts().indexOf("Escalas")).toBeLessThan(texts().indexOf("Fornecedores"));
      expect(pressablesByLabel("Nova categoria")).toHaveLength(2);
      await expect(saved.listMessageCategories(CARLOS)).resolves.toMatchObject({ items: [] });
    });

    it("tocar numa categoria abre a lista dela", async () => {
      const escalas = await saved.createMessageCategory({ name: "Escalas" }, ADMIN);
      await openCategoriesTab();

      await press("Escalas, 0 mensagens");

      expect(router.push).toHaveBeenCalledWith(`/chat/saved/categories/${escalas.id}`);
    });

    it("cria pela folha e recusa o nome repetido com outras maiúsculas (CHAT 34.13, cenários 3.1 e 3.5)", async () => {
      await saved.createMessageCategory({ name: "Contatos úteis" }, ADMIN);
      const createSpy = jest.spyOn(saved, "createMessageCategory");
      await openCategoriesTab();

      await press("Nova categoria");
      const sheet = screen.root.findByType(CategoryNameSheet);
      expect(sheet.props.visible).toBe(true);
      expect(texts()).toEqual(expect.arrayContaining(["Nova categoria", "NOME DA CATEGORIA"]));
      expect(pressableByLabel("Criar categoria").props.disabled).toBe(true);

      await type("CONTATOS ÚTEIS");
      await press("Criar categoria");
      expect(texts()).toContain(CATEGORY_NAME_TAKEN_MESSAGE);
      expect(nameInput().props.accessibilityState).toMatchObject({ invalid: true });
      expect(pressableByLabel("Criar categoria").props.disabled).toBe(true);
      expect(screen.root.findByType(CategoryNameSheet).props.visible).toBe(true);

      await type("  Escalas ");
      expect(texts()).not.toContain(CATEGORY_NAME_TAKEN_MESSAGE);
      await press("Criar categoria");

      expect(createSpy).toHaveBeenLastCalledWith({ name: "Escalas" }, expect.objectContaining({ userId: ADMIN.userId }));
      expect(screen.root.findByType(CategoryNameSheet).props.visible).toBe(false);
      expect(texts()).toEqual(expect.arrayContaining(["2 de 20 categorias", "Contatos úteis", "Escalas"]));
    });

    it("no Android, a folha fica acima do teclado, encolha ou não a janela com ele (AJUSTE-039)", async () => {
      jest.replaceProperty(Platform, "OS", "android");
      await openCategoriesTab();
      await press("Nova categoria");
      const frame = () => screen.root.findByType(KeyboardAvoidingView).findAllByType(View)[0].props;
      const spaceBelow = () => StyleSheet.flatten(frame().style).paddingBottom;
      const windowSized = (height) =>
        act(async () =>
          frame().onLayout({ nativeEvent: { layout: { x: 0, y: 0, width: 390, height } }, persist: () => {} }),
        );

      await windowSized(800);
      expect(spaceBelow()).toBe(0);
      await act(async () =>
        DeviceEventEmitter.emit("keyboardDidShow", { endCoordinates: { screenY: 500, height: 252 } }),
      );
      expect(spaceBelow()).toBe(300);

      await windowSized(500);
      expect(spaceBelow()).toBe(0);
      await act(async () => DeviceEventEmitter.emit("keyboardDidHide", { endCoordinates: { height: 0 } }));
    });

    it("com 20 categorias, criar fica indisponível com o aviso do limite (CHAT 34.20, cenário 3.6, T066)", async () => {
      for (let index = 1; index <= 20; index += 1) {
        await saved.createMessageCategory({ name: `Categoria ${index}` }, ADMIN);
      }
      await openCategoriesTab();

      expect(texts()).toEqual(
        expect.arrayContaining(["20 de 20 categorias", "Você chegou a 20 categorias. Exclua uma para criar outra."]),
      );
      const creators = pressablesByLabel("Nova categoria");
      expect(creators).toHaveLength(2);
      expect(creators.every((node) => node.props.disabled === true)).toBe(true);
      expect(screen.root.findByType(ActionBar).props.note).toBe(categoryLimitMessageOf(20));
    });

    it("abaixo do limite, a barra não tem o aviso", async () => {
      await saved.createMessageCategory({ name: "Escalas" }, ADMIN);
      await openCategoriesTab();

      expect(screen.root.findByType(ActionBar).props.note).toBeNull();
      expect(pressablesByLabel("Nova categoria").every((node) => node.props.disabled === false)).toBe(true);
    });

    it("se o servidor recusar a 21ª mesmo assim, o aviso do limite vira erro no campo (T066)", async () => {
      for (let index = 1; index <= 19; index += 1) {
        await saved.createMessageCategory({ name: `Categoria ${index}` }, ADMIN);
      }
      await openCategoriesTab();
      // Outro aparelho criou a 20ª depois da carga.
      await saved.createMessageCategory({ name: "Categoria 20" }, ADMIN);

      await press("Nova categoria");
      await type("Vigésima primeira");
      await press("Criar categoria");

      expect(screen.root.findByType(CategoryNameSheet).props.visible).toBe(true);
      expect(texts()).toContain("Você chegou a 20 categorias. Exclua uma para criar outra.");
      expect(nameInput().props.accessibilityState).toMatchObject({ invalid: true });
      expect(pressableByLabel("Criar categoria").props.disabled).toBe(true);
      expect(screen.root.findAllByType(AppModal).every((modal) => !modal.props.visible)).toBe(true);
    });

    it("o campo mostra o contador N/40, aceita até 40 e não tem aviso de tamanho (CHAT 34.13)", async () => {
      await openCategoriesTab();

      await press("Nova categoria");
      expect(nameInput().props.maxLength).toBe(40);
      expect(texts()).toContain("0/40");
      await type("Contatos úteis");
      expect(texts()).toContain("14/40");
    });

    it("carregando: o esqueleto do CHAT 34.09 na aba Categorias, sem a barra (CHAT 34.22)", async () => {
      jest.spyOn(saved, "listMessageCategories").mockReturnValue(new Promise(() => {}));
      await openCategoriesTab();

      expect(pressableByLabel("Categorias").props.accessibilityState).toEqual({ selected: true });
      expect(screen.root.findAll((node) => node.props.testID === "skeleton-row" && node.type === "View")).toHaveLength(3);
      expect(screen.root.findAllByType(ActionBar)).toHaveLength(0);
    });

    it("renomeia pelo lápis na mesma folha, com o nome atual e Salvar (CHAT 34.19, cenário 3.3, T065)", async () => {
      const escalas = await saved.createMessageCategory({ name: "Escalas" }, ADMIN);
      await saved.setMessageCategories(IDS.group, "msg-group-1", { categoryIds: [escalas.id] }, ADMIN);
      const renameSpy = jest.spyOn(saved, "renameMessageCategory");
      await openCategoriesTab();

      await press("Renomear a categoria Escalas");
      expect(screen.root.findByType(CategoryNameSheet).props.visible).toBe(true);
      expect(texts()).toEqual(expect.arrayContaining(["Renomear categoria", "NOME DA CATEGORIA", "7/40"]));
      expect(nameInput().props.value).toBe("Escalas");
      expect(pressablesByLabel("Criar categoria")).toHaveLength(0);

      await type("Escalas da semana");
      await press("Salvar");

      expect(renameSpy).toHaveBeenCalledWith(escalas.id, { name: "Escalas da semana" }, expect.anything());
      expect(screen.root.findByType(CategoryNameSheet).props.visible).toBe(false);
      expect(texts()).toEqual(expect.arrayContaining(["Escalas da semana", "1 mensagem"]));
      expect(texts()).not.toContain("Escalas");
    });

    it("renomear para um nome repetido mostra o mesmo erro do CHAT 34.13", async () => {
      await saved.createMessageCategory({ name: "Escalas" }, ADMIN);
      await saved.createMessageCategory({ name: "Contatos úteis" }, ADMIN);
      await openCategoriesTab();

      await press("Renomear a categoria Escalas");
      await type("contatos ÚTEIS");
      await press("Salvar");

      expect(screen.root.findByType(CategoryNameSheet).props.visible).toBe(true);
      expect(texts()).toContain(CATEGORY_NAME_TAKEN_MESSAGE);
      expect(pressableByLabel("Salvar").props.disabled).toBe(true);
    });

    it("a falha ao renomear avisa com o texto da UX/UI", async () => {
      await saved.createMessageCategory({ name: "Escalas" }, ADMIN);
      jest.spyOn(saved, "renameMessageCategory").mockRejectedValue(new ApiRequestError("falha", { status: 503 }));
      await openCategoriesTab();

      await press("Renomear a categoria Escalas");
      await type("Turnos");
      await press("Salvar");

      expect(screen.root.findByType(CategoryNameSheet).props.visible).toBe(false);
      const failure = modalTitled(CATEGORY_FAILURES.rename);
      expect(failure.props.visible).toBe(true);
      expect(failure.props.description).toBeUndefined();
    });

    it("a falha ao criar e ao excluir avisa com os textos da UX/UI", async () => {
      await saved.createMessageCategory({ name: "Escalas" }, ADMIN);
      jest.spyOn(saved, "createMessageCategory").mockRejectedValue(new ApiRequestError("falha", { status: 503 }));
      jest.spyOn(saved, "deleteMessageCategory").mockRejectedValue(new ApiRequestError("falha", { status: 503 }));
      await openCategoriesTab();

      await press("Nova categoria");
      await type("Turnos");
      await press("Criar categoria");
      expect(modalTitled(CATEGORY_FAILURES.create).props.visible).toBe(true);
      await act(async () => modalTitled(CATEGORY_FAILURES.create).props.onRequestClose());

      await press("Excluir a categoria Escalas");
      const confirmation = modalTitled("Excluir a categoria “Escalas”?");
      expect(confirmation.props.description).toBe("Nenhuma mensagem está nesta categoria.");
      await act(async () => {
        await confirmation.props.primaryAction.onPress();
      });
      await flush();
      expect(modalTitled(CATEGORY_FAILURES.delete).props.visible).toBe(true);
    });

    it("o lápis fica indisponível sem conexão", async () => {
      await saved.createMessageCategory({ name: "Escalas" }, ADMIN);
      mockRealtimeStatus.isOffline = true;
      await openCategoriesTab();

      expect(pressableByLabel("Renomear a categoria Escalas").props.disabled).toBe(true);
    });

    it("exclui depois da confirmação, e as mensagens só perdem a categoria (CHAT 34.14, cenário 3.4)", async () => {
      const escalas = await saved.createMessageCategory({ name: "Escalas" }, ADMIN);
      await saved.setMessageCategories(IDS.group, "msg-group-1", { categoryIds: [escalas.id] }, ADMIN);
      await saved.setMessageCategories(IDS.group, "msg-group-2", { categoryIds: [escalas.id] }, ADMIN);
      const deleteSpy = jest.spyOn(saved, "deleteMessageCategory");
      await openCategoriesTab();

      await press("Excluir a categoria Escalas");
      const confirmation = modalTitled("Excluir a categoria “Escalas”?");
      expect(confirmation.props.visible).toBe(true);
      expect(confirmation.props.description).toBe(
        "As 2 mensagens marcadas só perdem esta categoria. Elas continuam nas conversas.",
      );
      expect(confirmation.props.primaryAction.label).toBe("Sim, excluir");
      expect(confirmation.props.secondaryAction.label).toBe("Cancelar");
      expect(deleteSpy).not.toHaveBeenCalled();

      await act(async () => {
        await confirmation.props.primaryAction.onPress();
        confirmation.props.onRequestClose();
      });
      await flush();

      expect(deleteSpy).toHaveBeenCalledWith(escalas.id, expect.anything());
      expect(texts()).toContain("Nenhuma categoria ainda");
      const page = await chat.listConversationMessages(IDS.group, {}, ADMIN);
      expect(page.items.map((item) => item.id)).toEqual(expect.arrayContaining(["msg-group-1", "msg-group-2"]));
    });

    it("cancelar a confirmação não exclui", async () => {
      await saved.createMessageCategory({ name: "Escalas" }, ADMIN);
      const deleteSpy = jest.spyOn(saved, "deleteMessageCategory");
      await openCategoriesTab();

      await press("Excluir a categoria Escalas");
      const confirmation = modalTitled("Excluir a categoria “Escalas”?");
      await act(async () => confirmation.props.onRequestClose());

      const closed = screen.root
        .findAllByType(AppModal)
        .find((modal) => modal.props.primaryAction?.label === "Sim, excluir");
      expect(closed.props.visible).toBe(false);
      expect(deleteSpy).not.toHaveBeenCalled();
      expect(texts()).toContain("Escalas");
    });

    it("sem conexão: a faixa, a lista visível, criar e excluir indisponíveis (CHAT 34.18)", async () => {
      await saved.createMessageCategory({ name: "Escalas" }, ADMIN);
      mockRealtimeStatus.isOffline = true;
      await openCategoriesTab();

      expect(texts()).toEqual(expect.arrayContaining([SAVED_OFFLINE_NOTICE, "Escalas"]));
      expect(pressableByLabel("Excluir a categoria Escalas").props.disabled).toBe(true);
      expect(pressablesByLabel("Nova categoria").every((node) => node.props.disabled === true)).toBe(true);
    });
  });

  describe("Categorizar no menu de ações (CHAT 34.15)", () => {
    async function openConversation() {
      await renderScreen(ConversationScreen, ADMIN_USER, { id: IDS.group });
    }

    async function openCategorize(messageId) {
      await act(async () => bubbleOf(messageId).props.onLongPress());
      await press("Categorizar");
    }

    it("marca várias categorias e salva; a mensagem aparece na lista de cada uma (cenário 3.2)", async () => {
      const vip = await saved.createMessageCategory({ name: "Hóspedes VIP" }, ADMIN);
      await saved.createMessageCategory({ name: "Contatos úteis" }, ADMIN);
      const procedures = await saved.createMessageCategory({ name: "Procedimentos" }, ADMIN);
      const setSpy = jest.spyOn(saved, "setMessageCategories");
      await openConversation();

      await act(async () => bubbleOf("msg-group-1").props.onLongPress());
      expect(texts()).toEqual(expect.arrayContaining(["Categorizar", "Organize nas suas categorias"]));
      await press("Categorizar");

      expect(screen.root.findAllByType(CategorizeSheet)).toHaveLength(1);
      expect(texts()).toEqual(expect.arrayContaining(["Hóspedes VIP", "Contatos úteis", "Procedimentos", "Nova categoria"]));
      expect(pressableByLabel("Hóspedes VIP").props.accessibilityState).toMatchObject({ checked: false });

      await press("Hóspedes VIP");
      await press("Procedimentos");
      expect(pressableByLabel("Procedimentos").props.accessibilityState).toMatchObject({ checked: true });
      await press("Salvar");

      expect(setSpy).toHaveBeenCalledWith(
        IDS.group,
        "msg-group-1",
        { categoryIds: [vip.id, procedures.id] },
        expect.objectContaining({ userId: ADMIN.userId }),
      );
      expect(screen.root.findAllByType(CategorizeSheet)).toHaveLength(0);
      expect(bubbleOf("msg-group-1").props.message.viewerMarks.categories.map((c) => c.name)).toEqual([
        "Hóspedes VIP",
        "Procedimentos",
      ]);
      for (const category of [vip, procedures]) {
        const page = await saved.listCategoryMessages(category.id, {}, ADMIN);
        expect(page.items.map((item) => item.message.id)).toEqual(["msg-group-1"]);
      }
    });

    it("abre com as categorias da mensagem marcadas; sem mudança, Salvar só fecha", async () => {
      const vip = await saved.createMessageCategory({ name: "Hóspedes VIP" }, ADMIN);
      await saved.setMessageCategories(IDS.group, "msg-group-1", { categoryIds: [vip.id] }, ADMIN);
      const setSpy = jest.spyOn(saved, "setMessageCategories");
      await openConversation();

      await openCategorize("msg-group-1");
      expect(pressableByLabel("Hóspedes VIP").props.accessibilityState).toMatchObject({ checked: true });
      await press("Salvar");

      expect(setSpy).not.toHaveBeenCalled();
      expect(screen.root.findAllByType(CategorizeSheet)).toHaveLength(0);
    });

    it("Nova categoria abre a folha do nome e a categoria criada entra na lista já marcada (034-17)", async () => {
      const setSpy = jest.spyOn(saved, "setMessageCategories");
      await openConversation();
      await openCategorize("msg-group-1");

      await press("Nova categoria");
      expect(screen.root.findByType(CategoryNameSheet).props.visible).toBe(true);
      await type("Escalas");
      await press("Criar categoria");

      expect(screen.root.findByType(CategoryNameSheet).props.visible).toBe(false);
      expect(screen.root.findAllByType(CategorizeSheet)).toHaveLength(1);
      expect(pressableByLabel("Escalas").props.accessibilityState).toMatchObject({ checked: true });

      await press("Salvar");
      const [escalas] = (await saved.listMessageCategories(ADMIN)).items;
      expect(setSpy).toHaveBeenCalledWith(IDS.group, "msg-group-1", { categoryIds: [escalas.id] }, expect.anything());
    });

    it("com 20 categorias, Nova categoria fica indisponível com o aviso do limite (T066)", async () => {
      for (let index = 1; index <= 20; index += 1) {
        await saved.createMessageCategory({ name: `Categoria ${index}` }, ADMIN);
      }
      await openConversation();
      await openCategorize("msg-group-1");

      expect(pressableByLabel("Nova categoria").props.disabled).toBe(true);
      expect(texts()).toContain("Você chegou a 20 categorias. Exclua uma para criar outra.");
    });

    it("se o servidor recusar a 21ª, o aviso vira erro no campo da folha aberta de Categorizar", async () => {
      for (let index = 1; index <= 19; index += 1) {
        await saved.createMessageCategory({ name: `Categoria ${index}` }, ADMIN);
      }
      await openConversation();
      await openCategorize("msg-group-1");
      await saved.createMessageCategory({ name: "Categoria 20" }, ADMIN);

      await press("Nova categoria");
      await type("Vigésima primeira");
      await press("Criar categoria");

      expect(screen.root.findByType(CategoryNameSheet).props.visible).toBe(true);
      expect(texts()).toContain("Você chegou a 20 categorias. Exclua uma para criar outra.");
      expect(screen.root.findAllByType(CategorizeSheet)).toHaveLength(1);
    });

    it("a recusa do servidor fecha a folha com aviso (D-034-4)", async () => {
      const vip = await saved.createMessageCategory({ name: "Hóspedes VIP" }, ADMIN);
      jest
        .spyOn(saved, "setMessageCategories")
        .mockRejectedValue(new ApiRequestError("recusa", { status: 404, code: "MESSAGE_NOT_FOUND" }));
      await openConversation();

      await openCategorize("msg-group-1");
      await press("Hóspedes VIP");
      await press("Salvar");

      expect(screen.root.findAllByType(CategorizeSheet)).toHaveLength(0);
      expect(modalTitled(SAVED_ACTION_FAILURES.categorize.title).props.visible).toBe(true);
      expect(categoryIdsOf(bubbleOf("msg-group-1").props.message)).not.toContain(vip.id);
    });

    it("sem conexão, Categorizar fica indisponível (CHAT 34.18)", async () => {
      mockRealtimeStatus.isOffline = true;
      await openConversation();

      await act(async () => bubbleOf("msg-group-1").props.onLongPress());
      const item = pressableByLabel("Categorizar");
      expect(item.props.disabled).toBe(true);
    });
  });

  describe("Lista da categoria", () => {
    it("preenchida: nome, total e as mensagens, sem as categorias de cada uma (CHAT 34.16)", async () => {
      const vip = await saved.createMessageCategory({ name: "Hóspedes VIP" }, ADMIN);
      await saved.setMessageCategories(IDS.group, "msg-group-1", { categoryIds: [vip.id] }, ADMIN);
      await saved.setMessageCategories(IDS.direct, "msg-direct-3", { categoryIds: [vip.id] }, ADMIN);
      const { items } = await saved.listCategoryMessages(vip.id, {}, ADMIN);
      await renderScreen(CategoryMessagesScreen, ADMIN_USER, { categoryId: vip.id });

      expect(texts()).toEqual(
        expect.arrayContaining([
          "Hóspedes VIP",
          "2 mensagens · categoria pessoal",
          ...items.map((item) => item.message.body),
        ]),
      );
      // O nome só no título: as linhas não trazem os chips (CHAT 34.16).
      expect(texts().filter((text) => text === "Hóspedes VIP")).toHaveLength(1);
    });

    it("tocar numa mensagem abre a conversa nela", async () => {
      const vip = await saved.createMessageCategory({ name: "Hóspedes VIP" }, ADMIN);
      await saved.setMessageCategories(IDS.group, "msg-group-1", { categoryIds: [vip.id] }, ADMIN);
      const {
        items: [item],
      } = await saved.listCategoryMessages(vip.id, {}, ADMIN);
      await renderScreen(CategoryMessagesScreen, ADMIN_USER, { categoryId: vip.id });

      const [row] = screen.root.findAll(
        (node) =>
          node.props.accessibilityRole === "button" &&
          typeof node.props.accessibilityLabel === "string" &&
          node.props.accessibilityLabel.includes("·") &&
          typeof node.props.onPress === "function",
      );
      await act(async () => row.props.onPress());

      expect(router.push).toHaveBeenCalledWith(`/chat/${IDS.group}?open=message&seq=${item.message.seq}`);
    });

    it("vazia: Nenhuma mensagem nesta categoria (CHAT 34.17)", async () => {
      const escalas = await saved.createMessageCategory({ name: "Escalas" }, ADMIN);
      await renderScreen(CategoryMessagesScreen, ADMIN_USER, { categoryId: escalas.id });

      expect(texts()).toEqual(
        expect.arrayContaining([
          "Escalas",
          "Categoria pessoal",
          "Nenhuma mensagem nesta categoria",
          "Toque e segure uma mensagem e escolha “Categorizar” para adicioná-la aqui.",
        ]),
      );
    });
  });
});
