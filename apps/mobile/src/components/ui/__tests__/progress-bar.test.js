import { getProgressRatio } from "../ProgressBar";

describe("getProgressRatio", () => {
  it("devolve a fração do máximo", () => {
    expect(getProgressRatio(35, 70)).toBe(0.5);
    expect(getProgressRatio(70, 70)).toBe(1);
  });

  it("não passa de cheio nem fica negativo", () => {
    expect(getProgressRatio(90, 70)).toBe(1);
    expect(getProgressRatio(-5, 70)).toBe(0);
  });

  it("trata máximo zero e valores inválidos como vazio", () => {
    expect(getProgressRatio(3, 0)).toBe(0);
    expect(getProgressRatio(Number.NaN, 10)).toBe(0);
    expect(getProgressRatio(undefined, 10)).toBe(0);
  });
});
