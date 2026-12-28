"""Texto buscavel da tarefa (SPEC-039, D1 e D2; data-model.md, "Dominio: texto buscavel").

A mesma regra de texto da busca do Chat (SPEC-033, R1): sem acento, sem diferenca de
maiusculas e com tudo o que nao e letra nem numero trocado por espaco. Fica copiada aqui,
e nao no `sura-common`, porque e regra de cada servico (constituicao, III e IX). A busca
encontra o comeco das palavras: "tro" encontra "Trocar", e "rocar" nao.

Funcoes puras, sem banco nem relogio. O indice do PostgreSQL usa a configuracao `simple`,
que nao tira acento nem reduz a palavra: a normalizacao e toda daqui.
"""

from __future__ import annotations

import re
import unicodedata

# Tudo o que nao e letra nem numero (o `_` tambem, porque `\w` o aceita).
_NOT_WORD = re.compile(r"[\W_]+")


def fold(text: str) -> str:
    """Texto sem acento e sem caixa: NFKD, sem as marcas combinantes, e `casefold`.

    A mesma do Servico de Usuarios (`listUserDirectory`) e do Chat (`normalize_search_text`).
    """

    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(char for char in decomposed if not unicodedata.combining(char)).casefold()


def _words(text: str) -> list[str]:
    return _NOT_WORD.sub(" ", fold(text)).split()


def search_document(title: str, description: str | None) -> str:
    """Titulo e descricao num texto so, com as palavras normalizadas e separadas por um
    espaco. A descricao ausente conta como vazia (data-model.md, `tasks.search_text`)."""

    return " ".join(_words(f"{title} {description or ''}"))


def search_terms(query: str) -> tuple[str, ...]:
    """As palavras da consulta, normalizadas como o texto gravado.

    Cada uma e procurada como comeco de palavra, e todas precisam aparecer (D1). Depois da
    normalizacao, so sobram letras e numeros: nada do que a pessoa digita vira operador do
    `tsquery`. A consulta so com simbolos nao tem palavra e nao encontra nada.
    """

    return tuple(dict.fromkeys(_words(query)))


def tsquery(terms: tuple[str, ...]) -> str:
    """`lampada:* & 204:*`: o comeco de cada palavra, ligadas por "e" (D1)."""

    return " & ".join(f"{term}:*" for term in terms)


def name_matches(name: str, search: str) -> bool:
    """Se `search` e trecho do nome, sem acento e sem caixa (`listSearchAssignees`, D7)."""

    return fold(search) in fold(name)
