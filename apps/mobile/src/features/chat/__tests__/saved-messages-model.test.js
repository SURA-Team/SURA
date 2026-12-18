// Modelo das mensagens fixadas (SPEC-034, T032): quem pode fixar por tipo de
// conversa e o texto do estado vazio (CHAT 34.07, cenário 1.9), o prazo da
// fixada a partir de `expiresAt` e o rótulo da lista (CHAT 34.06, cenário
// 1.8), e os textos da faixa e do subtítulo da lista (CHAT 34.05 e 34.06).
const {
  currentPinnedMessages,
  isPinCurrent,
  isPinnedMessage,
  nextPinExpiryDelay,
  PIN_AUDIENCE,
  PIN_EXPIRY_DAY,
  pinAudienceOf,
  pinExpiryLabelOf,
  pinExpiryOf,
  pinnedBannerLabelOf,
  pinnedEmptyTextOf,
  pinnedListSubtitleOf,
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

describe("textos das fixadas (CHAT 34.05 a 34.07)", () => {
  it("estado vazio por tipo de conversa (cenário 1.9)", () => {
    expect(pinnedEmptyTextOf({ type: CONVERSATION_TYPE.GROUP })).toBe(
      "O dono do grupo pode fixar até 3 mensagens importantes no topo da conversa.",
    );
    expect(pinnedEmptyTextOf({ type: CONVERSATION_TYPE.CHANNEL })).toBe(
      "Quem gerencia o canal pode fixar até 3 mensagens importantes no topo da conversa.",
    );
    expect(pinnedEmptyTextOf({ type: CONVERSATION_TYPE.DIRECT })).toBe(
      "Vocês dois podem fixar até 3 mensagens importantes no topo da conversa.",
    );
    expect(pinnedEmptyTextOf({ type: "outro" })).toBeNull();
  });

  it("rótulo do prazo: Sempre, Até amanhã, Até hoje e Até a data (cenário 1.8)", () => {
    expect(pinExpiryLabelOf(pinned("m1"), NOW)).toBe("Sempre");
    expect(pinExpiryLabelOf(pinned("m1", at(7, 9, 20)), NOW)).toBe("Até amanhã, 09:20");
    expect(pinExpiryLabelOf(pinned("m1", at(6, 23, 5)), NOW)).toBe("Até hoje, 23:05");
    expect(pinExpiryLabelOf(pinned("m1", at(13, 10)), NOW)).toBe("Até 13/12");
    expect(pinExpiryLabelOf(pinned("m1", "ontem"), NOW)).toBeNull();
  });

  it("faixa e subtítulo da lista", () => {
    const list = [pinned("m3"), pinned("m2"), pinned("m1")];

    expect(pinnedBannerLabelOf(list)).toBe("Fixada · 1 de 3");
    expect(pinnedBannerLabelOf([])).toBeNull();
    expect(pinnedListSubtitleOf("Recepção — Turno da noite", list)).toBe("Recepção — Turno da noite · 3 de 3");
    expect(pinnedListSubtitleOf("Recepção — Turno da noite", [])).toBe("Recepção — Turno da noite");
  });

  it("diz se a mensagem está fixada", () => {
    expect(isPinnedMessage([pinned("m1")], "m1")).toBe(true);
    expect(isPinnedMessage([pinned("m1")], "m2")).toBe(false);
    expect(isPinnedMessage(undefined, "m1")).toBe(false);
  });
});

describe("textos da tela Mensagens salvas (CHAT 34.08)", () => {
  const { favoritesCountLabelOf, savedDateLabelOf } = require("@/features/chat/saved-messages-model");

  it("conta as favoritas no singular e no plural", () => {
    expect(favoritesCountLabelOf(3)).toBe("3 favoritas · de todas as conversas");
    expect(favoritesCountLabelOf(1)).toBe("1 favorita · de todas as conversas");
    expect(favoritesCountLabelOf(0)).toBe("0 favoritas · de todas as conversas");
    expect(favoritesCountLabelOf(undefined)).toBe("0 favoritas · de todas as conversas");
  });

  it("mostra Hoje no mesmo dia e o dia e o mês antes disso", () => {
    const now = new Date(2026, 11, 14, 10, 0).getTime();

    expect(savedDateLabelOf(new Date(2026, 11, 14, 0, 5).toISOString(), now)).toBe("Hoje");
    expect(savedDateLabelOf(new Date(2026, 10, 28, 23, 50).toISOString(), now)).toBe("28/11");
    expect(savedDateLabelOf("invalida", now)).toBe("");
  });
});
