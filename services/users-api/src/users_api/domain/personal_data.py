"""Dados pessoais de outro usuario: quem os ve completos e as mascaras (ADR-055, SPEC-015).

Regra unica da lista, do detalhe e da inativacao. O dado fora do formato esperado nao tem
mascara: a funcao devolve nulo, e o campo mascarado e omitido, sem adivinhar o formato.
"""

from __future__ import annotations

import re

from users_api.domain.permissions import PERSONAL_DATA_READ, Principal

_CPF = re.compile(r"[0-9]{3}([0-9]{3})([0-9]{3})[0-9]{2}")
# DDD, 4 (fixo) ou 5 (celular) digitos ocultos e os 4 ultimos (SPEC-021).
_PHONE = re.compile(r"([0-9]{2})([0-9]{4,5})([0-9]{4})")


def can_see_full_data(principal: Principal, user_id: str) -> bool:
    """Quem tem `users.personalData.read`, que nao aceita escopo, e a propria pessoa."""

    return principal.has_unrestricted(PERSONAL_DATA_READ) or principal.user_id == user_id


def mask_cpf(cpf: str | None) -> str | None:
    """`***.982.247-**`: do 4o ao 9o digito visiveis."""

    match = _CPF.fullmatch(cpf or "")
    return f"***.{match[1]}.{match[2]}-**" if match else None


def mask_email(email: str | None) -> str | None:
    """`a***@exemplo.com`: sempre tres asteriscos, para nao revelar o tamanho do nome."""

    name, _, domain = (email or "").rpartition("@")
    return f"{name[0]}***@{domain}" if name and domain else None


def mask_phone(phone: str | None) -> str | None:
    """Celular `(41) *****-8888` e fixo `(41) ****-8888`."""

    match = _PHONE.fullmatch(phone or "")
    return f"({match[1]}) {'*' * len(match[2])}-{match[3]}" if match else None
