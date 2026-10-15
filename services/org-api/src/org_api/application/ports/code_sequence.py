"""Port da sequencia que gera os numeros dos codigos internos."""

from __future__ import annotations

from typing import Protocol


class CodeSequence(Protocol):
    """Entrega numeros crescentes que nunca se repetem, mesmo com chamadas simultaneas.

    Um numero consumido nao volta: se o cadastro que o pediu falhar depois, o numero
    fica sem uso, e o codigo nunca e reutilizado (`RN-ORG-110`).
    """

    def next_value(self) -> int: ...
