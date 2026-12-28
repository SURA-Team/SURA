const centerFocusedInput =
  require("../KeyboardAwareScrollView/center-focused-input").default;

// Cenário de referência: rolagem ocupando de y=100 a y=700 na tela, teclado
// cobrindo a partir de y=400. Sobra a faixa 100–400, cujo centro é 250.
const SCROLL = Object.freeze({ y: 100, height: 600 });
const KEYBOARD_TOP = 400;

function center(overrides = {}) {
  return centerFocusedInput({
    scroll: SCROLL,
    keyboardTop: KEYBOARD_TOP,
    offset: 0,
    maxOffset: 1000,
    ...overrides,
  });
}

describe("centerFocusedInput", () => {
  it("sobe o campo que está abaixo do centro visível", () => {
    // Campo de 50px começando em 350: centro em 375, 125 abaixo do centro (250).
    expect(center({ input: { y: 350, height: 50 } })).toBe(125);
  });

  it("desce o campo que está acima do centro visível", () => {
    // Campo com centro em 150, 100 acima do centro. Só dá para descer se já
    // houver deslocamento para devolver.
    expect(center({ input: { y: 125, height: 50 }, offset: 300 })).toBe(200);
  });

  it("não mexe no campo que já está centralizado", () => {
    expect(center({ input: { y: 225, height: 50 } })).toBeNull();
  });

  it("ignora diferenças menores que a tolerância", () => {
    expect(center({ input: { y: 227, height: 50 } })).toBeNull();
  });

  describe("limites da rolagem", () => {
    it("nunca produz deslocamento negativo", () => {
      // Campo bem no topo, sem deslocamento para devolver.
      const result = center({ input: { y: 110, height: 40 }, offset: 0 });

      expect(result === null || result >= 0).toBe(true);
    });

    it("para no topo em vez de passar dele", () => {
      // Precisaria voltar 150, mas só há 30 de deslocamento.
      expect(center({ input: { y: 75, height: 50 }, offset: 30 })).toBe(0);
    });

    it("não passa do fim da rolagem", () => {
      // Pediria 125, mas o conteúdo só permite 40.
      expect(
        center({ input: { y: 350, height: 50 }, offset: 0, maxOffset: 40 }),
      ).toBe(40);
    });

    it("não rola quando o conteúdo cabe inteiro na tela", () => {
      expect(
        center({ input: { y: 350, height: 50 }, offset: 0, maxOffset: -200 }),
      ).toBeNull();
    });

    it("não insiste quando já está na melhor posição possível", () => {
      // Já está no fim da rolagem e o campo ainda ficaria abaixo do centro.
      expect(
        center({ input: { y: 350, height: 50 }, offset: 40, maxOffset: 40 }),
      ).toBeNull();
    });
  });

  describe("teclado", () => {
    it("usa a rolagem inteira quando o teclado está fechado", () => {
      // Sem teclado, o centro visível é 400 e o campo de centro 375 já está lá.
      expect(
        center({ input: { y: 350, height: 50 }, keyboardTop: null }),
      ).toBeNull();
    });

    it("recalcula para cima quando o teclado sobe e cobre o campo", () => {
      const input = { y: 350, height: 50 };

      expect(center({ input, keyboardTop: null })).toBeNull();
      expect(center({ input, keyboardTop: KEYBOARD_TOP })).toBe(125);
    });

    it("desiste quando o teclado cobre a rolagem inteira", () => {
      expect(
        center({ input: { y: 350, height: 50 }, keyboardTop: 100 }),
      ).toBeNull();
    });
  });

  describe("troca de campo com o teclado aberto", () => {
    it("calcula a partir do deslocamento já aplicado", () => {
      const first = center({ input: { y: 350, height: 50 }, offset: 0 });
      expect(first).toBe(125);

      // O segundo campo fica 80 abaixo do primeiro, que agora está centrado.
      const second = center({
        input: { y: 305, height: 50 },
        offset: first,
      });

      expect(second).toBe(205);
    });
  });

  describe("medidas ausentes", () => {
    it.each([
      ["sem campo", { input: null }],
      ["sem rolagem", { input: { y: 350, height: 50 }, scroll: null }],
      [
        "rolagem sem altura",
        { input: { y: 350, height: 50 }, scroll: { y: 100, height: 0 } },
      ],
      // O último campo focado continua anotado depois que o teclado fecha, e até
      // o próximo foco a anotação pode apontar para um campo já desmontado.
      ["com campo sem altura, que saiu da tela", { input: { y: 0, height: 0 } }],
    ])("não faz nada %s", (_label, overrides) => {
      expect(center(overrides)).toBeNull();
    });
  });
});
