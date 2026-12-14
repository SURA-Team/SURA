// Modelo das mensagens fixadas (SPEC-034, T032, só a lógica): quem pode fixar
// por tipo de conversa, para o estado vazio (cenário 1.9), e o prazo da fixada
// a partir de `expiresAt` (cenário 1.8). Os textos da tela ficam para as telas
// (T034 e T035), conferidos com o Figma (T037).
const {
  currentPinnedMessages,
  isPinCurrent,
  nextPinExpiryDelay,
  PIN_AUDIENCE,
  PIN_EXPIRY_DAY,
  pinAudienceOf,
  pinExpiryOf,
} = require("@/features/chat/saved-messages-model");
const { CONVERSATION_TYPE } = require("@/services/chat/chat-types");

// 06/12, 10:00, no fuso do aparelho.
const NOW = new Date(2026, 11, 6, 10, 0).getTime();
const at = (day, hour, minute = 0) => new Date(2026, 11, day, hour, minute).toISOString();
const pinned = (id, expiresAt) => ({
  message: { id },
  duration: expiresAt ? "oneDay" : "always",
  pinnedAt: at(6, 9),
  ...(expiresAt ? { expiresAt } : {}),
});

describe("quem pode fixar, para o estado vazio (cenário 1.9)", () => {
  it("troca conforme o tipo de conversa", () => {
    expect(pinAudienceOf({ type: CONVERSATION_TYPE.GROUP })).toBe(PIN_AUDIENCE.GROUP_OWNER);
    expect(pinAudienceOf({ type: CONVERSATION_TYPE.CHANNEL })).toBe(PIN_AUDIENCE.CHANNEL_MANAGER);
    expect(pinAudienceOf({ type: CONVERSATION_TYPE.DIRECT })).toBe(PIN_AUDIENCE.BOTH_PARTICIPANTS);
  });

  it("devolve null sem conversa ou com tipo desconhecido", () => {
    expect(pinAudienceOf(null)).toBeNull();
    expect(pinAudienceOf({ type: "outro" })).toBeNull();
  });
});

describe("prazo da fixada (cenário 1.8)", () => {
  it("sem expiresAt, vale até alguém desafixar", () => {
    expect(pinExpiryOf(pinned("m1"), NOW)).toEqual({ always: true });
    expect(isPinCurrent(pinned("m1"), NOW)).toBe(true);
  });

  it("vence amanhã: dia, data e hora no fuso do aparelho", () => {
    expect(pinExpiryOf(pinned("m1", at(7, 9, 20)), NOW)).toEqual({
      always: false,
      day: PIN_EXPIRY_DAY.TOMORROW,
      date: "07/12",
      time: "09:20",
    });
  });

  it("vence hoje ou depois de amanhã", () => {
    expect(pinExpiryOf(pinned("m1", at(6, 23, 5)), NOW)).toMatchObject({
      day: PIN_EXPIRY_DAY.TODAY,
      time: "23:05",
    });
    expect(pinExpiryOf(pinned("m1", at(13, 10)), NOW)).toMatchObject({
      day: PIN_EXPIRY_DAY.LATER,
      date: "13/12",
    });
  });

  it("expiresAt inválido não vira rótulo nem fixada vigente", () => {
    expect(pinExpiryOf(pinned("m1", "ontem"), NOW)).toBeNull();
    expect(isPinCurrent(pinned("m1", "ontem"), NOW)).toBe(false);
  });

  it("tira as vencidas, mantendo a ordem do servidor", () => {
    const list = [
      pinned("m3", at(7, 10)),
      pinned("m2", at(6, 10)), // vence exatamente agora
      pinned("m1"),
    ];

    expect(currentPinnedMessages(list, NOW).map((item) => item.message.id)).toEqual(["m3", "m1"]);
    expect(currentPinnedMessages(undefined, NOW)).toEqual([]);
  });

  it("calcula o tempo até o vencimento mais próximo", () => {
    const list = [pinned("m3", at(13, 10)), pinned("m2", at(6, 11, 30)), pinned("m1")];

    expect(nextPinExpiryDelay(list, NOW)).toBe(90 * 60 * 1000);
    expect(nextPinExpiryDelay([pinned("m1")], NOW)).toBeNull();
    expect(nextPinExpiryDelay([pinned("m2", at(6, 9))], NOW)).toBe(0);
  });
});
