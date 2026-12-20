import {
  clampSegmentPosition,
  dragSegmentPosition,
  resolveSegmentIndex,
  segmentIndexAt,
} from "../SegmentedControl/segment-position";

const WIDTH = 150;

describe("dragSegmentPosition", () => {
  it("converte o deslocamento do dedo em opções", () => {
    expect(dragSegmentPosition(0, 75, WIDTH, 2)).toBe(0.5);
    expect(dragSegmentPosition(1, -150, WIDTH, 2)).toBe(0);
  });

  it("não deixa o marcador sair da faixa", () => {
    expect(dragSegmentPosition(1, 400, WIDTH, 2)).toBe(1);
    expect(dragSegmentPosition(0, -400, WIDTH, 2)).toBe(0);
  });

  it("fica parado enquanto a largura ainda não foi medida", () => {
    expect(dragSegmentPosition(1, 80, 0, 2)).toBe(1);
  });
});

describe("resolveSegmentIndex", () => {
  it("para na opção mais próxima", () => {
    expect(resolveSegmentIndex(0.4, 0, WIDTH, 2)).toBe(0);
    expect(resolveSegmentIndex(0.6, 0, WIDTH, 2)).toBe(1);
  });

  it("um peteleco leva à opção seguinte mesmo sem passar do meio", () => {
    expect(resolveSegmentIndex(0.2, 1000, WIDTH, 2)).toBe(1);
    expect(resolveSegmentIndex(0.8, -1000, WIDTH, 2)).toBe(0);
  });

  it("não passa da última opção por mais forte que seja o peteleco", () => {
    expect(resolveSegmentIndex(1, 5000, WIDTH, 3)).toBe(2);
    expect(resolveSegmentIndex(0, -5000, WIDTH, 3)).toBe(0);
  });
});

describe("segmentIndexAt", () => {
  it("acha a opção sob o toque", () => {
    expect(segmentIndexAt(10, WIDTH, 2)).toBe(0);
    expect(segmentIndexAt(160, WIDTH, 2)).toBe(1);
    expect(segmentIndexAt(299, WIDTH, 2)).toBe(1);
  });

  it("toques nas bordas caem na opção da ponta", () => {
    expect(segmentIndexAt(-3, WIDTH, 2)).toBe(0);
    expect(segmentIndexAt(310, WIDTH, 2)).toBe(1);
  });
});

describe("clampSegmentPosition", () => {
  it("lida com lista vazia", () => {
    expect(clampSegmentPosition(3, 0)).toBe(0);
  });
});
