"""Texto de busca das listagens (FEAT-ORG-007, TASK-ORG-011).

A busca por nome ignora caixa, acento e espacos repetidos, e a busca por CNPJ ignora a
mascara: "12.345.678/0001-90" e "12345678000190" encontram a mesma propriedade.
"""

from __future__ import annotations

import re
import unicodedata

# Texto formado so por digitos e pelos separadores da mascara do CNPJ.
_DOCUMENT_MASK = re.compile(r"^[\d.\-/\s]+$")


def normalize_search_text(text: str) -> str:
    """Devolve a forma de comparacao do texto: sem acentos, em minusculas e sem espacos
    repetidos nas pontas ou entre as palavras."""

    decomposed = unicodedata.normalize("NFKD", text)
    without_accents = "".join(char for char in decomposed if not unicodedata.combining(char))

    return " ".join(without_accents.casefold().split())


def document_digits(text: str) -> str | None:
    """Devolve so os digitos do texto quando ele parece um CNPJ, com ou sem mascara.

    Um texto com letras (um nome, por exemplo) devolve None, para que "Hotel 2" nao
    encontre propriedades pelo numero do CNPJ.
    """

    if not _DOCUMENT_MASK.match(text):
        return None

    digits = "".join(char for char in text if char.isdigit())

    return digits or None
