// O nome de quem entrou, para o menu e para "Eu (lembrete)" (AJUSTE-033).
jest.mock("../users/users-service", () => ({ getMyProfile: jest.fn() }));

const { ACCESS_STAGE, resolveAccessStage } = require("../auth/access-stage");
const {
  forgetMyName,
  myNameOf,
  requestMyName,
  subscribeToMyName,
} = require("../users/my-name");
const { getMyProfile } = require("../users/users-service");

const FERNANDA = { id: "user-3", email: "fernanda@sura.test", name: "Fernanda Rocha" };
const BRUNO = { id: "user-4", email: "bruno@sura.test", name: "Bruno Lima" };
const sessionOf = ({ id, email }) => ({ user: { id, email } });
const contextOf = ({ id, email }) => ({ userId: id, email });

beforeEach(() => {
  forgetMyName();
  getMyProfile.mockReset();
});

it("guarda o nome lido ao abrir o app, sem consultar de novo", async () => {
  getMyProfile.mockResolvedValue(FERNANDA);

  await expect(resolveAccessStage(sessionOf(FERNANDA))).resolves.toBe(ACCESS_STAGE.READY);
  await requestMyName(contextOf(FERNANDA));

  expect(myNameOf(FERNANDA.id)).toBe("Fernanda Rocha");
  expect(getMyProfile).toHaveBeenCalledTimes(1);
});

it("na troca de conta, esquece o nome anterior antes de ler o novo", async () => {
  getMyProfile.mockResolvedValueOnce(FERNANDA);
  await resolveAccessStage(sessionOf(FERNANDA));

  let answer;
  getMyProfile.mockReturnValueOnce(new Promise((resolve) => { answer = resolve; }));
  const access = resolveAccessStage(sessionOf(BRUNO));
  expect(myNameOf(FERNANDA.id)).toBeNull();
  expect(myNameOf(BRUNO.id)).toBeNull();

  answer(BRUNO);
  await access;
  expect(myNameOf(BRUNO.id)).toBe("Bruno Lima");
});

it("a resposta atrasada de uma conta não vira o nome da outra", async () => {
  let answer;
  getMyProfile.mockReturnValueOnce(new Promise((resolve) => { answer = resolve; }));
  const late = requestMyName(contextOf(FERNANDA));

  getMyProfile.mockRejectedValueOnce(new Error("fora do ar"));
  await resolveAccessStage(sessionOf(BRUNO));
  answer(FERNANDA);
  await late;

  expect(myNameOf(BRUNO.id)).toBeNull();
});

it("se a leitura da abertura falha, consulta mais uma vez e para", async () => {
  getMyProfile.mockRejectedValue(new Error("fora do ar"));
  await expect(resolveAccessStage(sessionOf(FERNANDA))).resolves.toBe(ACCESS_STAGE.READY);

  await requestMyName(contextOf(FERNANDA));
  await requestMyName(contextOf(FERNANDA));
  expect(myNameOf(FERNANDA.id)).toBeNull();
  expect(getMyProfile).toHaveBeenCalledTimes(2);

  // O próximo acesso tenta de novo.
  getMyProfile.mockResolvedValue(FERNANDA);
  await resolveAccessStage(sessionOf(FERNANDA));
  expect(myNameOf(FERNANDA.id)).toBe("Fernanda Rocha");
});

it("no autocadastro, só tem o nome depois de concluir", async () => {
  getMyProfile.mockResolvedValueOnce({ id: FERNANDA.id, status: "registration_pending" });
  await expect(resolveAccessStage(sessionOf(FERNANDA))).resolves.toBe(ACCESS_STAGE.REGISTRATION);
  expect(myNameOf(FERNANDA.id)).toBeNull();

  getMyProfile.mockResolvedValueOnce(FERNANDA);
  await requestMyName(contextOf(FERNANDA));
  expect(myNameOf(FERNANDA.id)).toBe("Fernanda Rocha");
});

it("na troca obrigatória da senha e sem conta, não consulta", async () => {
  await resolveAccessStage({ ...sessionOf(FERNANDA), passwordChangeRequired: true });
  await requestMyName({});

  expect(getMyProfile).not.toHaveBeenCalled();
});

it("avisa quem mostra o nome e para de avisar quando pedem", async () => {
  const listener = jest.fn();
  const stop = subscribeToMyName(listener);
  getMyProfile.mockResolvedValue(FERNANDA);

  await requestMyName(contextOf(FERNANDA));
  expect(listener).toHaveBeenCalledTimes(1);

  stop();
  forgetMyName();
  expect(listener).toHaveBeenCalledTimes(1);
});
