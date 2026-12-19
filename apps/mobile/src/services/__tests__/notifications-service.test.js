// Serviço de Notificações do aplicativo (SPEC-040, T031): as rotas e os corpos
// da API real, conforme `notificacoes.openapi.yaml`, e o mock de cliente
// (ADR-021), com a paginação, o resumo, a marca de lido e o registro do aparelho.
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.mock("../http/client", () => ({ apiRequest: jest.fn() }));

const { apiRequest } = require("../http/client");
const api = require("../notifications/notifications-service.api");
const mock = require("../notifications/notifications-service.mock");
const {
  MOCK_GONE_FILE_ID,
  MOCK_NOTIFICATION_IDS,
} = require("../mocks/fixtures/notifications-fixtures");
const { MOCK_FILE_IDS } = require("../mocks/fixtures/files-fixtures");

const ANA = { userId: "user-ana" };
const BRUNO = { userId: "user-bruno" };

describe("API real", () => {
  beforeEach(() => {
    apiRequest.mockReset();
    apiRequest.mockResolvedValue({});
  });

  it("lista com cursor e limite na query", async () => {
    await api.listNotifications({ cursor: "abc", limit: 30 });
    expect(apiRequest).toHaveBeenCalledWith("/notifications?cursor=abc&limit=30", {
      authenticated: true,
    });
    await api.listNotifications();
    expect(apiRequest).toHaveBeenLastCalledWith("/notifications", { authenticated: true });
  });

  it("resumo e itens não lidos do módulo", async () => {
    await api.getNotificationUnreadSummary();
    expect(apiRequest).toHaveBeenCalledWith("/notifications/unread-summary", {
      authenticated: true,
    });
    await api.listUnreadNotificationItems("files");
    expect(apiRequest).toHaveBeenLastCalledWith("/notifications/unread-items?module=files", {
      authenticated: true,
    });
  });

  it("marca como lido pelos avisos ou pelos itens, e todos", async () => {
    await api.markNotificationsAsRead({ notificationIds: ["n1"] });
    expect(apiRequest).toHaveBeenCalledWith("/notifications/read", {
      method: "POST",
      authenticated: true,
      body: { notificationIds: ["n1"] },
    });
    await api.markNotificationsAsRead({ items: { module: "files", itemIds: ["f1"] } });
    expect(apiRequest).toHaveBeenLastCalledWith("/notifications/read", {
      method: "POST",
      authenticated: true,
      body: { items: { module: "files", itemIds: ["f1"] } },
    });
    await api.markAllNotificationsAsRead();
    expect(apiRequest).toHaveBeenLastCalledWith("/notifications/read-all", {
      method: "POST",
      authenticated: true,
    });
  });

  it("registra e remove o aparelho", async () => {
    await api.registerPushDevice({ deviceIdentifier: "d1", platform: "android", pushToken: "t" });
    expect(apiRequest).toHaveBeenCalledWith("/notifications/push-device", {
      method: "PUT",
      authenticated: true,
      body: { deviceIdentifier: "d1", platform: "android", pushToken: "t" },
    });
    await api.removePushDevice({ deviceIdentifier: "d1" });
    expect(apiRequest).toHaveBeenLastCalledWith("/notifications/push-device/remove", {
      method: "POST",
      authenticated: true,
      body: { deviceIdentifier: "d1" },
    });
  });
});

describe("mock de cliente", () => {
  beforeEach(() => mock.resetNotificationsMock());

  it("lista do mais novo para o mais antigo, com dois não lidos", async () => {
    const page = await mock.listNotifications({}, ANA);
    expect(page.items.map((item) => item.id)).toEqual([
      MOCK_NOTIFICATION_IDS.FILE_RELEASED,
      MOCK_NOTIFICATION_IDS.INVITATION_CANCELLED,
      MOCK_NOTIFICATION_IDS.FILE_REJECTED,
      MOCK_NOTIFICATION_IDS.PHOTO_REJECTED,
      MOCK_NOTIFICATION_IDS.FILE_GONE,
    ]);
    expect(page.nextCursor).toBeUndefined();
    expect(page.items[0]).not.toHaveProperty("readAt");
    const summary = await mock.getNotificationUnreadSummary(ANA);
    expect(summary.unreadCount).toBe(2);
    expect(summary.modules).toEqual(
      expect.arrayContaining([{ module: "files", unreadCount: 1, unreadItemCount: 1 }]),
    );
  });

  it("pagina pelo cursor e recusa cursor e limite inválidos", async () => {
    const first = await mock.listNotifications({ limit: 2 }, ANA);
    expect(first.items).toHaveLength(2);
    expect(first.nextCursor).toBe("p2");
    const second = await mock.listNotifications({ cursor: first.nextCursor, limit: 2 }, ANA);
    expect(second.items[0].id).toBe(MOCK_NOTIFICATION_IDS.FILE_REJECTED);
    await expect(mock.listNotifications({ cursor: "x" }, ANA)).rejects.toMatchObject({
      status: 400,
      details: { field: "cursor" },
    });
    await expect(mock.listNotifications({ limit: 101 }, ANA)).rejects.toMatchObject({
      status: 400,
    });
  });

  it("esconde os avisos com mais de 30 dias (FR-019)", async () => {
    mock.addMockNotification(ANA.userId, {
      id: "velho",
      type: "files.fileReleased",
      module: "files",
      title: "Arquivo liberado",
      summary: "Velho.",
      occurredAt: new Date(Date.now() - 31 * 24 * 60 * 60 * 1000).toISOString(),
      itemId: "f-velho",
      target: { screen: "file", params: { fileId: "f-velho" } },
    });
    const page = await mock.listNotifications({}, ANA);
    expect(page.items.some((item) => item.id === "velho")).toBe(false);
    expect((await mock.getNotificationUnreadSummary(ANA)).unreadCount).toBe(2);
  });

  it("marca pelos itens do módulo e devolve o contador; a central de cada um é separada", async () => {
    const result = await mock.markNotificationsAsRead(
      { items: { module: "files", itemIds: [MOCK_FILE_IDS.PDF] } },
      ANA,
    );
    expect(result).toEqual({ unreadCount: 1 });
    expect((await mock.getNotificationUnreadSummary(BRUNO)).unreadCount).toBe(2);
    expect(await mock.listUnreadNotificationItems("files", ANA)).toEqual({
      module: "files",
      itemIds: [],
      hasMore: false,
    });
    expect(await mock.markAllNotificationsAsRead(ANA)).toEqual({ unreadCount: 0 });
  });

  it("exige exatamente uma das duas formas", async () => {
    await expect(mock.markNotificationsAsRead({}, ANA)).rejects.toMatchObject({ status: 400 });
    await expect(
      mock.markNotificationsAsRead(
        { notificationIds: ["a"], items: { module: "files", itemIds: ["b"] } },
        ANA,
      ),
    ).rejects.toMatchObject({ status: 400 });
    await expect(
      mock.markNotificationsAsRead({ items: { module: "x", itemIds: ["b"] } }, ANA),
    ).rejects.toMatchObject({ details: { field: "items.module" } });
  });

  it("simula vazio, erro e sem conexão", async () => {
    mock.setNotificationsMockScenario(mock.NOTIFICATIONS_MOCK_SCENARIOS.EMPTY);
    expect((await mock.listNotifications({}, ANA)).items).toEqual([]);
    mock.setNotificationsMockScenario(mock.NOTIFICATIONS_MOCK_SCENARIOS.ERROR);
    await expect(mock.listNotifications({}, ANA)).rejects.toMatchObject({ status: 503 });
    mock.setNotificationsMockScenario(mock.NOTIFICATIONS_MOCK_SCENARIOS.OFFLINE);
    await expect(mock.getNotificationUnreadSummary(ANA)).rejects.toMatchObject({ status: 0 });
  });

  it("um registro por aparelho; o mesmo token em outro aparelho substitui; só o dono remove", async () => {
    await mock.registerPushDevice({ deviceIdentifier: "d1", platform: "ios", pushToken: "t1" }, ANA);
    await mock.registerPushDevice(
      { deviceIdentifier: "d2", platform: "ios", pushToken: "t1" },
      BRUNO,
    );
    expect([...mock.getMockPushDevices().keys()]).toEqual(["d2"]);
    await mock.removePushDevice({ deviceIdentifier: "d2" }, ANA);
    expect(mock.getMockPushDevices().has("d2")).toBe(true);
    await mock.removePushDevice({ deviceIdentifier: "d2" }, BRUNO);
    expect(mock.getMockPushDevices().size).toBe(0);
    await expect(
      mock.registerPushDevice({ deviceIdentifier: "d3", platform: "web", pushToken: "t" }, ANA),
    ).rejects.toMatchObject({ details: { field: "platform" } });
  });

  it("o aviso do arquivo apagado aponta para um arquivo que não existe", async () => {
    const page = await mock.listNotifications({}, ANA);
    const gone = page.items.find((item) => item.id === MOCK_NOTIFICATION_IDS.FILE_GONE);
    expect(gone.target).toEqual({ screen: "file", params: { fileId: MOCK_GONE_FILE_ID } });
  });
});
