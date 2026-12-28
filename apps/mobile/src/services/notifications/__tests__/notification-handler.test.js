// Push com o aplicativo aberto (SPEC-040, T042; D12): o do item aberto não
// aparece e é marcado como lido; os demais aparecem, com som.
const mockNotifications = {
  setNotificationHandler: jest.fn(),
  addNotificationReceivedListener: jest.fn(),
};
jest.mock("../notifications-native", () => ({ getNotificationsModule: () => mockNotifications }));

const {
  HIDDEN_BEHAVIOR,
  SHOWN_BEHAVIOR,
  createNotificationHandler,
  installNotificationHandler,
  isPushForOpenItem,
  registerOpenNotificationItems,
  resetOpenNotificationItems,
  subscribeNotificationsReceived,
} = require("../notification-handler");

function push(data) {
  return { request: { identifier: "p1", content: { title: "t", body: "b", data } } };
}

beforeEach(() => {
  jest.clearAllMocks();
  resetOpenNotificationItems();
});

it("o push do item aberto não aparece e chama a marca de lido", async () => {
  const onOpenItemPush = jest.fn();
  const release = registerOpenNotificationItems("files", ["f1", "f2"]);
  const handler = createNotificationHandler({ onOpenItemPush });

  const data = { notificationId: "n1", module: "files", itemId: "f2" };
  await expect(handler.handleNotification(push(data))).resolves.toEqual(HIDDEN_BEHAVIOR);
  expect(onOpenItemPush).toHaveBeenCalledWith(data);

  release();
  await expect(handler.handleNotification(push(data))).resolves.toEqual(SHOWN_BEHAVIOR);
});

it("o push de outro item, de outro módulo ou agrupado sem item aparece com som", async () => {
  registerOpenNotificationItems("files", ["f1"]);
  const handler = createNotificationHandler({ onOpenItemPush: jest.fn() });
  expect(await handler.handleNotification(push({ module: "files", itemId: "f9" }))).toEqual(
    SHOWN_BEHAVIOR,
  );
  expect(await handler.handleNotification(push({ module: "tasks", itemId: "f1" }))).toEqual(
    SHOWN_BEHAVIOR,
  );
  expect(isPushForOpenItem({ module: "files" })).toBe(false);
  expect(SHOWN_BEHAVIOR.shouldPlaySound).toBe(true);
  expect(SHOWN_BEHAVIOR.shouldShowBanner).toBe(true);
});

it("a falha na marca de lido não impede a resposta ao sistema", async () => {
  registerOpenNotificationItems("files", ["f1"]);
  const handler = createNotificationHandler({
    onOpenItemPush: () => {
      throw new Error("falhou");
    },
  });
  await expect(handler.handleNotification(push({ module: "files", itemId: "f1" }))).resolves.toEqual(
    HIDDEN_BEHAVIOR,
  );
});

it("instala e retira o tratador; ouve os pushes recebidos com os dados", () => {
  const remove = installNotificationHandler({});
  expect(mockNotifications.setNotificationHandler).toHaveBeenCalledWith(
    expect.objectContaining({ handleNotification: expect.any(Function) }),
  );
  remove();
  expect(mockNotifications.setNotificationHandler).toHaveBeenLastCalledWith(null);

  let received;
  const subscription = { remove: jest.fn() };
  mockNotifications.addNotificationReceivedListener.mockImplementation((callback) => {
    received = callback;
    return subscription;
  });
  const listener = jest.fn();
  const stop = subscribeNotificationsReceived(listener);
  received(push({ module: "files", itemId: "f1" }));
  expect(listener).toHaveBeenCalledWith({ module: "files", itemId: "f1" }, expect.anything());
  stop();
  expect(subscription.remove).toHaveBeenCalled();
});
