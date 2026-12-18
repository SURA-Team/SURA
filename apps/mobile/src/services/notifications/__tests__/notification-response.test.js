// Toque no aviso (SPEC-040, T033; FR-008, cenários 1.2 e 2.8): os dados do push
// viram o destino, o destino é conferido no serviço do módulo, o toque sem
// sessão espera o login, e o de outra pessoa é descartado.
const mockNotifications = {
  DEFAULT_ACTION_IDENTIFIER: "expo.modules.notifications.actions.DEFAULT",
  getLastNotificationResponseAsync: jest.fn(async () => null),
  addNotificationResponseReceivedListener: jest.fn(() => ({ remove: jest.fn() })),
};
jest.mock("../notifications-native", () => ({ getNotificationsModule: () => mockNotifications }));
jest.mock("../../files/files-service", () => ({ getFile: jest.fn() }));
jest.mock("../../users/users-service", () => ({ getMyProfile: jest.fn() }));

const { getFile } = require("../../files/files-service");
const { getMyProfile } = require("../../users/users-service");
const {
  handleNotificationResponse,
  hasPendingNotification,
  notificationFromPushData,
  openNotification,
  rememberSessionUser,
  resetNotificationResponses,
  subscribeNotificationResponses,
  takePendingNotification,
} = require("../notification-response");
const { resolveNotificationTarget } = require("../notification-targets");

const CONTEXT = { userId: "user-ana", email: "ana@rede.com" };

function response(data, identifier = "r1") {
  return {
    actionIdentifier: mockNotifications.DEFAULT_ACTION_IDENTIFIER,
    notification: { request: { identifier, content: { data } } },
  };
}

function httpError(status) {
  return Object.assign(new Error("x"), { status });
}

beforeEach(() => {
  jest.clearAllMocks();
  resetNotificationResponses();
});

describe("dados do push", () => {
  it("monta o aviso com o destino, aceitando os parâmetros em texto", () => {
    expect(
      notificationFromPushData({
        notificationId: "n1",
        type: "files.fileReleased",
        module: "files",
        itemId: "f1",
        screen: "file",
        params: '{"fileId":"f1"}',
      }),
    ).toEqual({
      id: "n1",
      type: "files.fileReleased",
      module: "files",
      itemId: "f1",
      target: { screen: "file", params: { fileId: "f1" } },
    });
    expect(notificationFromPushData({ screen: "file", fileId: "f2" }).target.params).toEqual({
      fileId: "f2",
    });
  });

  it("o push agrupado, sem aviso e sem item, abre a central", () => {
    const notification = notificationFromPushData({ type: "users.invitationCancelled" });
    expect(notification.id).toBeUndefined();
    expect(notification.target.screen).toBe("notificationCenter");
  });

  it("o push agrupado traz o groupId solto nos dados (NOTIF 40.09; DEC-115 q2)", () => {
    const groupId = "ab".repeat(32);
    const notification = notificationFromPushData({ screen: "notificationCenter", groupId });
    expect(notification.target).toEqual({ screen: "notificationCenter", params: { groupId } });
  });
});

describe("destinos", () => {
  it("arquivo liberado abre o detalhe depois de conferido", async () => {
    getFile.mockResolvedValue({ id: "f1" });
    await expect(
      resolveNotificationTarget({ target: { screen: "file", params: { fileId: "f1" } } }, CONTEXT),
    ).resolves.toEqual({ pathname: "/files/[id]", params: { id: "f1" } });
    expect(getFile).toHaveBeenCalledWith("f1", CONTEXT);
  });

  it("arquivo apagado ou sem acesso abre o 40.10; sem conexão abre o arquivo", async () => {
    const notification = { target: { screen: "file", params: { fileId: "f1" } } };
    getFile.mockRejectedValueOnce(httpError(404));
    expect((await resolveNotificationTarget(notification, CONTEXT)).pathname).toBe(
      "/notifications/unavailable",
    );
    getFile.mockRejectedValueOnce(httpError(403));
    expect((await resolveNotificationTarget(notification, CONTEXT)).pathname).toBe(
      "/notifications/unavailable",
    );
    getFile.mockRejectedValueOnce(httpError(0));
    expect((await resolveNotificationTarget(notification, CONTEXT)).pathname).toBe("/files/[id]");
  });

  it("arquivo recusado abre o ARQ 01.21 sem consultar o arquivo", async () => {
    await expect(
      resolveNotificationTarget(
        { target: { screen: "rejectedFile", params: { fileId: "f9" } } },
        CONTEXT,
      ),
    ).resolves.toEqual({ pathname: "/files/rejected", params: { fileId: "f9" } });
    expect(getFile).not.toHaveBeenCalled();
  });

  it("foto recusada abre o envio de outra; a foto já trocada abre o 40.10", async () => {
    getMyProfile.mockResolvedValue({ photoStatus: "rejected", photoFileId: "foto-1" });
    const notification = { itemId: "foto-1", target: { screen: "profilePhoto", params: {} } };
    await expect(resolveNotificationTarget(notification, CONTEXT)).resolves.toEqual({
      pathname: "/notifications/profile-photo",
      params: { fileId: "foto-1" },
    });
    getMyProfile.mockResolvedValue({ photoStatus: "approved", photoFileId: "foto-2" });
    expect((await resolveNotificationTarget(notification, CONTEXT)).pathname).toBe(
      "/notifications/unavailable",
    );
  });

  it("a central do push agrupado leva o groupId; sem ele, abre a central sem parâmetro", async () => {
    const groupId = "ab".repeat(32);
    await expect(
      resolveNotificationTarget(
        { target: { screen: "notificationCenter", params: { groupId } } },
        CONTEXT,
      ),
    ).resolves.toEqual({ pathname: "/notifications", params: { groupId } });
    await expect(
      resolveNotificationTarget({ target: { screen: "notificationCenter", params: {} } }, CONTEXT),
    ).resolves.toEqual({ pathname: "/notifications" });
  });

  it("tela desconhecida abre a central", async () => {
    await expect(
      resolveNotificationTarget({ target: { screen: "telaNova", params: {} } }, CONTEXT),
    ).resolves.toEqual({ pathname: "/notifications" });
  });
});

describe("toque", () => {
  it("com sessão, marca o aviso como lido e navega", async () => {
    const markAsRead = jest.fn(async () => ({ unreadCount: 0 }));
    const navigate = jest.fn();
    await openNotification(
      { id: "n1", isRead: false, target: { screen: "notificationCenter", params: {} } },
      { context: CONTEXT, markAsRead, navigate },
    );
    expect(markAsRead).toHaveBeenCalledWith(["n1"]);
    expect(navigate).toHaveBeenCalledWith({ pathname: "/notifications" });
  });

  it("sem sessão, guarda o toque e abre depois do login da mesma pessoa", () => {
    rememberSessionUser("user-ana");
    const open = jest.fn();
    handleNotificationResponse(response({ notificationId: "n1", screen: "notificationCenter" }), {
      isReady: false,
      open,
    });
    expect(open).not.toHaveBeenCalled();
    expect(hasPendingNotification()).toBe(true);
    expect(takePendingNotification("user-ana")).toMatchObject({ id: "n1" });
    expect(hasPendingNotification()).toBe(false);
  });

  it("o toque guardado é descartado quando outra pessoa entra", () => {
    rememberSessionUser("user-ana");
    handleNotificationResponse(response({ notificationId: "n1" }), { isReady: false });
    expect(takePendingNotification("user-bruno")).toBeNull();
  });

  it("a mesma resposta não é tratada duas vezes", () => {
    const open = jest.fn();
    handleNotificationResponse(response({ notificationId: "n1" }, "igual"), { isReady: true, open });
    handleNotificationResponse(response({ notificationId: "n1" }, "igual"), { isReady: true, open });
    expect(open).toHaveBeenCalledTimes(1);
  });

  it("ouve o toque que abriu o aplicativo e os seguintes", async () => {
    mockNotifications.getLastNotificationResponseAsync.mockResolvedValueOnce(response({}, "frio"));
    const listener = jest.fn();
    const stop = subscribeNotificationResponses(listener);
    await Promise.resolve();
    await Promise.resolve();
    expect(listener).toHaveBeenCalledTimes(1);
    expect(mockNotifications.addNotificationResponseReceivedListener).toHaveBeenCalled();
    stop();
  });
});
