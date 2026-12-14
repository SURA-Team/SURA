import { FORMATS, applyFormat } from "../apply-format";
import { parse, plainText } from "../index";

// Botões de formatação aplicados ao texto selecionado (SPEC-032, T017, parte
// da lógica; FR-001a). O texto final é o mesmo da marcação digitada
// (CHAT 32.03): a mesma string e a mesma leitura de `parse`.

const selectionOf = (text, selected) => {
  const start = text.indexOf(selected);
  return { start, end: start + selected.length };
};

describe("applyFormat com texto selecionado", () => {
  it.each([
    [FORMATS.BOLD, "Chegada **amanhã** cedo", "bold"],
    [FORMATS.ITALIC, "Chegada _amanhã_ cedo", "italic"],
    [FORMATS.STRIKE, "Chegada ~~amanhã~~ cedo", "strike"],
    [FORMATS.CODE, "Chegada `amanhã` cedo", "code"],
  ])("%s envolve a seleção como a marcação digitada", (format, typed, mark) => {
    const text = "Chegada amanhã cedo";
    const result = applyFormat(text, selectionOf(text, "amanhã"), format);

    expect(result.text).toBe(typed);
    expect(parse(result.text)).toEqual(parse(typed));
    expect(parse(result.text)[0].segments).toContainEqual({ text: "amanhã", marks: [mark] });
    expect(result.text.slice(result.selection.start, result.selection.end)).toBe("amanhã");
  });

  it("list põe '- ' no começo de cada linha da seleção", () => {
    const text = "Itens:\nlençol\ntoalha\nsabonete";
    const result = applyFormat(text, selectionOf(text, "lençol\ntoalha\nsabonete"), FORMATS.LIST);
    const typed = "Itens:\n- lençol\n- toalha\n- sabonete";

    expect(result.text).toBe(typed);
    expect(parse(result.text)).toEqual(parse(typed));
    expect(parse(result.text).slice(1).map((block) => block.type)).toEqual([
      "listItem",
      "listItem",
      "listItem",
    ]);
    expect(result.text.slice(result.selection.start, result.selection.end)).toBe(
      "- lençol\n- toalha\n- sabonete",
    );
  });

  it("list não marca as linhas vazias da seleção", () => {
    const text = "um\n\ndois";
    const result = applyFormat(text, { start: 0, end: text.length }, FORMATS.LIST);

    expect(result.text).toBe("- um\n\n- dois");
  });

  it("link escreve [seleção](https://) e deixa o cursor para o endereço", () => {
    const text = "Veja o manual hoje";
    const result = applyFormat(text, selectionOf(text, "manual"), FORMATS.LINK);

    expect(result.text).toBe("Veja o [manual](https://) hoje");
    expect(result.selection.start).toBe(result.selection.end);
    expect(result.text.slice(0, result.selection.start)).toBe("Veja o [manual](https://");

    const completed = `${result.text.slice(0, result.selection.start)}sura.test/manual${result.text.slice(
      result.selection.end,
    )}`;
    expect(parse(completed)).toEqual(parse("Veja o [manual](https://sura.test/manual) hoje"));
    expect(parse(completed)[0].segments).toContainEqual({
      text: "manual",
      href: "https://sura.test/manual",
    });
  });

  it("deixa os espaços das pontas fora da marcação, para o leitor fechar", () => {
    const text = "Chegada amanhã cedo";
    const result = applyFormat(text, selectionOf(text, " amanhã "), FORMATS.BOLD);

    expect(result.text).toBe("Chegada **amanhã** cedo");
    expect(plainText(result.text)).toBe(text);
  });

  it("na seleção de várias linhas, marca cada linha, porque a marcação não atravessa linhas", () => {
    const text = "primeira\nsegunda";
    const result = applyFormat(text, { start: 0, end: text.length }, FORMATS.STRIKE);

    expect(result.text).toBe("~~primeira~~\n~~segunda~~");
    expect(plainText(result.text)).toBe(text);
    expect(result.selection).toEqual({ start: 0, end: result.text.length });
  });

  it("aceita a seleção de trás para frente", () => {
    const text = "Chegada amanhã cedo";
    const { start, end } = selectionOf(text, "amanhã");

    expect(applyFormat(text, { start: end, end: start }, FORMATS.BOLD).text).toBe(
      "Chegada **amanhã** cedo",
    );
  });

  it("o texto sem marcação continua o mesmo depois de cada formato", () => {
    const text = "Chegada amanhã cedo";
    for (const format of [FORMATS.BOLD, FORMATS.ITALIC, FORMATS.STRIKE, FORMATS.CODE]) {
      expect(plainText(applyFormat(text, selectionOf(text, "amanhã"), format).text)).toBe(text);
    }
  });
});

describe("applyFormat no exemplo do CHAT 32.02", () => {
  it("negrito em \"Atenção\" mantém o texto selecionado", () => {
    const text = "Atenção: check-in às 15h";
    const result = applyFormat(text, selectionOf(text, "Atenção"), FORMATS.BOLD);

    expect(result.text).toBe("**Atenção**: check-in às 15h");
    expect(result.text.slice(result.selection.start, result.selection.end)).toBe("Atenção");
  });
});

describe("applyFormat sem efeito", () => {
  it("sem seleção, o texto e o cursor ficam como estão", () => {
    const text = "Chegada amanhã";
    for (const format of Object.values(FORMATS)) {
      expect(applyFormat(text, { start: 3, end: 3 }, format)).toEqual({
        text,
        selection: { start: 3, end: 3 },
      });
    }
  });

  it("seleção só de espaços não ganha marcação", () => {
    const text = "a   b";
    for (const format of Object.values(FORMATS)) {
      expect(applyFormat(text, { start: 1, end: 4 }, format).text).toBe(text);
    }
  });

  it("formato desconhecido não muda nada", () => {
    expect(applyFormat("abc", { start: 0, end: 3 }, "heading")).toEqual({
      text: "abc",
      selection: { start: 0, end: 3 },
    });
  });

  it("seleção fora do texto é limitada ao tamanho dele", () => {
    expect(applyFormat("abc", { start: 1, end: 99 }, FORMATS.BOLD).text).toBe("a**bc**");
  });
});
