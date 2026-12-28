// Avisos de arquivo no aplicativo (SPEC-040, T098; cenários 4.1, 4.2 e 4.4): o
// liberado abre o arquivo; o recusado abre o ARQ 01.21 sem motivo e sem
// consultar o arquivo; com o resultado aberto, o push não aparece e os avisos
// do envio ficam lidos, mesmo quando o resultado chega antes do aviso.
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";
process.env.EXPO_PUBLIC_USE_MOCKS = "true";

const mockAuth = {
  isAuthenticated: true,
  accessStage: "ready",
  user: { id: "user-ana", roles: ["admin"] },
};
const mockReceivedListeners = new Set();
const mockNotifications = {
  setNotificationHandler: jest.fn(),
  addNotificationReceivedListener: (listener) => {
    mockReceivedListeners.add(listener);
    return { remove: () => mockReceivedListeners.delete(listener) };
  },
};

jest.mock("expo-router", () => ({
  router: { back: jest.fn(), canGoBack: () => true, push: jest.fn(), replace: jest.fn() },
  useFocusEffect: (effect) => require("react").useEffect(effect, [effect]),
  useLocalSearchParams: () => ({ fileId: "file-escala-recusada" }),
}));
jest.mock("@/hooks/useAuth", () => () => mockAuth);
jest.mock("@/services/notifications/notifications-native", () => ({
  getNotificationsModule: () => mockNotifications,
}));
jest.mock("@/services/notifications/push-registration", () => ({
  PUSH_PERMISSION: { UNSUPPORTED: "unsupported" },
  subscribePushTokenChanges: () => () => {},
  syncPushRegistration: async () => "granted",
}));
jest.mock("expo-network", () => ({ addNetworkStateListener: () => ({ remove: jest.fn() }) }));

const React = require("react");
const { Text } = require("react-native");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const RejectedFileScreen = require("@/app/files/rejected").default;
const FileUploadResult = require("@/features/files/components/FileUploadResult").default;
const { NOTIFICATION_PROMISE } = require("@/features/files/file-upload-texts");
const NotificationsProvider = require("@/providers/NotificationsProvider").default;
const filesService = require("@/services/files/files-service");
const { FILE_STATUS } = require("@/services/files/files-service");
const {
  createNotificationHandler,
  HIDDEN_BEHAVIOR,
} = require("@/services/notifications/notification-handler");
const { resolveNotificationTarget } = require("@/services/notifications/notification-targets");
const notificationsMock = require("@/services/notifications/notifications-service.mock");
const { MOCK_FILE_IDS } = require("@/services/mocks/fixtures/files-fixtures");

const USER = { userId: "user-ana" };
let renderer;

async function flush() {
  for (let index = 0; index < 8; index += 1) {
    await act(async () => {
      await Promise.resolve();
    });
  }
}

function texts() {
  return renderer.root.findAllByType(Text).map((node) => [].concat(node.props.children).join(""));
}

function fileNotice(id, fileId, type = "files.fileReleased") {
  return {
    id,
    type,
    module: "files",
    title: "Arquivo liberado",
    summary: "Resumo.",
    occurredAt: new Date().toISOString(),
    itemId: fileId,
    target: { screen: "file", params: { fileId } },
  };
}

async function unreadFiles() {
  const result = await notificationsMock.listUnreadNotificationItems("files", USER);
  return result.itemIds;
}

beforeEach(() => {
  jest.clearAllMocks();
  notificationsMock.resetNotificationsMock();
  mockReceivedListeners.clear();
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
});

it("o aviso do liberado abre o arquivo", async () => {
  await expect(
    resolveNotificationTarget(
      { target: { screen: "file", params: { fileId: MOCK_FILE_IDS.PDF } } },
      { userId: "user-ana", roles: ["admin"] },
    ),
  ).resolves.toEqual({ pathname: "/files/[id]", params: { id: MOCK_FILE_IDS.PDF } });
});

it("o recusado abre o ARQ 01.21 sem motivo, sem dados do arquivo e sem consultá-lo", async () => {
  const getFile = jest.spyOn(filesService, "getFile");
  await act(async () => {
    renderer = create(
      React.createElement(NotificationsProvider, null, React.createElement(RejectedFileScreen)),
    );
  });
  await flush();
  expect(texts()).toEqual(
    expect.arrayContaining(["Arquivo recusado", "O arquivo não passou na verificação e foi removido."]),
  );
  expect(texts()).not.toContain("Nome");
  expect(getFile).not.toHaveBeenCalled();

  const send = renderer.root.findAll(
    (node) => node.props.accessibilityLabel === "Enviar nova versão" && node.props.onPress,
  )[0];
  act(() => send.props.onPress());
  expect(router.replace).toHaveBeenCalledWith("/files/upload");
  getFile.mockRestore();
});

it("com o resultado aberto, o push não aparece e os avisos do envio ficam lidos", async () => {
  const items = [
    { id: "i1", fileId: "f-1", name: "Escala", file: { contentType: "application/pdf", sizeBytes: 10 } },
    { id: "i2", fileId: "f-2", name: "Manual", file: { contentType: "application/pdf", sizeBytes: 10 } },
  ];
  // O resultado chega antes do aviso de f-1.
  notificationsMock.addMockNotification(USER.userId, fileNotice("n-2", "f-2"));
  await act(async () => {
    renderer = create(
      React.createElement(
        NotificationsProvider,
        null,
        React.createElement(FileUploadResult, {
          items,
          verifications: {
            i1: { status: FILE_STATUS.RELEASED },
            i2: { status: FILE_STATUS.RELEASED },
          },
        }),
      ),
    );
  });
  await flush();
  expect(await unreadFiles()).not.toContain("f-2");

  const handler = createNotificationHandler({ onOpenItemPush: jest.fn() });
  const data = { notificationId: "n-1", module: "files", itemId: "f-1" };
  await expect(
    handler.handleNotification({ request: { content: { data } } }),
  ).resolves.toEqual(HIDDEN_BEHAVIOR);

  notificationsMock.addMockNotification(USER.userId, fileNotice("n-1", "f-1"));
  await act(async () => {
    for (const listener of [...mockReceivedListeners]) {
      listener({ request: { content: { data } } });
    }
  });
  await flush();
  expect(await unreadFiles()).not.toContain("f-1");
});

it("o resultado em verificação promete o aviso nas notificações", async () => {
  await act(async () => {
    renderer = create(
      React.createElement(FileUploadResult, {
        items: [
          { id: "i1", fileId: "f-1", name: "Escala", file: { contentType: "application/pdf", sizeBytes: 10 } },
        ],
        verifications: { i1: { status: FILE_STATUS.QUARANTINED } },
      }),
    );
  });
  expect(texts()).toContain(NOTIFICATION_PROMISE);
});

it("o envio leva o mesmo `uploadBatchId` a cada arquivo (T099)", async () => {
  const filesMock = require("@/services/files/files-service.mock");
  const context = { userId: "user-ana", roles: ["admin"] };
  const input = (name) => ({
    uri: `file:///${name}.pdf`,
    name,
    contentType: "application/pdf",
    sizeBytes: 1024,
    purpose: "general",
    uploadBatchId: "envio-1",
  });
  const first = await filesService.sendFile(input("um"), context);
  const second = await filesService.sendFile(input("dois"), context);
  expect(filesMock.getMockUploadBatchId(first.id ?? first.fileId)).toBe("envio-1");
  expect(filesMock.getMockUploadBatchId(second.id ?? second.fileId)).toBe("envio-1");
});
