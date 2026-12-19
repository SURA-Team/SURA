// Toque no aviso do Chat (SPEC-028, T039; cenário 2.3): a tela `conversation`
// abre a conversa do `conversationId`, conferida no serviço do Chat como os
// outros destinos. Sem acesso (404 ou 403) abre o NOTIF 40.10; sem conexão
// abre a conversa, que trata esse estado. Sem sessão, o toque espera o login.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.mock("../notifications-native", () => ({ getNotificationsModule: () => null }));

const chatService = require("@/services/chat/chat-service");
const { resetChatMock } = require("@/services/chat/chat-service.mock");
const { ApiRequestError } = require("@/services/http/errors");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const {
  handleNotificationResponse,
  notificationFromPushData,
  openNotification,
  resetNotificationResponses,
  takePendingNotification,
} = require("../notification-response");
const { NOTIFICATION_ROUTES, resolveNotificationTarget } = require("../notification-targets");
const { NOTIFICATION_SCREENS } = require("../notification-types");

const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const ADMIN = Object.freeze({ userId: ADMIN_ACCOUNT.id, roles: [...ADMIN_ACCOUNT.roles] });

function chatNotice(conversationId) {
  return {
    type: "chat.mention",
    module: "chat",
    itemId: conversationId,
    target: { screen: "conversation", params: { conversationId } },
  };
}

function pushResponse(identifier, data) {
  return { notification: { request: { identifier, content: { title: "Ana Souza", data } } } };
}

beforeEach(() => {
  resetChatMock();
  resetNotificationResponses();
});

afterEach(() => {
  jest.restoreAllMocks();
});

it("a tela `conversation` é conhecida e abre a conversa conferida no Chat", async () => {
  expect(NOTIFICATION_SCREENS.CONVERSATION).toBe("conversation");
  const route = await resolveNotificationTarget(chatNotice(IDS.general), ADMIN);
  expect(route).toEqual({ pathname: NOTIFICATION_ROUTES.CONVERSATION, params: { id: IDS.general } });
  expect(NOTIFICATION_ROUTES.CONVERSATION).toBe("/chat/[id]");
});

it("a conversa de que a pessoa não participa abre o NOTIF 40.10", async () => {
  const route = await resolveNotificationTarget(chatNotice("conv-inexistente"), ADMIN);
  expect(route).toEqual({ pathname: NOTIFICATION_ROUTES.UNAVAILABLE });
});

it("403 também abre o NOTIF 40.10", async () => {
  jest
    .spyOn(chatService, "getConversation")
    .mockRejectedValue(new ApiRequestError("Sem acesso.", { status: 403 }));
  const route = await resolveNotificationTarget(chatNotice(IDS.general), ADMIN);
  expect(route).toEqual({ pathname: NOTIFICATION_ROUTES.UNAVAILABLE });
});

it("sem conexão abre a conversa, que trata esse estado", async () => {
  jest.spyOn(chatService, "getConversation").mockRejectedValue(new TypeError("Network request failed"));
  const route = await resolveNotificationTarget(chatNotice(IDS.general), ADMIN);
  expect(route).toEqual({ pathname: NOTIFICATION_ROUTES.CONVERSATION, params: { id: IDS.general } });
});

it("sem `conversationId` abre o NOTIF 40.10", async () => {
  const route = await resolveNotificationTarget(
    { module: "chat", target: { screen: "conversation", params: {} } },
    ADMIN,
  );
  expect(route).toEqual({ pathname: NOTIFICATION_ROUTES.UNAVAILABLE });
});

it("o `conversationId` solto nos dados do push vira parâmetro do destino", () => {
  const notification = notificationFromPushData({
    type: "chat.message",
    module: "chat",
    itemId: IDS.general,
    screen: "conversation",
    conversationId: IDS.general,
  });
  expect(notification.target).toEqual({
    screen: "conversation",
    params: { conversationId: IDS.general },
  });
});

it("(cenário 2.3) o toque sem sessão espera o login e depois abre a conversa", async () => {
  const open = jest.fn();
  const data = {
    type: "chat.message",
    module: "chat",
    itemId: IDS.general,
    screen: "conversation",
    params: JSON.stringify({ conversationId: IDS.general }),
  };
  expect(handleNotificationResponse(pushResponse("p1", data), { isReady: false, open })).toBe(true);
  expect(open).not.toHaveBeenCalled();

  const pending = takePendingNotification(ADMIN.userId);
  const navigate = jest.fn();
  await openNotification(pending, { context: ADMIN, navigate });
  expect(navigate).toHaveBeenCalledWith({
    pathname: NOTIFICATION_ROUTES.CONVERSATION,
    params: { id: IDS.general },
  });
});
