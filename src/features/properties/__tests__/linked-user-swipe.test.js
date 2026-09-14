const {
  SWIPE_ACTION,
  SWIPE_FLING_VELOCITY,
  SWIPE_MIN_DISTANCE,
  resolveSwipeAction,
  swipeProgress,
  swipeThresholdFor,
} = require("../linked-user-swipe");

// Card de 400 pontos: o limite é 30%, ou seja, 120.
const WIDTH = 400;
const THRESHOLD = 120;

describe("swipeThresholdFor", () => {
  it("usa 30% da largura do card", () => {
    expect(swipeThresholdFor(WIDTH)).toBe(THRESHOLD);
  });

  it("não fica abaixo do mínimo em cards estreitos", () => {
    expect(swipeThresholdFor(100)).toBe(SWIPE_MIN_DISTANCE);
  });

  it("usa o mínimo enquanto a largura ainda não foi medida", () => {
    expect(swipeThresholdFor(0)).toBe(SWIPE_MIN_DISTANCE);
    expect(swipeThresholdFor(undefined)).toBe(SWIPE_MIN_DISTANCE);
  });
});

describe("swipeProgress", () => {
  it.each([
    [0, 0],
    [60, 0.5],
    [-60, 0.5],
    [THRESHOLD, 1],
    [THRESHOLD * 2, 1],
  ])("arrastar %i vale %d do caminho", (translationX, expected) => {
    expect(swipeProgress(translationX, WIDTH)).toBe(expected);
  });
});

describe("resolveSwipeAction", () => {
  it("inativa ao soltar depois do limite para a esquerda", () => {
    expect(resolveSwipeAction(-THRESHOLD, 0, WIDTH)).toBe(
      SWIPE_ACTION.INACTIVATE,
    );
  });

  it("move ao soltar depois do limite para a direita", () => {
    expect(resolveSwipeAction(THRESHOLD, 0, WIDTH)).toBe(SWIPE_ACTION.MOVE);
  });

  it.each([
    ["sem ter saído do lugar", 0, 0],
    ["antes do limite, devagar", -THRESHOLD + 1, -100],
    ["pouco antes do limite, para a direita", THRESHOLD - 1, 100],
  ])("volta o card %s", (_label, translationX, velocityX) => {
    expect(resolveSwipeAction(translationX, velocityX, WIDTH)).toBeNull();
  });

  describe("arrasto rápido", () => {
    it("vale a partir da metade do limite, na mesma direção", () => {
      expect(
        resolveSwipeAction(-THRESHOLD / 2, -SWIPE_FLING_VELOCITY, WIDTH),
      ).toBe(SWIPE_ACTION.INACTIVATE);
      expect(
        resolveSwipeAction(THRESHOLD / 2, SWIPE_FLING_VELOCITY, WIDTH),
      ).toBe(SWIPE_ACTION.MOVE);
    });

    it("não vale antes da metade do limite", () => {
      expect(
        resolveSwipeAction(THRESHOLD / 2 - 1, SWIPE_FLING_VELOCITY * 2, WIDTH),
      ).toBeNull();
    });

    // Passou do limite e jogou o card de volta: é desistência.
    it("cancela quando volta rápido depois de passar do limite", () => {
      expect(
        resolveSwipeAction(-THRESHOLD * 1.5, SWIPE_FLING_VELOCITY, WIDTH),
      ).toBeNull();
    });
  });
});
