"""Normalizacao do texto de busca de Solicitacoes (SPEC-023, pesquisa R10).

A mesma do Servico de Usuarios em `listUserDirectory` (`normalize_search_text`): sem
acento e sem diferenca de maiusculas (FR-011). Fica copiada aqui, e nao no `sura-common`,
porque e uma linha de regra de cada servico e o pacote comum nao recebe regra de negocio.
"""

from __future__ import annotations

import unicodedata


def normalize_search_text(text: str) -> str:
    """Texto sem acento e sem caixa: NFKD, sem marcas combinantes e com `casefold`."""

    decomposed = unicodedata.normalize("NFKD", text)

    return "".join(char for char in decomposed if not unicodedata.combining(char)).casefold()


def matches(name: str | None, search: str) -> bool:
    """Se `search` e trecho de `name`, sem acento e sem caixa; sem nome, nunca."""

    return name is not None and normalize_search_text(search) in normalize_search_text(name)
