"""Gerador da senha temporaria do convite (ADR-026, ADR-006)."""

from __future__ import annotations

import secrets

# Sem caracteres faceis de confundir ao digitar (0/O, 1/l/I), porque a pessoa copia a
# senha do e-mail para o aplicativo.
UPPERCASE = "ABCDEFGHJKLMNPQRSTUVWXYZ"
LOWERCASE = "abcdefghijkmnopqrstuvwxyz"
DIGITS = "23456789"
SYMBOLS = "!@#$%&*?-+="
TEMPORARY_PASSWORD_LENGTH = 16


def generate_temporary_password(length: int = TEMPORARY_PASSWORD_LENGTH) -> str:
    """Senha aleatoria com gerador criptograficamente seguro (`secrets`).

    Atende a politica do ADR-006: pelo menos 8 caracteres, ate 72 bytes (so ASCII) e as
    quatro classes, maiuscula, minuscula, numero e simbolo.
    """

    classes = (UPPERCASE, LOWERCASE, DIGITS, SYMBOLS)
    alphabet = "".join(classes)
    characters = [secrets.choice(chars) for chars in classes]
    characters += [secrets.choice(alphabet) for _ in range(length - len(classes))]
    secrets.SystemRandom().shuffle(characters)

    return "".join(characters)
