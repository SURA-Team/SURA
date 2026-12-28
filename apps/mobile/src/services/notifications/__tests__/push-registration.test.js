// Registro do aparelho para push (SPEC-040, T041; D9 e D14): pedido de
// permissão uma vez, registro com a permissão, remoção sem ela, token novo e
// remoção no logout, sem prender o logout.
const mockNotifications = {
  IosAuthorizationStatus: { NOT_DETERMINED: 0, DENIED: 1, AUTHORIZED: 2, PROVISIONAL: 3, EPHEMERAL: 4 },
  getPermissionsAsync: jest.fn(),
  requestPermissionsAsync: jest.fn(),
  getDevicePushTokenAsync: jest.fn(),
  addPushTokenListener: jest.fn(),
};

jest.mock("../notifications-native", () => ({ getNotificationsModule: () => mockNotifications }));
jest.mock("../notification-channels", () => ({ ensureNotificationChannels: jest.fn(async () => {}) }));
jest.mock("../../storage/device-identifier", () => ({
  getOrCreateDeviceIdentifier: async () => "aparelho-1",
}));
jest.mock("../notifications-service", () => ({
  registerPushDevice: jest.fn(async () => {}),
  removePushDevice: jest.fn(async () => {}),
}));

const { Platform } = require("react-native");
const service = require("../notifications-service");
const {
  PUSH_PERMISSION,
  isPushDeviceRegistered,
  permissionFromResponse,
  resetPushRegistration,
  subscribePushTokenChanges,
  syncPushRegistration,
  unregisterPushDevice,
} = require("../push-registration");

const CONTEXT = { userId: "user-ana" };
const GRANTED = { granted: true, status: "granted", canAskAgain: true };
const DENIED = { granted: false, status: "denied", canAskAgain: false };
const UNDETERMINED = { granted: false, status: "undetermined", canAskAgain: true };

beforeEach(() => {
  jest.clearAllMocks();
  resetPushRegistration();
  Platform.OS = "ios";
  mockNotifications.getDevicePushTokenAsync.mockResolvedValue({ type: "ios", data: "token-apns" });
});

it("converte a resposta do sistema, com o provisório do iPhone valendo como permitido", () => {
  expect(permissionFromResponse(GRANTED, mockNotifications)).toBe(PUSH_PERMISSION.GRANTED);
  expect(permissionFromResponse(DENIED, mockNotifications)).toBe(PUSH_PERMISSION.DENIED);
  expect(permissionFromResponse(UNDETERMINED, mockNotifications)).toBe(PUSH_PERMISSION.UNDETERMINED);
  expect(
    permissionFromResponse({ granted: false, status: "undetermined", ios: { status: 3 } }, mockNotifications),
  ).toBe(PUSH_PERMISSION.GRANTED);
});

it("pede a permissão na primeira entrada e registra o aparelho", async () => {
  mockNotifications.getPermissionsAsync.mockResolvedValue(UNDETERMINED);
  mockNotifications.requestPermissionsAsync.mockResolvedValue(GRANTED);

  const state = await syncPushRegistration({ requestPermission: true, context: CONTEXT });

  expect(state).toBe(PUSH_PERMISSION.GRANTED);
  expect(mockNotifications.requestPermissionsAsync).toHaveBeenCalledTimes(1);
  expect(service.registerPushDevice).toHaveBeenCalledWith(
    { deviceIdentifier: "aparelho-1", platform: "ios", pushToken: "token-apns" },
    CONTEXT,
  );
  expect(isPushDeviceRegistered()).toBe(true);
});

it("na volta ao primeiro plano não pede a permissão de novo", async () => {
  mockNotifications.getPermissionsAsync.mockResolvedValue(UNDETERMINED);
  await syncPushRegistration({ context: CONTEXT });
  expect(mockNotifications.requestPermissionsAsync).not.toHaveBeenCalled();
  expect(service.registerPushDevice).not.toHaveBeenCalled();
});

it("sem permissão, não registra e apaga o registro que existia", async () => {
  mockNotifications.getPermissionsAsync.mockResolvedValue(GRANTED);
  await syncPushRegistration({ context: CONTEXT });
  mockNotifications.getPermissionsAsync.mockResolvedValue(DENIED);

  const state = await syncPushRegistration({ requestPermission: true, context: CONTEXT });

  expect(state).toBe(PUSH_PERMISSION.DENIED);
  expect(mockNotifications.requestPermissionsAsync).not.toHaveBeenCalled();
  expect(service.removePushDevice).toHaveBeenCalledWith({ deviceIdentifier: "aparelho-1" }, CONTEXT);
  expect(isPushDeviceRegistered()).toBe(false);

  // A próxima conferência negada não repete a remoção.
  await syncPushRegistration({ context: CONTEXT });
  expect(service.removePushDevice).toHaveBeenCalledTimes(1);
});

it("no Android sem a configuração do FCM, nada é registrado", async () => {
  Platform.OS = "android";
  mockNotifications.getPermissionsAsync.mockResolvedValue(GRANTED);
  await syncPushRegistration({ context: CONTEXT });
  expect(service.registerPushDevice).not.toHaveBeenCalled();
});

it("falha de rede no registro não sobe", async () => {
  mockNotifications.getPermissionsAsync.mockResolvedValue(GRANTED);
  service.registerPushDevice.mockRejectedValueOnce(Object.assign(new Error("x"), { status: 0 }));
  await expect(syncPushRegistration({ context: CONTEXT })).resolves.toBe(PUSH_PERMISSION.GRANTED);
  expect(isPushDeviceRegistered()).toBe(false);
});

it("token novo do sistema é registrado de novo", async () => {
  let listener;
  mockNotifications.addPushTokenListener.mockImplementation((callback) => {
    listener = callback;
    return { remove: jest.fn() };
  });
  mockNotifications.getPermissionsAsync.mockResolvedValue(GRANTED);
  await syncPushRegistration({ context: CONTEXT });
  const stop = subscribePushTokenChanges(() => CONTEXT);

  listener({ type: "ios", data: "token-novo" });
  await Promise.resolve();
  await Promise.resolve();

  expect(service.registerPushDevice).toHaveBeenLastCalledWith(
    { deviceIdentifier: "aparelho-1", platform: "ios", pushToken: "token-novo" },
    CONTEXT,
  );
  stop();
});

it("o logout remove o registro desta execução e não espera mais que o limite", async () => {
  mockNotifications.getPermissionsAsync.mockResolvedValue(GRANTED);
  await syncPushRegistration({ context: CONTEXT });
  service.removePushDevice.mockImplementationOnce(() => new Promise(() => {}));

  jest.useFakeTimers();
  const done = unregisterPushDevice({ context: CONTEXT, timeoutMs: 3000 });
  jest.advanceTimersByTime(3000);
  await expect(done).resolves.toBeUndefined();
  jest.useRealTimers();

  expect(service.removePushDevice).toHaveBeenCalledWith({ deviceIdentifier: "aparelho-1" }, CONTEXT);
  expect(isPushDeviceRegistered()).toBe(false);
});

it("sem registro nesta execução, o logout não chama o servidor", async () => {
  await unregisterPushDevice({ context: CONTEXT });
  expect(service.removePushDevice).not.toHaveBeenCalled();
});
