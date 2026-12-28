// Leitor de marcação do Chat (SPEC-032, pesquisa R2).
//
// Transforma o texto de uma mensagem, guardado como foi escrito, numa lista de
// blocos e trechos que o balão desenha com `Text` aninhados, sem HTML e sem
// `WebView`. A mesma regra está no servidor, em
// `services/chat-api/src/chat_api/domain/markdown.py`, e os dois lados são
// conferidos pelo arquivo de casos comum (pesquisa, R4).
//
// Dialeto do MVP: `**negrito**`, `*itálico*` e `_itálico_`, `~~tachado~~`,
// `` `código` `` e bloco entre linhas com três crases, listas com `- `, `* `,
// `1. ` e `1) ` (um nível, até 3 espaços antes do marcador) e links `http`,
// `https`, `www.` e `[texto](https://…)`. Uma linha nova é sempre quebra de
// linha. `\` antes de um símbolo o mostra como texto. O resto (títulos,
// citação, tabela, imagem, HTML, lista aninhada) e a marcação que não fecha
// aparecem como foram escritos.
//
// Formas devolvidas por `parse`:
//   { type: "paragraph", segments }
//   { type: "listItem", ordered: false, marker: "-" | "*", segments }
//   { type: "listItem", ordered: true, marker: "1." | "1)", segments }
//   { type: "codeBlock", text }
// Cada trecho: { text, marks?: ("bold" | "italic" | "strike" | "code")[], href? }
// `marks` vai de fora para dentro e não aparece quando está vazio; `href` só
// existe nos links, sempre `http` ou `https` (`www.` vira `https://www.`).

/** Tamanho máximo do endereço final de um link (`href`, já com `https://` no `www.`), em caracteres. */
export const MAX_LINK_LENGTH = 2048;

const ESCAPABLE = new Set("\\`*_~[]()#>!-+.|{}<\"'".split(""));
const TRAILING_PUNCTUATION = new Set(".,;:!?)\"'\u201d\u2019".split(""));
const LINK_START = /^(?:https?:\/\/|www\.)/i;
const LINK_URL = /^https?:\/\/\S+$/i;
const FENCE_OPEN = /^ {0,3}```/;
const FENCE_CLOSE = /^ {0,3}```\s*$/;
const UNORDERED_ITEM = /^ {0,3}([-*]) (.*)$/;
const ORDERED_ITEM = /^ {0,3}(\d{1,9})([.)]) (.*)$/;
const WORD_CHAR = /[\p{L}\p{N}]/u;
const SPACE = /\s/;

function isSpace(ch) {
  return ch === undefined || SPACE.test(ch);
}

function isWordChar(ch) {
  return ch !== undefined && WORD_CHAR.test(ch);
}

/** Fim (índice da crase que fecha) do código na linha que abre em `start`, ou -1. */
function codeSpanEnd(src, start) {
  const end = src.indexOf("`", start + 1);
  return end > start + 1 ? end : -1;
}

/**
 * Procura o fechamento de `delim` aberto em `start`. Devolve `{ inner, end }`
 * ou `null` quando a marcação não fecha na linha.
 */
function findClosing(src, start, delim) {
  const open = start + delim.length;
  if (isSpace(src[open])) return null;
  if (delim === "_" && isWordChar(src[start - 1])) return null;

  let j = open;
  while (j < src.length) {
    const ch = src[j];
    if (ch === "\\" && j + 1 < src.length) {
      j += 2;
      continue;
    }
    if (ch === "`") {
      const end = codeSpanEnd(src, j);
      if (end > 0) {
        j = end + 1;
        continue;
      }
    }
    if (delim === "*" && src.startsWith("**", j)) {
      j += 2;
      continue;
    }
    if (src.startsWith(delim, j) && j > open && !isSpace(src[j - 1])) {
      if (delim !== "_" || !isWordChar(src[j + delim.length])) {
        return { inner: src.slice(open, j), end: j + delim.length };
      }
    }
    j += 1;
  }
  return null;
}

/** `[texto](endereço)` aberto em `start`: `{ label, url, end }` ou `null`. */
function findBracketLink(src, start) {
  let j = start + 1;
  while (j < src.length && src[j] !== "]") {
    if (src[j] === "\\") j += 1;
    j += 1;
  }
  if (j >= src.length || src[j + 1] !== "(") return null;
  const close = src.indexOf(")", j + 2);
  if (close < 0) return null;
  return { label: src.slice(start + 1, j), url: src.slice(j + 2, close), end: close + 1 };
}

/** Link escrito como endereço, a partir de `start`: `{ raw, url, end }`. */
function readBareLink(src, start) {
  let end = start;
  while (end < src.length && !SPACE.test(src[end]) && src[end] !== "<" && src[end] !== ">" && src[end] !== "`") {
    end += 1;
  }
  const raw = src.slice(start, end);
  let url = raw;
  while (url.length > 0 && TRAILING_PUNCTUATION.has(url[url.length - 1])) {
    url = url.slice(0, -1);
  }
  return { raw, url, end };
}

function hrefOf(url) {
  return /^www\./i.test(url) ? `https://${url}` : url;
}

function isValidBareLink(url) {
  const prefix = url.match(LINK_START)[0];
  const rest = url.slice(prefix.length);
  return rest.length > 0 && !TRAILING_PUNCTUATION.has(rest[0]) && hrefOf(url).length <= MAX_LINK_LENGTH;
}

function sameStyle(a, b) {
  const am = a.marks ?? [];
  const bm = b.marks ?? [];
  return a.href === b.href && am.length === bm.length && am.every((mark, i) => mark === bm[i]);
}

function pushSegment(out, segment) {
  if (!segment.text) return;
  const last = out[out.length - 1];
  if (last && sameStyle(last, segment)) {
    last.text += segment.text;
  } else {
    out.push({ ...segment });
  }
}

function withMark(segments, mark) {
  return segments.map((segment) => ({ ...segment, marks: [mark, ...(segment.marks ?? [])] }));
}

function withHref(segments, href) {
  return segments.map((segment) => ({ ...segment, href }));
}

const DELIMITERS = [
  ["**", "bold"],
  ["~~", "strike"],
  ["*", "italic"],
  ["_", "italic"],
];

/** Trechos de uma linha. Sem links quando `allowLinks` é falso (texto de um link). */
function parseInline(src, allowLinks) {
  const out = [];
  let text = "";
  const flush = () => {
    pushSegment(out, { text });
    text = "";
  };
  const emit = (segments) => {
    flush();
    for (const segment of segments) pushSegment(out, segment);
  };

  let i = 0;
  while (i < src.length) {
    const ch = src[i];

    if (ch === "\\" && ESCAPABLE.has(src[i + 1])) {
      text += src[i + 1];
      i += 2;
      continue;
    }

    if (ch === "`") {
      const end = codeSpanEnd(src, i);
      if (end > 0) {
        emit([{ text: src.slice(i + 1, end), marks: ["code"] }]);
        i = end + 1;
        continue;
      }
      text += ch;
      i += 1;
      continue;
    }

    if (ch === "!" && src[i + 1] === "[") {
      // Imagem: fica como foi escrita, sem link (FR-002).
      const image = findBracketLink(src, i + 1);
      if (image) {
        text += src.slice(i, image.end);
        i = image.end;
        continue;
      }
    }

    if (ch === "[" && allowLinks) {
      const link = findBracketLink(src, i);
      if (link && link.label.length > 0 && LINK_URL.test(link.url) && link.url.length <= MAX_LINK_LENGTH) {
        emit(withHref(parseInline(link.label, false), link.url));
        i = link.end;
        continue;
      }
    }

    if (allowLinks && (ch === "h" || ch === "H" || ch === "w" || ch === "W") && !isWordChar(src[i - 1])) {
      if (LINK_START.test(src.slice(i, i + 8))) {
        const bare = readBareLink(src, i);
        if (LINK_START.test(bare.url) && isValidBareLink(bare.url)) {
          emit([{ text: bare.url, href: hrefOf(bare.url) }]);
          i += bare.url.length;
          continue;
        }
        // Endereço longo demais ou incompleto: fica como foi escrito, inteiro.
        text += bare.raw;
        i = bare.end;
        continue;
      }
    }

    let matched = false;
    for (const [delim, mark] of DELIMITERS) {
      if (!src.startsWith(delim, i)) continue;
      const closing = findClosing(src, i, delim);
      if (closing) {
        emit(withMark(parseInline(closing.inner, allowLinks), mark));
        i = closing.end;
        matched = true;
        break;
      }
    }
    if (matched) continue;

    text += ch;
    i += 1;
  }
  flush();
  return out;
}

/** Blocos e trechos do texto, na ordem em que foram escritos. */
export function parse(text) {
  if (typeof text !== "string" || text.length === 0) return [];
  const lines = text.split("\n");
  const blocks = [];

  for (let i = 0; i < lines.length; i += 1) {
    const line = lines[i];

    if (FENCE_OPEN.test(line)) {
      let close = -1;
      for (let k = i + 1; k < lines.length; k += 1) {
        if (FENCE_CLOSE.test(lines[k])) {
          close = k;
          break;
        }
      }
      if (close > 0) {
        blocks.push({ type: "codeBlock", text: lines.slice(i + 1, close).join("\n") });
        i = close;
        continue;
      }
    }

    const unordered = line.match(UNORDERED_ITEM);
    if (unordered) {
      blocks.push({
        type: "listItem",
        ordered: false,
        marker: unordered[1],
        segments: parseInline(unordered[2], true),
      });
      continue;
    }

    const ordered = line.match(ORDERED_ITEM);
    if (ordered) {
      blocks.push({
        type: "listItem",
        ordered: true,
        marker: `${ordered[1]}${ordered[2]}`,
        segments: parseInline(ordered[3], true),
      });
      continue;
    }

    blocks.push({ type: "paragraph", segments: parseInline(line, true) });
  }
  return blocks;
}

function segmentsText(segments) {
  return segments.map((segment) => segment.text).join("");
}

/** Texto de um bloco sem os símbolos de marcação. */
export function blockPlainText(block) {
  if (block.type === "codeBlock") return block.text;
  const body = segmentsText(block.segments);
  return block.type === "listItem" && block.ordered ? `${block.marker} ${body}` : body;
}

/**
 * Texto sem os símbolos de marcação, com as quebras de linha mantidas. É o
 * que `strip_markdown` devolve no servidor e o que o leitor de tela lê.
 */
export function plainText(text) {
  return parse(text).map(blockPlainText).join("\n");
}

/**
 * Endereço do primeiro link do texto, fora de código, com `https://` no lugar
 * de `www.`, ou `null`. É o link da prévia (ADR-051, item 3).
 */
export function firstLink(text) {
  for (const block of parse(text)) {
    if (block.type === "codeBlock") continue;
    const link = block.segments.find((segment) => segment.href);
    if (link) return link.href;
  }
  return null;
}
