"""Comparacao de nomes de setor sem diferenciar maiusculas e acentos.

Dois setores nao podem ter o mesmo nome (`RN-ORG-67`), e a comparacao ignora caixa e
acento: "Recepção", "RECEPCAO" e "recepçao" sao o mesmo nome (FEAT-ORG-003 e
`SECTOR_ALREADY_EXISTS` no contrato).
"""

from __future__ import annotations

import unicodedata


def normalize_sector_name(name: str) -> str:
    """Devolve a forma de comparacao do nome: sem acentos, em minusculas e sem espacos
    repetidos nas pontas ou entre as palavras."""

    decomposed = unicodedata.normalize("NFKD", name)
    without_accents = "".join(char for char in decomposed if not unicodedata.combining(char))

    return " ".join(without_accents.casefold().split())
