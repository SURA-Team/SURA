"""Gerador da senha temporaria do convite (ADR-026, ADR-006, TASK-AUTH-042)."""

from __future__ import annotations

import secrets

# Sem caracteres faceis de confundir ao digitar (0/O, 1/l/I), porque a pessoa copia a
# senha do e-mail para o aplicativo.
UPPERCASE = "ABCDEFGHJKLMNPQRSTUVWXYZ"
LOWERCASE = "abcdefghijkmnopqrstuvwxyz"
DIGITS = "23456789"
# O hifen e o unico simbolo: separa os blocos e e facil de ler e de digitar.
SYMBOLS = "-"

# Formato `Kmpt-4829`: 9 caracteres em dois blocos, com cerca de 30 bits de
# aleatoriedade. A senha vale so 24 horas e deixa de valer na primeira troca (ADR-026).
TEMPORARY_PASSWORD_LENGTH = 9


def generate_temporary_password() -> str:
    """Senha aleatoria com gerador criptograficamente seguro (`secrets`).

    Atende a politica do ADR-006: pelo menos 8 caracteres, ate 72 bytes (so ASCII) e as
    quatro classes, maiuscula, minuscula, numero e simbolo (o hifen).
    """

    word = secrets.choice(UPPERCASE) + _pick(LOWERCASE, 3)
    number = _pick(DIGITS, 4)

    return f"{word}{SYMBOLS}{number}"


def _pick(chars: str, count: int) -> str:
    return "".join(secrets.choice(chars) for _ in range(count))
