// Perfil próprio e autocadastro pela API real (TASK-USER-022): com os mocks
// desligados, a fachada chama `/users/me`, `/users/me/registration` e
// `/users/address-lookup`, e a foto vai ao Serviço de Arquivos como
// `profilePhoto`.
process.env.EXPO_PUBLIC_USE_MOCKS = "false";
process.env.EXPO_PUBLIC_API_BASE_URL = "http://api.test";

jest.mock("../http/client", () => ({ apiRequest: jest.fn() }));
jest.mock("../files/files-service.api", () => ({ uploadImage: jest.fn() }));

const { apiRequest } = require("../http/client");
const { uploadImage } = require("../files/files-service.api");
const {
  completeMyRegistration,
  getMyProfile,
  lookupAddressByPostalCode,
  uploadProfilePhoto,
} = require("../users/users-service");
const { ACCESS_STAGE, resolveAccessStage } = require("../auth/access-stage");

const REGISTRATION = Object.freeze({
  firstName: "Marina",
  lastName: "Teste",
  cpf: "52998224725",
  phone: "+5541999998888",
  address: {
    postalCode: "80010000",
    street: "Rua XV de Novembro",
    district: "Centro",
    city: "Curitiba",
    state: "PR",
  },
});

beforeEach(() => {
  apiRequest.mockReset();
  uploadImage.mockReset();
});

describe("perfil próprio e autocadastro na API real", () => {
  it("consulta o próprio perfil sem mandar o contexto ao servidor", async () => {
    apiRequest.mockResolvedValue({ id: "user-9", status: "registration_pending" });

    await expect(getMyProfile({ userId: "user-9", email: "x@exemplo.com" })).resolves.toEqual({
      id: "user-9",
      status: "registration_pending",
    });
    expect(apiRequest).toHaveBeenCalledWith("/users/me", { authenticated: true });
  });

  it("conclui o autocadastro com o corpo do contrato", async () => {
    apiRequest.mockResolvedValue({ id: "user-9", status: "active" });

    await completeMyRegistration(REGISTRATION, { userId: "user-9" });

    expect(apiRequest).toHaveBeenCalledWith("/users/me/registration", {
      method: "POST",
      authenticated: true,
      body: REGISTRATION,
    });
  });

  it("consulta o CEP pelo Serviço de Usuários", async () => {
    apiRequest.mockResolvedValue({ postalCode: "80010000" });

    await lookupAddressByPostalCode("80010-000");

    expect(apiRequest).toHaveBeenCalledWith("/users/address-lookup?postalCode=80010-000", {
      authenticated: true,
    });
  });

  it("envia a foto como profilePhoto e começa em verificação", async () => {
    uploadImage.mockResolvedValue({ fileId: "file-7" });

    await expect(
      uploadProfilePhoto({ uri: "file:///eu.jpg", fileName: "eu.jpg", fileSize: 10, mimeType: "image/jpeg" }),
    ).resolves.toEqual({ fileId: "file-7", verification: "pending" });
    expect(uploadImage).toHaveBeenCalledWith({
      uri: "file:///eu.jpg",
      name: "eu.jpg",
      contentType: "image/jpeg",
      purpose: "profilePhoto",
    });
  });

  it("o convidado real com cadastro pendente vai para o autocadastro", async () => {
    apiRequest.mockResolvedValue({ id: "user-9", status: "registration_pending" });

    await expect(
      resolveAccessStage({ user: { id: "user-9", email: "x@exemplo.com" } }),
    ).resolves.toBe(ACCESS_STAGE.REGISTRATION);
  });

  it("o usuário ativo segue para o app", async () => {
    apiRequest.mockResolvedValue({ id: "user-1", status: "active" });

    await expect(resolveAccessStage({ user: { id: "user-1" } })).resolves.toBe(ACCESS_STAGE.READY);
  });
});
