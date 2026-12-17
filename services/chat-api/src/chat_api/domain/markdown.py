"""Marcacao do texto da mensagem: o dialeto do MVP (SPEC-032, T012; plano, T18).

`body` e guardado como foi escrito (pesquisa, R1). Este modulo tira a marcacao onde o
servidor precisa de texto simples e escolhe o primeiro link, com a mesma regra do
leitor do aplicativo (`apps/mobile/src/features/chat/markdown/index.js`), passo a
passo. Os dois lados sao conferidos contra o mesmo arquivo de casos,
`tests/fixtures/markdown_cases.json` (pesquisa, R4): um caso novo vale para os dois.
Puro: sem banco, sem HTTP e sem dependencia.

Quem usa: `MessagePreview.body` (SPEC-032), o push (SPEC-028), o trecho citado
(SPEC-030) e o indice de busca (SPEC-033), com
`from chat_api.domain.markdown import strip_markdown, first_link`.

Dialeto (pesquisa, R2): `**negrito**`, `*italico*` e `_italico_`, `~~tachado~~`,
`` `codigo` `` e bloco entre linhas com tres crases, listas com `- `, `* `, `1. ` e
`1) ` (um nivel, ate 3 espacos antes do marcador) e links `http`, `https`, `www.` e
`[texto](https://...)`, ate 2.048 caracteres. Uma linha nova e sempre quebra de
linha. `\\` antes de um simbolo o mostra como texto. O resto (titulos, citacao,
tabela, imagem, HTML, lista aninhada) e a marcacao que nao fecha ficam como foram
escritos.

A leitura (`_parse`) devolve os mesmos blocos que o `parse` do aplicativo:
    {"type": "paragraph", "segments": [...]}
    {"type": "listItem", "ordered": False, "marker": "-" | "*", "segments": [...]}
    {"type": "listItem", "ordered": True, "marker": "1." | "1)", "segments": [...]}
    {"type": "codeBlock", "text": "..."}
Cada trecho: {"text", "marks"?: ["bold" | "italic" | "strike" | "code", ...], "href"?},
com `marks` de fora para dentro.
"""

from __future__ import annotations

import re
import unicodedata
from bisect import bisect_right
from typing import Any

__all__ = ["first_link", "strip_markdown"]

MAX_LINK_LENGTH = 2048

_ESCAPABLE = frozenset("\\`*_~[]()#>!-+.|{}<\"'")
_TRAILING_PUNCTUATION = frozenset(".,;:!?)\"'\u201d\u2019")
# Os mesmos espacos do `\s` do JavaScript, para os dois lados lerem igual.
_SPACES = frozenset(
    "\t\n\v\f\r \u00a0\u1680\u2028\u2029\u202f\u205f\u3000\ufeff"
    + "".join(chr(c) for c in range(0x2000, 0x200B))
)
_LINK_START = re.compile(r"https?://|www\.", re.IGNORECASE)
_LINK_URL = re.compile(
    r"https?://[^" + re.escape("".join(sorted(_SPACES))) + r"]+", re.IGNORECASE
)
_FENCE_OPEN = re.compile(r" {0,3}```")
_FENCE_CLOSE = re.compile(r" {0,3}```[" + re.escape("".join(sorted(_SPACES))) + r"]*")
# O `.` do JavaScript nao casa `\r`, `\u2028` nem `\u2029`: a linha com um deles nao e item.
_UNORDERED_ITEM = re.compile(r" {0,3}([-*]) ([^\r\u2028\u2029]*)")
_ORDERED_ITEM = re.compile(r" {0,3}([0-9]{1,9})([.)]) ([^\r\u2028\u2029]*)")
_DELIMITERS = (("**", "bold"), ("~~", "strike"), ("*", "italic"), ("_", "italic"))

Segment = dict[str, Any]
Block = dict[str, Any]


def strip_markdown(text: str) -> str:
    """Devolve o texto sem os simbolos dos seis formatos do MVP.

    Mantem as quebras de linha, nao corta e nao junta linhas: isso e de quem chama.
    O que nao e marcacao do MVP, e a marcacao que nao fecha, fica como foi escrito.
    """

    return "\n".join(_block_plain_text(block) for block in _parse(text))


def first_link(text: str) -> str | None:
    """Devolve o endereco do primeiro link, com `https://` no lugar de `www.`, ou `None`.

    Ignora o que esta dentro de codigo. E a regra com que o aplicativo escolhe o link
    da previa (ADR-051, item 3).
    """

    for block in _parse(text):
        if block["type"] == "codeBlock":
            continue
        for segment in block["segments"]:
            if "href" in segment:
                return segment["href"]
    return None


# --- Leitura ----------------------------------------------------------------------


def _parse(text: str) -> list[Block]:
    if not text:
        return []
    lines = text.split("\n")
    # Linhas que fecham um bloco de codigo, para achar a proxima sem varrer de novo.
    fence_closes = [k for k, line in enumerate(lines) if _FENCE_CLOSE.fullmatch(line)]
    blocks: list[Block] = []
    i = 0
    while i < len(lines):
        line = lines[i]

        if _FENCE_OPEN.match(line):
            position = bisect_right(fence_closes, i)
            if position < len(fence_closes):
                close = fence_closes[position]
                blocks.append(
                    {"type": "codeBlock", "text": "\n".join(lines[i + 1 : close])}
                )
                i = close + 1
                continue

        unordered = _UNORDERED_ITEM.fullmatch(line)
        ordered = None if unordered else _ORDERED_ITEM.fullmatch(line)
        if unordered:
            blocks.append(
                {
                    "type": "listItem",
                    "ordered": False,
                    "marker": unordered.group(1),
                    "segments": _parse_inline(unordered.group(2), allow_links=True),
                }
            )
        elif ordered:
            blocks.append(
                {
                    "type": "listItem",
                    "ordered": True,
                    "marker": ordered.group(1) + ordered.group(2),
                    "segments": _parse_inline(ordered.group(3), allow_links=True),
                }
            )
        else:
            blocks.append(
                {"type": "paragraph", "segments": _parse_inline(line, allow_links=True)}
            )
        i += 1
    return blocks


def _parse_inline(src: str, *, allow_links: bool) -> list[Segment]:
    """Trechos de uma linha. Sem links quando `allow_links` e falso (texto de um link)."""

    out: list[Segment] = []
    pending: list[str] = []
    closers: dict[str, list[int]] = {}

    def flush() -> None:
        _push_segment(out, {"text": "".join(pending)})
        pending.clear()

    def emit(segments: list[Segment]) -> None:
        flush()
        for segment in segments:
            _push_segment(out, segment)

    i = 0
    length = len(src)
    while i < length:
        ch = src[i]

        if ch == "\\" and i + 1 < length and src[i + 1] in _ESCAPABLE:
            pending.append(src[i + 1])
            i += 2
            continue

        if ch == "`":
            end = _code_span_end(src, i)
            if end > 0:
                emit([{"text": src[i + 1 : end], "marks": ["code"]}])
                i = end + 1
            else:
                pending.append(ch)
                i += 1
            continue

        if ch == "!" and src.startswith("[", i + 1):
            # Imagem: fica como foi escrita, sem link (FR-002).
            image = _find_bracket_link(src, i + 1, closers)
            if image is not None:
                pending.append(src[i : image[2]])
                i = image[2]
                continue

        if ch == "[" and allow_links:
            link = _find_bracket_link(src, i, closers)
            if link is not None:
                label, url, end = link
                if label and _LINK_URL.fullmatch(url) and len(url) <= MAX_LINK_LENGTH:
                    emit(_with_href(_parse_inline(label, allow_links=False), url))
                    i = end
                    continue

        if (
            allow_links
            and ch in "hHwW"
            and not _is_word_char(src[i - 1] if i > 0 else None)
            and _LINK_START.match(src[i : i + 8])
        ):
            raw, url, end = _read_bare_link(src, i)
            if _LINK_START.match(url) and _is_valid_bare_link(url):
                emit([{"text": url, "href": _href_of(url)}])
                i += len(url)
            else:
                # Endereco longo demais ou incompleto: fica como foi escrito, inteiro.
                pending.append(raw)
                i = end
            continue

        matched = False
        for delim, mark in _DELIMITERS:
            if not src.startswith(delim, i):
                continue
            closing = _find_closing(src, i, delim, closers)
            if closing is not None:
                inner, end = closing
                emit(_with_mark(_parse_inline(inner, allow_links=allow_links), mark))
                i = end
                matched = True
                break
        if matched:
            continue

        pending.append(ch)
        i += 1

    flush()
    return out


def _is_space(ch: str | None) -> bool:
    return ch is None or ch in _SPACES


def _is_word_char(ch: str | None) -> bool:
    # O mesmo `[\p{L}\p{N}]` do aplicativo.
    return ch is not None and unicodedata.category(ch)[0] in ("L", "N")


def _char_at(src: str, index: int) -> str | None:
    return src[index] if 0 <= index < len(src) else None


def _code_span_end(src: str, start: int) -> int:
    """Indice da crase que fecha o codigo aberto em `start`, ou -1."""

    end = src.find("`", start + 1)
    return end if end > start + 1 else -1


def _find_closing(
    src: str, start: int, delim: str, closers: dict[str, list[int]]
) -> tuple[str, int] | None:
    """Fechamento de `delim` aberto em `start`: `(conteudo, fim)`, ou `None`.

    Anda pela linha como o `findClosing` do aplicativo: pula o que vem depois de `\\`,
    o codigo na linha e, para `*`, o `**`. Para nao varrer a linha de novo a cada
    abertura, usa a tabela de `_closer_table`.
    """

    opening = start + len(delim)
    if _is_space(_char_at(src, opening)):
        return None
    if delim == "_" and _is_word_char(_char_at(src, start - 1)):
        return None

    table = closers.get(delim)
    if table is None:
        table = closers[delim] = _closer_table(src, delim)
    # Na propria abertura so valem os pulos: o fechamento precisa de conteudo.
    following = _skip(src, opening, delim)
    end = table[following if following is not None else opening + 1]
    if end < 0:
        return None
    return src[opening:end], end + len(delim)


def _skip(src: str, j: int, delim: str) -> int | None:
    """Para onde a busca do fechamento pula a partir de `j`, ou `None` se nao pula."""

    if src[j] == "\\" and j + 1 < len(src):
        return j + 2
    if src[j] == "`":
        end = _code_span_end(src, j)
        if end > 0:
            return end + 1
    if delim == "*" and src.startswith("**", j):
        return j + 2
    return None


def _closer_table(src: str, delim: str) -> list[int]:
    """Para cada posicao `j`, onde a busca que passa por `j` acha o fechamento, ou -1."""

    length = len(src)
    table = [-1] * (length + 2)
    for j in range(length - 1, -1, -1):
        following = _skip(src, j, delim)
        if following is not None:
            table[j] = table[min(following, length)]
        elif (
            src.startswith(delim, j)
            and j > 0
            and not _is_space(src[j - 1])
            and (delim != "_" or not _is_word_char(_char_at(src, j + len(delim))))
        ):
            table[j] = j
        else:
            table[j] = table[j + 1]
    return table


def _find_bracket_link(
    src: str, start: int, closers: dict[str, list[int]]
) -> tuple[str, str, int] | None:
    """`[texto](endereco)` aberto em `start`: `(texto, endereco, fim)`, ou `None`."""

    table = closers.get("]")
    if table is None:
        table = closers["]"] = _bracket_table(src)
    j = table[min(start + 1, len(src))]
    if j >= len(src) or _char_at(src, j + 1) != "(":
        return None
    close = src.find(")", j + 2)
    if close < 0:
        return None
    return src[start + 1 : j], src[j + 2 : close], close + 1


def _bracket_table(src: str) -> list[int]:
    """Para cada posicao, o `]` a que chega a busca que parte dela (pulando `\\`), ou o fim."""

    length = len(src)
    table = [length] * (length + 1)
    for j in range(length - 1, -1, -1):
        if src[j] == "]":
            table[j] = j
        elif src[j] == "\\":
            table[j] = table[min(j + 2, length)]
        else:
            table[j] = table[j + 1]
    return table


def _read_bare_link(src: str, start: int) -> tuple[str, str, int]:
    """Endereco escrito a partir de `start`: `(como foi escrito, sem pontuacao, fim)`."""

    end = start
    while end < len(src) and src[end] not in _SPACES and src[end] not in "<>`":
        end += 1
    raw = src[start:end]
    url = raw
    while url and url[-1] in _TRAILING_PUNCTUATION:
        url = url[:-1]
    return raw, url, end


def _href_of(url: str) -> str:
    return "https://" + url if url[:4].lower() == "www." else url


def _is_valid_bare_link(url: str) -> bool:
    prefix = _LINK_START.match(url)
    assert prefix is not None
    rest = url[prefix.end() :]
    # O limite vale para o endereco ja com `https://` no lugar de `www.`
    # (modelo de dados, `link_previews.url`).
    return (
        bool(rest)
        and rest[0] not in _TRAILING_PUNCTUATION
        and len(_href_of(url)) <= MAX_LINK_LENGTH
    )


def _same_style(a: Segment, b: Segment) -> bool:
    return a.get("href") == b.get("href") and a.get("marks", []) == b.get("marks", [])


def _push_segment(out: list[Segment], segment: Segment) -> None:
    if not segment["text"]:
        return
    if out and _same_style(out[-1], segment):
        out[-1] = {**out[-1], "text": out[-1]["text"] + segment["text"]}
    else:
        out.append(dict(segment))


def _with_mark(segments: list[Segment], mark: str) -> list[Segment]:
    return [
        {**segment, "marks": [mark, *segment.get("marks", [])]} for segment in segments
    ]


def _with_href(segments: list[Segment], href: str) -> list[Segment]:
    return [{**segment, "href": href} for segment in segments]


# --- Texto simples ----------------------------------------------------------------


def _block_plain_text(block: Block) -> str:
    if block["type"] == "codeBlock":
        return block["text"]
    body = "".join(segment["text"] for segment in block["segments"])
    if block["type"] == "listItem" and block["ordered"]:
        return f"{block['marker']} {body}"
    return body
