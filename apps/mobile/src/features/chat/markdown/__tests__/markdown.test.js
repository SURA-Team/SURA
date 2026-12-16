import { MAX_LINK_LENGTH, firstLink, parse, plainText } from "../index";

// Leitor de marcação do aplicativo (SPEC-032, T011; pesquisa R2 e R4).
//
// Os casos do dialeto ficam num arquivo só, lido também pelo teste de
// `strip_markdown` e `first_link` do `chat-api` (T009, T010). Para cada caso:
// `input`, `plainText`, `firstLink` e `segments`, que é a saída de `parse`.
// Enquanto o arquivo não existe, esse grupo aparece como pulado.

function loadCases() {
  let data;
  try {
    data = require("../../../../../../../services/chat-api/tests/fixtures/markdown_cases.json");
  } catch {
    return null;
  }
  return Array.isArray(data) ? data : data.cases;
}

const sharedCases = loadCases();
const describeShared = sharedCases ? describe : describe.skip;

describeShared("arquivo de casos comum com o chat-api", () => {
  const cases = sharedCases ?? [];
  const label = (c, i) => c.name ?? c.description ?? `caso ${i + 1}`;

  test.each(cases.map((c, i) => [label(c, i), c]))("parse: %s", (_name, c) => {
    expect(parse(c.input)).toEqual(c.segments);
  });

  test.each(cases.map((c, i) => [label(c, i), c]))("plainText: %s", (_name, c) => {
    expect(plainText(c.input)).toBe(c.plainText);
  });

  test.each(cases.map((c, i) => [label(c, i), c]))("firstLink: %s", (_name, c) => {
    expect(firstLink(c.input)).toBe(c.firstLink ?? null);
  });
});

const p = (...segments) => ({ type: "paragraph", segments });

describe("parse", () => {
  test("os quatro formatos na linha, sem os símbolos", () => {
    expect(parse("a **b** *c* _d_ ~~e~~ `f`")).toEqual([
      p(
        { text: "a " },
        { text: "b", marks: ["bold"] },
        { text: " " },
        { text: "c", marks: ["italic"] },
        { text: " " },
        { text: "d", marks: ["italic"] },
        { text: " " },
        { text: "e", marks: ["strike"] },
        { text: " " },
        { text: "f", marks: ["code"] },
      ),
    ]);
  });

  test("formatos aninhados vão de fora para dentro", () => {
    expect(parse("**a _b_**")).toEqual([
      p({ text: "a ", marks: ["bold"] }, { text: "b", marks: ["bold", "italic"] }),
    ]);
  });

  test("bloco de código guarda a marcação como texto e não vira link", () => {
    const text = "```\n**x** https://a.com\n```";
    expect(parse(text)).toEqual([{ type: "codeBlock", text: "**x** https://a.com" }]);
    expect(firstLink(text)).toBeNull();
    expect(plainText(text)).toBe("**x** https://a.com");
  });

  test("bloco de código que não fecha fica como foi escrito", () => {
    expect(plainText("```\nx")).toBe("```\nx");
  });

  test("listas com marcador e numeradas", () => {
    expect(parse("- a\n* b\n1. c\n2) d\n   - e")).toEqual([
      { type: "listItem", ordered: false, marker: "-", segments: [{ text: "a" }] },
      { type: "listItem", ordered: false, marker: "*", segments: [{ text: "b" }] },
      { type: "listItem", ordered: true, marker: "1.", segments: [{ text: "c" }] },
      { type: "listItem", ordered: true, marker: "2)", segments: [{ text: "d" }] },
      { type: "listItem", ordered: false, marker: "-", segments: [{ text: "e" }] },
    ]);
    expect(plainText("- a\n1. c")).toBe("a\n1. c");
  });

  test("lista aninhada (4 espaços) fica como foi escrita", () => {
    expect(parse("    - a")).toEqual([p({ text: "    - a" })]);
  });

  test("título, citação, tabela, imagem e HTML ficam como foram escritos", () => {
    for (const text of ["# t", "> c", "| a | b |", "![x](https://a.com/i.png)", "<script>alert(1)</script>", "<img onerror=x>"]) {
      expect(parse(text)).toEqual([p({ text })]);
      expect(firstLink(text)).toBeNull();
    }
  });

  test("marcação que não fecha, '5 * 3' e nome_do_arquivo ficam como foram escritos", () => {
    for (const text of ["**a", "5 * 3", "nome_do_arquivo", "a ~~ b", "`a", "* a*"]) {
      expect(plainText(text)).toBe(text === "* a*" ? "a*" : text);
    }
  });

  test("a barra mostra o símbolo como texto", () => {
    expect(parse("\\*a\\*")).toEqual([p({ text: "*a*" })]);
  });

  test("texto vazio não tem blocos", () => {
    expect(parse("")).toEqual([]);
    expect(plainText("")).toBe("");
    expect(firstLink("")).toBeNull();
  });

  test("quebras de linha e espaços preservados", () => {
    expect(plainText("a\n\n  **b**  \nc")).toBe("a\n\n  b  \nc");
  });
});

describe("links", () => {
  test("http, https, www e [texto](https://…)", () => {
    expect(parse("veja https://a.com/x e www.b.com e [site](https://c.com)")).toEqual([
      p(
        { text: "veja " },
        { text: "https://a.com/x", href: "https://a.com/x" },
        { text: " e " },
        { text: "www.b.com", href: "https://www.b.com" },
        { text: " e " },
        { text: "site", href: "https://c.com" },
      ),
    ]);
    expect(firstLink("http://a.com")).toBe("http://a.com");
    expect(firstLink("www.b.com")).toBe("https://www.b.com");
    expect(plainText("[site](https://c.com)")).toBe("site");
  });

  test("pontuação e aspas no fim ficam fora do link", () => {
    expect(firstLink("veja https://a.com/x.")).toBe("https://a.com/x");
    expect(firstLink("(https://a.com/x)!")).toBe("https://a.com/x");
    expect(firstLink('"https://a.com",')).toBe("https://a.com");
  });

  test("só o primeiro link, fora de código", () => {
    expect(firstLink("`https://a.com` https://b.com https://c.com")).toBe("https://b.com");
    expect(firstLink("`https://a.com`")).toBeNull();
  });

  test("javascript:, data: e ftp: não viram link", () => {
    for (const text of [
      "[clique](javascript:alert(1))",
      "javascript:alert(1)",
      "data:text/html,<b>x</b>",
      "[x](data:text/html,x)",
      "ftp://a.com",
      "[x](ftp://a.com)",
    ]) {
      expect(firstLink(text)).toBeNull();
      expect(plainText(text)).toBe(text);
    }
  });

  test("endereço acima do limite não vira link e fica inteiro", () => {
    const long = `https://a.com/${"x".repeat(MAX_LINK_LENGTH)}`;
    expect(firstLink(long)).toBeNull();
    expect(parse(long)).toEqual([p({ text: long })]);
    expect(firstLink(`[a](${long})`)).toBeNull();
  });

  test("o limite mede o endereço final, com https:// no www.", () => {
    const atLimit = `www.${"x".repeat(MAX_LINK_LENGTH - "https://www.".length)}`;
    expect(firstLink(atLimit)).toBe(`https://${atLimit}`);
    expect(firstLink(`${atLimit}x`)).toBeNull();
    const over = `www.${"x".repeat(2044)}`;
    expect(firstLink(over)).toBeNull();
    expect(parse(over)).toEqual([p({ text: over })]);
  });

  test("texto do link pode ter formato, mas não outro link", () => {
    expect(parse("[**a** www.b.com](https://c.com)")).toEqual([
      p(
        { text: "a", marks: ["bold"], href: "https://c.com" },
        { text: " www.b.com", href: "https://c.com" },
      ),
    ]);
  });
});

describe("corpo aleatório", () => {
  test("2.000 textos com os símbolos do dialeto não lançam exceção", () => {
    const pieces = ["*", "**", "_", "~~", "~", "`", "```", "\\", "[", "]", "(", ")", "![", "- ", "1. ", "# ", "> ",
      "https://", "www.", "http://a.b", "javascript:", "a", "b", " ", "\n", ".", "<", ">", "|", "é"];
    let seed = 32;
    const random = () => {
      seed = (seed * 1103515245 + 12345) % 2147483648;
      return seed / 2147483648;
    };
    for (let n = 0; n < 2000; n += 1) {
      let text = "";
      const size = Math.floor(random() * 40);
      for (let k = 0; k < size; k += 1) text += pieces[Math.floor(random() * pieces.length)];
      expect(() => {
        parse(text);
        plainText(text);
        firstLink(text);
      }).not.toThrow();
      const link = firstLink(text);
      if (link !== null) expect(link).toMatch(/^https?:\/\//);
    }
  });
});
