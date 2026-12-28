// "Copiar texto" no menu da mensagem (AJUSTE-007; DEC-089; CHAT 30.01): o que vai
// para a área de transferência e em quais mensagens a opção aparece.
jest.mock("expo-clipboard", () => ({ setStringAsync: jest.fn(async () => true) }));

const { setStringAsync } = require("expo-clipboard");
const { copyMessageText, copyTextOf } = require("@/features/chat/components/MessageActions/copy-text");
const { replySectionOf } = require("@/features/chat/components/MessageActions/reply-section");

const MESSAGE = Object.freeze({
  id: "m1",
  kind: "text",
  body: "Pessoal, o hóspede do 304 pediu **late checkout** até as 14h.",
  author: { id: "u1", name: "Carlos Pereira" },
});

const handlers = () => ({
  onQuote: jest.fn(),
  onOpenThread: jest.fn(),
  onCreateTask: jest.fn(),
  onCopy: jest.fn(),
});
const idsOf = (message, options) =>
  replySectionOf(message, { canWrite: true, ...handlers(), ...options }).items.map((item) => item.id);

beforeEach(() => jest.clearAllMocks());

describe("o texto copiado", () => {
  it("é o que aparece no balão, sem os símbolos da formatação", async () => {
    await copyMessageText(MESSAGE);

    expect(setStringAsync).toHaveBeenCalledTimes(1);
    expect(setStringAsync).toHaveBeenCalledWith("Pessoal, o hóspede do 304 pediu late checkout até as 14h.");
  });

  it("mantém as linhas e o endereço do link", () => {
    expect(copyTextOf({ body: "Cardápio de hoje:\nhttps://exemplo.test/cardapio" })).toBe(
      "Cardápio de hoje:\nhttps://exemplo.test/cardapio",
    );
  });

  it("mantém os marcadores das listas, como no balão", () => {
    expect(copyTextOf({ body: "Levar ao 304:\n- toalhas\n- **lençóis**" })).toBe("Levar ao 304:\n• toalhas\n• lençóis");
    expect(copyTextOf({ body: "1. conferir\n2. liberar" })).toBe("1. conferir\n2. liberar");
  });
});

describe("a opção no menu", () => {
  it("vem logo depois de \"Criar tarefa\", com o ícone do frame", () => {
    const options = handlers();
    const { items } = replySectionOf(MESSAGE, { canWrite: true, ...options });

    expect(items.map((item) => item.label)).toEqual([
      "Responder citando",
      "Responder em tópico",
      "Criar tarefa",
      "Copiar texto",
    ]);
    expect(items[3]).toEqual({ id: "copy", icon: "copy", label: "Copiar texto", onPress: options.onCopy });
  });

  it("não aparece sem texto, na apagada nem na de tipo desconhecido", () => {
    expect(idsOf({ ...MESSAGE, kind: "sticker", stickerId: "sura-01", body: undefined })).not.toContain("copy");
    expect(idsOf({ ...MESSAGE, kind: "image", body: "" })).not.toContain("copy");
    expect(idsOf({ ...MESSAGE, body: "  \n " })).not.toContain("copy");
    expect(idsOf({ ...MESSAGE, deletion: { by: "author" } })).toEqual([]);
    expect(idsOf({ ...MESSAGE, kind: "taskCreated" })).toEqual([]);
  });

  it("copia a legenda do anexo", () => {
    expect(idsOf({ ...MESSAGE, kind: "image", body: "Vazamento no 210" })).toContain("copy");
  });

  it("vale para quem só lê e na resposta de um tópico, que não têm as outras opções", () => {
    expect(idsOf(MESSAGE, { canWrite: false })).toEqual(["copy"]);
    expect(idsOf({ ...MESSAGE, threadRootId: "m0" })).toEqual(["copy"]);
  });

  it("sem conexão, continua disponível", () => {
    const { items } = replySectionOf(MESSAGE, { canWrite: true, ...handlers(), isOffline: true });

    expect(items.find((item) => item.id === "create-task").disabled).toBe(true);
    expect(items.find((item) => item.id === "copy").disabled).toBeUndefined();
  });
});
