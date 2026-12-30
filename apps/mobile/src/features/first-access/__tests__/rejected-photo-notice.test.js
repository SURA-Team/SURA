// Aviso de foto recusada depois da conclusão (SPEC-017, US6; USR 17.21, 17.23
// e 17.24). O Serviço de Usuários, o seletor de imagens e o armazenamento do
// aparelho são simulados.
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
jest.mock("@/components/layout/KeyboardAwareScrollView", () => {
  const React = require("react");
  const { View } = require("react-native");
  return function MockScrollView({ children }) {
    return React.createElement(View, null, children);
  };
});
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

const React = require("react");
const { act, create } = require("react-test-renderer");
const { AppState, Modal, StyleSheet } = require("react-native");
const ImagePicker = require("expo-image-picker");
const fileSystem = require("expo-file-system");
const usersService = require("@/services/users/users-service");
const { clearRejectedPhotoNotices } = require("../rejected-photo-notice");
const RejectedPhotoNoticeHost =
  require("../components/RejectedPhotoNoticeHost").default;

const REJECTED = {
  id: "user-9",
  email: "marina.souza@gmail.com",
  status: "active",
  photoFileId: "file-recusada",
  photoStatus: "rejected",
};

let renderer;
let appStateListener;

beforeEach(() => {
  jest.spyOn(AppState, "addEventListener").mockImplementation((event, listener) => {
    appStateListener = listener;
    return { remove: jest.fn() };
  });
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  fileSystem.__store.clear();
  jest.restoreAllMocks();
  jest.clearAllMocks();
});

async function render() {
  await act(async () => {
    renderer = create(React.createElement(RejectedPhotoNoticeHost));
  });
}

async function comeBackToForeground() {
  await act(async () => {
    appStateListener("background");
    appStateListener("active");
  });
}

function isVisible() {
  return renderer.root.findByType(Modal).props.visible;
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

async function press(label) {
  await act(async () => {
    await button(label).props.onPress();
  });
}

function chooseImage() {
  ImagePicker.launchImageLibraryAsync.mockResolvedValueOnce({
    canceled: false,
    assets: [{ uri: "file:///nova.jpg", fileName: "nova.jpg", fileSize: 1024, mimeType: "image/jpeg" }],
  });
}

describe("US6 — aviso de foto recusada depois da conclusão", () => {
  it("cenário 1: \"Sua foto foi recusada\" com \"Enviar nova foto\", que abre a escolha, e \"Agora não\", que fecha (T063)", async () => {
    usersService.getMyProfile.mockResolvedValue(REJECTED);
    await render();

    expect(isVisible()).toBe(true);
    expect(texts()).toEqual(expect.arrayContaining([
      "Sua foto foi recusada",
      "A foto não passou na verificação. Envie outra para completar seu perfil.",
    ]));

    await press("Enviar nova foto");
    expect(ImagePicker.launchImageLibraryAsync).toHaveBeenCalled();
    // Escolha cancelada: o aviso continua.
    expect(isVisible()).toBe(true);

    await press("Agora não");
    expect(isVisible()).toBe(false);
  });

  it("o ícone é laranja, de 32, num círculo amarelo (USR 17.21; AJUSTE-014)", async () => {
    usersService.getMyProfile.mockResolvedValue(REJECTED);
    await render();

    const [circle] = renderer.root.findAll(
      (node) => node.props.testID === "app-modal-icon-circle" && typeof node.type === "string",
    );
    expect(StyleSheet.flatten(circle.props.style)).toMatchObject({
      width: 64,
      height: 64,
      borderRadius: 32,
      backgroundColor: "#FFF3D6",
    });
    const [icon] = circle.findAll((node) => node.props.name === "image");
    expect(icon.props).toMatchObject({ size: 32, color: "#B26A00" });
  });

  it("cenário 2: ao voltar ao primeiro plano, aparece uma vez por foto e não volta depois de \"Agora não\" (T064)", async () => {
    usersService.getMyProfile.mockResolvedValue({ ...REJECTED, photoStatus: "verifying" });
    await render();
    expect(isVisible()).toBe(false);

    usersService.getMyProfile.mockResolvedValue(REJECTED);
    await comeBackToForeground();
    expect(isVisible()).toBe(true);

    await press("Agora não");
    await comeBackToForeground();
    expect(isVisible()).toBe(false);

    // Outra foto recusada mostra de novo.
    usersService.getMyProfile.mockResolvedValue({ ...REJECTED, photoFileId: "file-outra" });
    await comeBackToForeground();
    expect(isVisible()).toBe(true);
  });

  it("cenário 2: a marca é apagada na saída da conta, e o aviso volta para a mesma foto (T064)", async () => {
    usersService.getMyProfile.mockResolvedValue(REJECTED);
    await render();
    await press("Agora não");

    await act(async () => clearRejectedPhotoNotices());
    await comeBackToForeground();

    expect(isVisible()).toBe(true);
  });

  it("cenário 2: sem o acesso liberado (autocadastro pendente), não confere a foto (T064)", async () => {
    mockAuth.accessStage = "registration";
    try {
      usersService.getMyProfile.mockResolvedValue(REJECTED);
      await render();

      expect(usersService.getMyProfile).not.toHaveBeenCalled();
      expect(isVisible()).toBe(false);
    } finally {
      mockAuth.accessStage = "ready";
    }
  });

  it("cenário 3: \"Enviando foto…\" com os botões desabilitados e, no sucesso, o aviso fecha (T072)", async () => {
    usersService.getMyProfile.mockResolvedValue(REJECTED);
    let finishUpdate;
    usersService.uploadProfilePhoto.mockResolvedValueOnce({ fileId: "file-nova" });
    usersService.updateMyProfile.mockImplementationOnce(
      () => new Promise((resolve) => { finishUpdate = resolve; }),
    );
    await render();
    chooseImage();

    await press("Enviar nova foto");

    const sending = renderer.root.findAll(
      (node) => node.props.accessibilityRole === "button" && node.props.accessibilityState,
    );
    const states = new Map(
      sending.map((node) => [node.props.accessibilityLabel, node.props.accessibilityState.disabled]),
    );
    expect([...states]).toEqual([["Enviando foto…", true], ["Agora não", true]]);

    await act(async () => finishUpdate({ ...REJECTED, photoFileId: "file-nova", photoStatus: "verifying" }));
    expect(usersService.updateMyProfile).toHaveBeenCalledWith(
      { photoFileId: "file-nova" },
      { userId: "user-9", email: "marina.souza@gmail.com" },
    );
    expect(isVisible()).toBe(false);

    // A foto recusada não pede o aviso de novo.
    await comeBackToForeground();
    expect(isVisible()).toBe(false);
  });

  it("cenário 3: na falha, o alerta com \"Tentar novamente\", que repete o envio sem pedir a foto (T072)", async () => {
    usersService.getMyProfile.mockResolvedValue(REJECTED);
    usersService.uploadProfilePhoto
      .mockRejectedValueOnce(new Error("sem conexão"))
      .mockResolvedValueOnce({ fileId: "file-nova" });
    usersService.updateMyProfile.mockResolvedValueOnce({ ...REJECTED, photoFileId: "file-nova" });
    await render();
    chooseImage();

    await press("Enviar nova foto");

    expect(texts()).toEqual(expect.arrayContaining([
      "Não foi possível enviar a foto",
      "Confira sua conexão e tente de novo. A foto anterior continua recusada.",
    ]));
    expect(isVisible()).toBe(true);

    await press("Tentar novamente");

    expect(ImagePicker.launchImageLibraryAsync).toHaveBeenCalledTimes(1);
    expect(usersService.uploadProfilePhoto).toHaveBeenCalledTimes(2);
    expect(isVisible()).toBe(false);
  });

  it("cenário 3: arquivo recusado pelo tipo ou pelo tamanho não é repetido; \"Tentar novamente\" abre a escolha", async () => {
    usersService.getMyProfile.mockResolvedValue(REJECTED);
    const refused = Object.assign(new Error("Um ou mais campos são inválidos."), {
      code: "VALIDATION_ERROR",
      details: { field: "contentType" },
    });
    usersService.uploadProfilePhoto
      .mockRejectedValueOnce(refused)
      .mockResolvedValueOnce({ fileId: "file-nova" });
    usersService.updateMyProfile.mockResolvedValueOnce({ ...REJECTED, photoFileId: "file-nova" });
    await render();
    chooseImage();

    await press("Enviar nova foto");
    expect(texts()).toContain("Não foi possível enviar a foto");

    chooseImage();
    await press("Tentar novamente");

    expect(ImagePicker.launchImageLibraryAsync).toHaveBeenCalledTimes(2);
    expect(usersService.uploadProfilePhoto).toHaveBeenCalledTimes(2);
    expect(isVisible()).toBe(false);
  });
});
