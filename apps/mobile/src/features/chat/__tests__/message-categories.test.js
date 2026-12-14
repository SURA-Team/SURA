// Categorias pessoais (SPEC-034, T061 e T062, só a lógica): a validação do
// nome pelo contrato, a leitura das recusas, as trocas na lista e no
// `viewerMarks`, e `useMessageCategories` — lista com `maxCategories` (cenário
// 3.1), criar, nome repetido (CHAT 34.13, cenário 3.5), a 21ª (cenário 3.6),
// renomear (3.3), excluir (3.4), categorizar com várias (CHAT 34.15, 3.2), as
// recusas de quem saiu e da mensagem inexistente (D-034-3 e D-034-4) e sem
// conexão (CHAT 34.18). As telas e os textos esperam o Figma (T063 a T067).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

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
