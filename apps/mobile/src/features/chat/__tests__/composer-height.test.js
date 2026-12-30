// Altura do campo de escrever (AJUSTE-010; CHAT 24.01, 24.04 e 30.12): vazio tem
// uma linha, cresce com o texto, para em 6 linhas e volta a uma ao apagar ou enviar.
import {
  COMPOSER_LINE_HEIGHT,
  COMPOSER_MIN_HEIGHT,
  composerHeight,
  composerMaxHeight,
  fitWebField,
} from "../composer-height";

/** Altura que um texto de `lines` linhas pede, com a borda e o espaço interno. */
const contentOf = (lines, fontScale = 1) => 21 + COMPOSER_LINE_HEIGHT * fontScale * lines;

describe("altura pela quantidade de linhas", () => {
  it.each([
    ["vazio", 0, 44],
    ["1 linha", 1, 44],
    ["2 linhas", 2, 67],
    ["6 linhas", 6, 159],
    ["7 linhas", 7, 159],
    ["30 linhas", 30, 159],
  ])("%s", (_name, lines, height) => {
    expect(composerHeight(contentOf(lines))).toBe(height);
  });

  it("ao apagar, diminui linha por linha até voltar a uma", () => {
    expect([7, 6, 5, 4, 3, 2, 1, 0].map((lines) => composerHeight(contentOf(lines)))).toEqual([
      159, 159, 136, 113, 90, 67, 44, 44,
    ]);
  });
});

describe("altura máxima", () => {
  it("são 6 linhas, também com a letra do sistema maior", () => {
    expect(composerMaxHeight()).toBe(159);
    expect(composerMaxHeight({ fontScale: 1.3, visibleHeight: 800 })).toBeCloseTo(contentOf(6, 1.3));
  });

  it("num celular pequeno com o teclado aberto, continuam 6 linhas", () => {
    expect(composerMaxHeight({ visibleHeight: 640 - 260 })).toBe(159);
  });

  it("com a letra muito grande, fica em linhas inteiras até metade do que está à vista", () => {
    const height = composerMaxHeight({ fontScale: 2, visibleHeight: 640 - 260 });

    expect(height).toBe(contentOf(3, 2));
    expect(height).toBeLessThanOrEqual((640 - 260) / 2);
    expect(composerMaxHeight({ fontScale: 2, visibleHeight: 0 })).toBe(contentOf(1, 2));
  });
});

describe("campo do navegador", () => {
  /** Como o `textarea`: `scrollHeight` nunca é menor que a altura à vista. */
  function textarea() {
    const node = { lines: 1, style: {} };
    const shown = () => Math.max(COMPOSER_MIN_HEIGHT, parseFloat(node.style.height) || 0);
    return Object.defineProperties(node, {
      offsetHeight: { get: shown },
      clientHeight: { get: () => shown() - 2 },
      scrollHeight: { configurable: true, get: () => Math.max(shown() - 2, contentOf(node.lines) - 2) },
    });
  }

  it("cresce, para em 6 linhas e volta a uma quando o texto sai", () => {
    const node = textarea();
    const heights = [1, 2, 6, 7, 3, 1].map((lines) => {
      node.lines = lines;
      fitWebField(node, composerMaxHeight());
      return node.style.height;
    });

    expect(heights).toEqual(["44px", "67px", "159px", "159px", "90px", "44px"]);
  });

  it("durante a medida, a caixa em volta mantém a altura, para a lista de mensagens não rolar", () => {
    const node = textarea();
    const box = { style: {} };
    Object.defineProperty(box, "offsetHeight", { get: () => parseFloat(box.style.height) || node.offsetHeight });
    const measured = [];
    const asked = Object.getOwnPropertyDescriptor(node, "scrollHeight").get;
    Object.defineProperty(node, "scrollHeight", {
      get: () => {
        measured.push(box.offsetHeight);
        return asked();
      },
    });
    node.parentElement = box;
    node.lines = 6;
    fitWebField(node, composerMaxHeight());
    fitWebField(node, composerMaxHeight());

    expect(measured).toEqual([44, 159]);
    // Depois, a caixa volta a seguir o campo.
    expect(box.style.height).toBe("");
    expect(box.offsetHeight).toBe(159);
  });

  it("a barra de rolagem fica escondida durante a medida, para não somar uma linha", () => {
    const node = textarea();
    // Com a barra à vista, o texto fica mais estreito e pede uma linha a mais.
    Object.defineProperty(node, "scrollHeight", {
      get: () => contentOf(node.style.overflowY === "hidden" ? 2 : 3) - 2,
    });
    fitWebField(node, composerMaxHeight());

    expect(node.style.height).toBe("67px");
    expect(node.style.overflowY).toBe("");
  });

  it("sem o elemento da página, não faz nada", () => {
    expect(() => fitWebField(null, 159)).not.toThrow();
    expect(() => fitWebField({}, 159)).not.toThrow();
  });
});
