// Altura do menu da mensagem (AJUSTE-007; CHAT 30.01): abre com a altura do frame,
// fica do tamanho das opções quando são poucas e, ao puxar a barrinha, vai até
// mostrar tudo ou até perto do topo da tela.
const {
  MENU_TOP_GAP,
  menuHeightBounds,
  pulledMenuHeight,
  settledMenuHeight,
} = require("@/features/chat/components/MessageActions/menu-height");

const FRAME = { screenHeight: 844 };

describe("as duas alturas do menu", () => {
  it("abre com os 333 pontos do frame, na tela do frame", () => {
    expect(menuHeightBounds({ ...FRAME, contentHeight: 650 })).toEqual({ initial: 333, full: 650 });
  });

  it.each([568, 740, 915, 1180])("numa tela de %i pontos, abre com cerca de 40%% dela", (screenHeight) => {
    const { initial } = menuHeightBounds({ screenHeight, contentHeight: 2000 });

    expect(initial / screenHeight).toBeGreaterThan(0.38);
    expect(initial / screenHeight).toBeLessThan(0.41);
  });

  it("com poucas opções, fica só do tamanho delas e não cresce", () => {
    expect(menuHeightBounds({ ...FRAME, contentHeight: 210 })).toEqual({ initial: 210, full: 210 });
  });

  it("todo aberto, para antes da barra do celular, no topo", () => {
    const { full } = menuHeightBounds({ ...FRAME, topInset: 47, contentHeight: 2000 });

    expect(full).toBe(844 - 47 - MENU_TOP_GAP);
  });

  it("a barra de baixo maior que a margem do frame não rouba espaço das opções", () => {
    expect(menuHeightBounds({ ...FRAME, bottomInset: 20, contentHeight: 650 }).initial).toBe(333);
    expect(menuHeightBounds({ ...FRAME, bottomInset: 48, contentHeight: 650 }).initial).toBe(333 + 16);
  });

  it("antes de medir as opções, já abre com a altura do frame", () => {
    expect(menuHeightBounds(FRAME)).toEqual({ initial: 333, full: 844 - MENU_TOP_GAP });
  });
});

describe("puxar a barrinha", () => {
  const bounds = { initial: 333, full: 650 };

  it("a altura segue o dedo, sem passar das duas alturas", () => {
    expect(pulledMenuHeight(333, -100, bounds)).toBe(433);
    expect(pulledMenuHeight(333, -900, bounds)).toBe(650);
    expect(pulledMenuHeight(650, 100, bounds)).toBe(550);
    expect(pulledMenuHeight(333, 200, bounds)).toBe(333);
  });

  it("ao soltar, para cima abre tudo e para baixo volta à altura inicial", () => {
    expect(settledMenuHeight(333, -60, 0, bounds)).toBe(650);
    expect(settledMenuHeight(650, 60, 0, bounds)).toBe(333);
  });

  it("um puxão curto e rápido vale como um puxão inteiro", () => {
    expect(settledMenuHeight(333, -10, -800, bounds)).toBe(650);
    expect(settledMenuHeight(650, 10, 800, bounds)).toBe(333);
  });

  it("um movimento pequeno, sem embalo, não muda a altura", () => {
    expect(settledMenuHeight(333, -10, 0, bounds)).toBe(333);
    expect(settledMenuHeight(650, 10, 0, bounds)).toBe(650);
  });

  it("puxar para baixo na altura inicial não encolhe nem fecha", () => {
    expect(settledMenuHeight(333, 200, 900, bounds)).toBe(333);
  });
});
