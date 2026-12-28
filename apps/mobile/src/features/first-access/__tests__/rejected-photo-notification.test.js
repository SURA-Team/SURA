// Foto de perfil recusada aberta pelo aviso (SPEC-040, T105; cenários 5.1 e
// 5.2; D18): o toque abre o envio de nova foto do USR 17.21; abrir pelo aviso
// não grava a marca do pop-up da abertura; a foto já trocada abre o 40.10.
jest.mock("expo-file-system", () => {
  const mockStore = new Map();
  return {
    __store: mockStore,
    Paths: { document: "document://" },
    File: class {
      constructor(directory, name) {
        this.uri = `${directory}${name}`;
      }

      get exists() {
        return mockStore.has(this.uri);
      }

      create() {
        mockStore.set(this.uri, "");
      }

      async text() {
        return mockStore.get(this.uri);
      }

      write(content) {
        mockStore.set(this.uri, content);
      }

      delete() {
        mockStore.delete(this.uri);
      }
    },
  };
});
jest.mock("expo-image-picker", () => ({
  requestMediaLibraryPermissionsAsync: jest.fn(async () => ({ granted: true })),
  launchImageLibraryAsync: jest.fn(async () => ({ canceled: true })),
}));
jest.mock("@/services/users/users-service", () => ({
  getMyProfile: jest.fn(),
  updateMyProfile: jest.fn(),
  uploadProfilePhoto: jest.fn(),
}));
const mockAuth = {
  accessStage: "ready",
  isAuthenticated: true,
  user: { id: "user-9", email: "marina.souza@gmail.com" },
};
jest.mock("@/hooks/useAuth", () => () => mockAuth);
let mockParams = { fileId: "file-recusada" };
jest.mock("expo-router", () => ({
  router: { back: jest.fn(), canGoBack: () => true, push: jest.fn(), replace: jest.fn() },
  useLocalSearchParams: () => mockParams,
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { Modal } = require("react-native");
const { router } = require("expo-router");
const fileSystem = require("expo-file-system");
const usersService = require("@/services/users/users-service");
const { shouldShowRejectedPhotoNotice } = require("../rejected-photo-notice");
const RejectedPhotoNotificationScreen = require("@/app/notifications/profile-photo").default;

const REJECTED = {
  id: "user-9",
  email: "marina.souza@gmail.com",
  status: "active",
  photoFileId: "file-recusada",
  photoStatus: "rejected",
};

let renderer;

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  fileSystem.__store.clear();
  jest.clearAllMocks();
  mockParams = { fileId: "file-recusada" };
});

async function render() {
  await act(async () => {
    renderer = create(React.createElement(RejectedPhotoNotificationScreen));
  });
  for (let index = 0; index < 4; index += 1) {
    await act(async () => {
      await Promise.resolve();
    });
  }
}

function texts() {
  return renderer.root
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

it("o toque abre o envio de nova foto do USR 17.21", async () => {
  usersService.getMyProfile.mockResolvedValue(REJECTED);
  await render();
  expect(renderer.root.findByType(Modal).props.visible).toBe(true);
  expect(texts()).toContain("Sua foto foi recusada");
  expect(button("Enviar nova foto")).toBeTruthy();
});

it("fechar o aviso aberto pela central não grava a marca do pop-up da abertura", async () => {
  usersService.getMyProfile.mockResolvedValue(REJECTED);
  await render();
  await act(async () => {
    await button("Agora não").props.onPress();
  });
  expect(router.back).toHaveBeenCalled();
  await expect(shouldShowRejectedPhotoNotice(REJECTED)).resolves.toBe(true);
});

it("a foto já trocada abre o 40.10", async () => {
  usersService.getMyProfile.mockResolvedValue({
    ...REJECTED,
    photoFileId: "file-nova",
    photoStatus: "approved",
  });
  await render();
  expect(texts()).toContain("Este item não está mais disponível");
  expect(renderer.root.findByType(Modal).props.visible).toBe(false);
});
