// Balão com a mensagem formatada (SPEC-032, T014; CHAT 32.01): negrito,
// itálico, tachado e código sem os símbolos (cenário 1.1, SC-001); listas com
// marcador e numeradas (cenário 1.2); título, tabela e citação como foram
// escritos (cenário 1.4); marcação que não fecha e "5 * 3" como foram
// escritos (cenário 1.5 e casos de borda); e o leitor de tela com o texto sem
// os símbolos.
jest.mock("expo-web-browser", () => ({ openBrowserAsync: jest.fn(() => Promise.resolve()) }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { StyleSheet, Text, View } = require("react-native");
const MessageBubble = require("@/features/chat/components/MessageBubble").default;
const FormattedText = require("@/features/chat/components/FormattedText").default;
const { fontVariants } = require("@/theme");

let renderer;

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
});

function renderBubble(body, { isOwn = false } = {}) {
  act(() => {
    renderer = create(
      React.createElement(MessageBubble, {
        isOwn,
        showAuthor: true,
        message: { body, createdAt: "2026-12-14T12:20:00Z", author: { name: "Gerência" } },
      }),
    );
  });
}

/** Texto como aparece na tela: as strings do `Text` de fora, na ordem. */
function collect(node) {
  return node.children.map((child) => (typeof child === "string" ? child : collect(child))).join("");
}

const body = () => renderer.root.findByType(FormattedText).findAllByType(Text)[0];
const shown = () => collect(body());
const segment = (text) =>
  renderer.root.findAll((node) => node.type === Text && node.props.children === text)[0];
const styleOf = (text) => StyleSheet.flatten(segment(text).props.style) ?? {};
const bubbleLabel = () =>
  renderer.root.findAll((node) => node.type === View && node.props.accessible)[0].props.accessibilityLabel;

describe("balão formatado (cenário 1.1, SC-001)", () => {
  it("negrito sem os símbolos (CHAT 32.01)", () => {
    renderBubble("**Atenção:** check-in do grupo da excursão às 15h.");

    expect(shown()).toBe("Atenção: check-in do grupo da excursão às 15h.");
    expect(styleOf("Atenção:").fontFamily).toBe(fontVariants.inter.bold.fontFamily);
    expect(styleOf(" check-in do grupo da excursão às 15h.").fontFamily).toBeUndefined();
  });

  it("itálico com _ e *, tachado e código sem os símbolos", () => {
    renderBubble("Horário antigo: ~~14h~~ → _15h_ ou *16h*. Código do Wi-Fi: `BATEL2026`");

    expect(shown()).toBe("Horário antigo: 14h → 15h ou 16h. Código do Wi-Fi: BATEL2026");
    expect(styleOf("14h").textDecorationLine).toBe("line-through");
    expect(styleOf("15h").fontStyle).toBe("italic");
    expect(styleOf("16h").fontStyle).toBe("italic");
    expect(styleOf("BATEL2026").fontFamily).toMatch(/Menlo|monospace/);
  });

  it("formatos combinados", () => {
    renderBubble("**_urgente_**");

    expect(shown()).toBe("urgente");
    expect(styleOf("urgente")).toMatchObject({
      fontFamily: fontVariants.inter.bold.fontFamily,
      fontStyle: "italic",
    });
  });

  it("bloco de código entre três crases, sem as crases", () => {
    renderBubble("Antes\n```\nlinha **1**\n```\nDepois");

    expect(shown()).toBe("Antes\nlinha **1**\nDepois");
    expect(styleOf("linha **1**").fontFamily).toMatch(/Menlo|monospace/);
  });
});

describe("listas (cenário 1.2)", () => {
  it("itens com - e * aparecem com marcador", () => {
    renderBubble("Checklist do turno:\n- Conferir o cofre\n* Repor itens de banho\n- Atualizar o quadro");

    expect(shown()).toBe(
      "Checklist do turno:\n• Conferir o cofre\n• Repor itens de banho\n• Atualizar o quadro",
    );
  });

  it("itens numerados mantêm o número", () => {
    renderBubble("1. Abrir o caixa\n2) Conferir o troco");

    expect(shown()).toBe("1. Abrir o caixa\n2) Conferir o troco");
  });
});

describe("marcação fora do MVP e malformada (cenários 1.4 e 1.5)", () => {
  it.each([
    ["título", "# Passagem de turno"],
    ["citação", "> como combinado"],
    ["tabela", "| quarto | status |\n| --- | --- |\n| 101 | livre |"],
    ["negrito que não fecha", "**Atenção: check-in"],
    ["asterisco solto", "5 * 3 = 15"],
    ["crase que não fecha", "o código é `abc"],
  ])("%s aparece como foi escrito", (_name, text) => {
    renderBubble(text);

    expect(shown()).toBe(text);
  });
});

describe("leitor de tela", () => {
  it("lê o texto sem os símbolos da marcação", () => {
    renderBubble("**Atenção:** check-in às _15h_\n- Conferir o cofre");

    const label = bubbleLabel();
    expect(label).toContain("Gerência: Atenção: check-in às 15h\nConferir o cofre.");
    expect(label).not.toMatch(/\*\*|_15h_|- Conferir/);
  });

  it("na mensagem enviada também", () => {
    renderBubble("~~14h~~ `BATEL2026`", { isOwn: true });

    expect(bubbleLabel()).toContain("Você: 14h BATEL2026.");
  });
});
