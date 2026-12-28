"""Regras puras da busca no historico (SPEC-033; pesquisa R1, R4 e R6).

- `search_document`: o texto buscavel de uma mensagem (`messages.search_text`): o `body`
  sem os simbolos de formatacao (`strip_markdown`, SPEC-032), sem acento e sem caixa
  (`normalize_search_text`, a mesma de Solicitacoes), com tudo o que nao e letra nem numero
  trocado por um espaco e sem espacos repetidos (R1). O texto buscado passa pela mesma
  funcao, para os dois lados lerem igual.
- `text_query`: a consulta de texto do PostgreSQL (`to_tsquery('simple', ...)`): cada
  palavra vira `palavra:*` (comeco da palavra), ligadas por `<->` (frase, na ordem e lado a
  lado). As palavras so tem letras e numeros: nada do que a pessoa digita vira operador.
- `validate_search_query`: `q` com pelo menos 2 letras ou numeros depois da normalizacao;
  sem `q`, ao menos um filtro (R4; plano, N8).
- `build_excerpt`: o trecho de ate 160 caracteres em torno da primeira ocorrencia, no texto
  sem formatacao e com o acento e a caixa como foram escritos (R6).
- `encode_people_cursor` e `decode_people_cursor`: o cursor `(nome normalizado, id)` da
  lista de pessoas do filtro (R5).

Puro: sem banco, sem HTTP e sem dependencia. A SPEC-039 (busca de tarefas) depende das
mesmas regras de texto (plano, "Dependencias").
"""

from __future__ import annotations

import base64
import binascii
import json
import re
import unicodedata
from dataclasses import dataclass

from chat_api.domain.markdown import strip_markdown
from chat_api.domain.search_text import normalize_search_text

MIN_QUERY_CHARS = 2
EXCERPT_MAX_LENGTH = 160
# Quantos caracteres antes da ocorrencia o trecho mostra, quando a mensagem e longa.
EXCERPT_CONTEXT_BEFORE = 40
ELLIPSIS = "\u2026"

_SPACES = re.compile(r"\s+")


class InvalidSearchQueryError(ValueError):
    """Busca recusada (HTTP 400 `VALIDATION_ERROR`), com o campo que a recusou."""

    def __init__(self, field: str) -> None:
        super().__init__(field)
        self.field = field


@dataclass(frozen=True, slots=True)
class SearchText:
    """O texto buscado ja normalizado: as palavras e as consultas de texto do PostgreSQL.

    `ts_query` e a frase (`a:* <-> b:*`), a regra da busca. `all_words_query` (`a:* &
    b:*`) e a mesma condicao sem a ordem: o indice GIN a responde sem reler o texto, e a
    frase so e conferida depois, nos candidatos (pesquisa R7). Com uma palavra, as duas
    sao iguais.
    """

    words: tuple[str, ...]
    ts_query: str
    all_words_query: str

    @property
    def is_phrase(self) -> bool:
        return len(self.words) > 1


def _fold_char(char: str) -> str:
    """Um caractere sem acento e sem caixa; o que nao e letra nem numero vira espaco."""

    folded = normalize_search_text(char)
    return "".join(c if c.isalnum() else " " for c in folded)


def _fold(text: str) -> str:
    return "".join(_fold_char(char) for char in unicodedata.normalize("NFC", text))


def search_document(body: str | None) -> str | None:
    """O `search_text` da mensagem; `None` quando ela nao tem texto.

    A mensagem so de simbolos fica com o texto vazio: continua achavel pelos filtros, mas
    por nenhuma palavra.
    """

    if body is None:
        return None
    return " ".join(_fold(strip_markdown(body)).split())


def text_query(q: str) -> SearchText | None:
    """As palavras de `q` e a consulta por comeco de palavra, em frase; `None` quando `q`
    nao tem pelo menos 2 letras ou numeros."""

    words = tuple(" ".join(_fold(q).split()).split())
    if sum(len(word) for word in words) < MIN_QUERY_CHARS:
        return None
    prefixes = [f"{word}:*" for word in words]
    return SearchText(
        words=words,
        ts_query=" <-> ".join(prefixes),
        all_words_query=" & ".join(prefixes),
    )


def validate_search_query(q: str | None, *, has_filters: bool) -> SearchText | None:
    """Confere `q` e os filtros: devolve o texto normalizado, ou `None` se a busca e so por
    filtros. Recusa com `InvalidSearchQueryError("q")` a busca sem `q` nem filtro e o `q`
    de uma letra so ou so de simbolos (plano, N8)."""

    if q is None:
        if not has_filters:
            raise InvalidSearchQueryError("q")
        return None
    search = text_query(q)
    if search is None:
        raise InvalidSearchQueryError("q")
    return search


def build_excerpt(body: str | None, words: tuple[str, ...] | None) -> str:
    """Trecho de ate 160 caracteres do texto sem formatacao, com os espacos juntados.

    Com `words`, comeca um pouco antes da primeira ocorrencia da frase (cada palavra pelo
    comeco, como a consulta); sem `words`, ou sem a ocorrencia, e o comeco da mensagem. As
    pontas cortadas levam reticencias. Nao marca a ocorrencia.
    """

    plain = _SPACES.sub(" ", strip_markdown(body or "")).strip()
    if len(plain) <= EXCERPT_MAX_LENGTH:
        return plain
    start = _first_match(plain, words) if words else None
    if start is None:
        return plain[: EXCERPT_MAX_LENGTH - 1].rstrip() + ELLIPSIS
    begin = max(0, start - EXCERPT_CONTEXT_BEFORE)
    if begin == 0:
        return plain[: EXCERPT_MAX_LENGTH - 1].rstrip() + ELLIPSIS
    if len(plain) - begin <= EXCERPT_MAX_LENGTH - 1:
        # O fim da mensagem cabe: so a ponta do comeco e cortada.
        begin = len(plain) - (EXCERPT_MAX_LENGTH - 1)
        return ELLIPSIS + plain[begin:].lstrip()
    window = plain[begin : begin + EXCERPT_MAX_LENGTH - 2]
    return ELLIPSIS + window.strip() + ELLIPSIS


def _first_match(plain: str, words: tuple[str, ...]) -> int | None:
    """Posicao, no texto original, da primeira ocorrencia da frase no texto normalizado.

    Cada caractere original e normalizado sozinho, com o mapa de posicoes, para o indice
    achado voltar ao texto como foi escrito (R6).
    """

    folded: list[str] = []
    positions: list[int] = []
    for index, char in enumerate(plain):
        piece = _fold_char(char)
        folded.append(piece)
        positions.extend([index] * len(piece))
    pattern = r"(?<!\S)" + r"\S*\s+".join(re.escape(word) for word in words)
    found = re.search(pattern, "".join(folded))
    if found is None:
        return None
    return positions[found.start()]


def encode_people_cursor(name_key: str, user_id: str, limit: int) -> str:
    payload = json.dumps({"n": name_key, "i": user_id, "l": limit}, separators=(",", ":"))
    return base64.urlsafe_b64encode(payload.encode()).decode().rstrip("=")


def decode_people_cursor(cursor: str, limit: int) -> tuple[str, str] | None:
    """O cursor `(nome normalizado, id)`; `None` quando malformado ou de outro `limit`."""

    try:
        raw = base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4))
        data = json.loads(raw)
        name_key, user_id, cursor_limit = data["n"], data["i"], data["l"]
    except (binascii.Error, ValueError, KeyError, TypeError, UnicodeDecodeError):
        return None
    if not isinstance(name_key, str) or not isinstance(user_id, str) or cursor_limit != limit:
        return None
    return name_key, user_id


def people_sort_key(name: str | None, user_id: str) -> tuple[str, str]:
    """Ordem da lista de pessoas: o nome sem acento e sem caixa, depois o id."""

    return normalize_search_text(name or ""), user_id
