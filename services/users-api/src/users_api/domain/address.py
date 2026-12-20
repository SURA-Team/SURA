"""Endereco devolvido pela consulta por CEP (ADR-027, TASK-USER-016).

So logradouro, bairro, cidade e UF: o ViaCEP nao informa numero nem complemento.
"""

from __future__ import annotations

from dataclasses import dataclass

# `postalCode` de `lookupAddressByPostalCode`: 8 digitos, com ou sem hifen.
POSTAL_CODE_PATTERN = r"^[0-9]{5}-?[0-9]{3}$"


@dataclass(frozen=True, slots=True)
class Address:
    """`AddressLookup` do contrato de Usuarios."""

    postal_code: str
    street: str
    district: str
    city: str
    state: str


def normalize_postal_code(postal_code: str) -> str:
    """CEP ja validado pelo `POSTAL_CODE_PATTERN`, so com os 8 digitos."""

    return postal_code.replace("-", "")
