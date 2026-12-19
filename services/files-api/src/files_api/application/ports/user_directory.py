"""Port da consulta de nomes no Servico de Usuarios (SPEC-001, R6)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol


class UserDirectory(Protocol):
    """Nome de cada usuario, resolvido a cada resposta e nunca guardado (ADR-001).

    O nome e dado de apoio: sem resposta do Servico de Usuarios, a consulta devolve o que
    tiver, sem levantar erro, e a operacao responde sem `uploadedByName`.
    """

    def names_by_id(self, user_ids: Sequence[str], correlation_id: str | None) -> dict[str, str]:
        """Nomes encontrados; quem nao tem nome ou nao existe fica de fora."""
        ...
