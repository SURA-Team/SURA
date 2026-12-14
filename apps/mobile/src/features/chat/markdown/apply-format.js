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
 * - `link`: o cursor fica depois de `https://`, para completar o endereço.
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
