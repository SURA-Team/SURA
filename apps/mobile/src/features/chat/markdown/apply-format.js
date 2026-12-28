// Botões de formatação do campo de escrever (SPEC-032, FR-001a, T026;
// pesquisa, "Botões de formatação").
//
// `applyFormat` aplica um dos seis formatos ao texto selecionado e devolve o
// texto e a seleção novos. O resultado é a mesma marcação que o colaborador
// digitaria (CHAT 32.03), lida pelo leitor de `./index.js`:
//   bold   → `**seleção**`
//   italic → `_seleção_`
//   strike → `~~seleção~~`
//   code   → `` `seleção` ``
//   list   → `- ` no começo de cada linha da seleção
//   link   → `[seleção](https://)`
//
// Sem texto selecionado, nada muda. Conferido no frame CHAT 32.02 (T027): a
// barra só aparece com texto selecionado (sem seleção, CHAT 32.01 e 32.03 não
// a mostram), e depois do negrito "Atenção" continua selecionado.
//
// Tocar de novo no botão de um formato já aplicado à seleção (o botão ativo,
// `appliedFormats`) tira o formato: os símbolos em volta da seleção, ou o
// `- ` das linhas da lista, saem, e o texto continua selecionado (resposta da
// UX/UI de 2026-12-15, tarefa do Suricato 7d5927e6, item 032-2).

/** Formatos dos botões, na ordem da barra. */
export const FORMATS = Object.freeze({
  BOLD: "bold",
  ITALIC: "italic",
  STRIKE: "strike",
  CODE: "code",
  LIST: "list",
  LINK: "link",
});

const WRAPPERS = {
  [FORMATS.BOLD]: "**",
  [FORMATS.ITALIC]: "_",
  [FORMATS.STRIKE]: "~~",
  [FORMATS.CODE]: "`",
};

const LIST_PREFIX = "- ";
const LINK_URL_PLACEHOLDER = "https://";

/**
 * Formatos já aplicados ao texto selecionado, para o botão aparecer ativo
 * (CHAT 32.02: "Atenção" selecionado, com o negrito aplicado). Um formato de
 * envolver está ativo quando a seleção está entre os símbolos dele; a lista,
 * quando todas as linhas da seleção começam por `- `.
 *
 * @param {string} text
 * @param {{ start: number, end: number }} selection
 * @returns {string[]}
 */
export function appliedFormats(text, selection) {
  const start = Math.min(selection?.start ?? 0, selection?.end ?? 0);
  const end = Math.max(selection?.start ?? 0, selection?.end ?? 0);
  if (typeof text !== "string" || start === end) return [];

  const before = text.slice(0, start);
  const after = text.slice(end);
  const active = Object.entries(WRAPPERS)
    .filter(([format, delim]) => {
      if (!before.endsWith(delim) || !after.startsWith(delim)) return false;
      // `_` e `` ` `` não contam quando fazem parte de um símbolo mais longo.
      if (format === FORMATS.ITALIC || format === FORMATS.CODE) {
        return !before.endsWith(delim + delim) && !after.startsWith(delim + delim);
      }
      return true;
    })
    .map(([format]) => format);

  const lines = text.slice(start, end).split("\n").filter((line) => line.trim());
  if (lines.length > 0 && lines.every((line) => line.startsWith(LIST_PREFIX))) active.push(FORMATS.LIST);

  return active;
}

/** Tira o formato já aplicado à seleção (segundo toque no botão ativo). */
function removeFormat(before, selected, after, start, format) {
  if (WRAPPERS[format]) {
    const size = WRAPPERS[format].length;
    const text = `${before.slice(0, -size)}${selected}${after.slice(size)}`;

    return { text, selection: { start: start - size, end: start - size + selected.length } };
  }

  const replacement = selected
    .split("\n")
    .map((line) => (line.startsWith(LIST_PREFIX) ? line.slice(LIST_PREFIX.length) : line))
    .join("\n");

  return {
    text: `${before}${replacement}${after}`,
    selection: { start, end: start + replacement.length },
  };
}

function normalizeSelection(text, selection) {
  const clamp = (value) => Math.min(Math.max(Number.isInteger(value) ? value : 0, 0), text.length);
  const a = clamp(selection?.start);
  const b = clamp(selection?.end ?? selection?.start);

  return { start: Math.min(a, b), end: Math.max(a, b) };
}

/**
 * Envolve cada linha da seleção com `delim`. Os espaços das pontas ficam fora
 * da marcação, porque o leitor não abre nem fecha junto de um espaço.
 */
function wrapLines(selected, delim) {
  return selected
    .split("\n")
    .map((line) => {
      const match = line.match(/^(\s*)(.*?)(\s*)$/s);
      const [, before, core, after] = match;
      return core ? `${before}${delim}${core}${delim}${after}` : line;
    })
    .join("\n");
}

function prefixLines(selected) {
  return selected
    .split("\n")
    .map((line) => (line.trim() ? `${LIST_PREFIX}${line}` : line))
    .join("\n");
}

/**
 * Aplica `format` a `selection` (`{ start, end }`, em unidades de UTF-16,
 * como no `TextInput`) de `text`.
 *
 * - `bold`, `italic`, `strike` e `code`: a seleção nova é o mesmo texto,
 *   agora entre os símbolos (na seleção de uma linha só);
 * - `list`: a seleção nova cobre as linhas com o marcador;
 * - `link`: o cursor fica depois de `https://`, para completar o endereço;
 * - formato já aplicado à seleção (`appliedFormats`): sai, e a seleção
 *   continua no mesmo texto.
 *
 * @returns {{ text: string, selection: { start: number, end: number } }}
 */
export function applyFormat(text, selection, format) {
  const source = typeof text === "string" ? text : "";
  const { start, end } = normalizeSelection(source, selection);
  const unchanged = { text: source, selection: { start, end } };

  if (start === end) return unchanged;

  const before = source.slice(0, start);
  const selected = source.slice(start, end);
  const after = source.slice(end);

  if (appliedFormats(source, { start, end }).includes(format)) {
    return removeFormat(before, selected, after, start, format);
  }

  let replacement;
  let next;

  if (WRAPPERS[format]) {
    const delim = WRAPPERS[format];
    replacement = wrapLines(selected, delim);
    if (replacement === selected) return unchanged;

    const single = !selected.includes("\n") && selected.trim() === selected;
    next = single
      ? { start: start + delim.length, end: start + delim.length + selected.length }
      : { start, end: start + replacement.length };
  } else if (format === FORMATS.LIST) {
    replacement = prefixLines(selected);
    if (replacement === selected) return unchanged;
    next = { start, end: start + replacement.length };
  } else if (format === FORMATS.LINK) {
    if (!selected.trim()) return unchanged;
    replacement = `[${selected}](${LINK_URL_PLACEHOLDER})`;
    const caret = start + replacement.length - 1;
    next = { start: caret, end: caret };
  } else {
    return unchanged;
  }

  return { text: `${before}${replacement}${after}`, selection: next };
}
