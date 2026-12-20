"""Avaliacao de uma operacao de inativacao ou de retirada (SPEC-010, D6; data-model.md).

A recusa (HTTP 409) e a consulta previa usam o mesmo valor, para o usuario ver antes de
confirmar as mesmas contagens que a operacao conferiria.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any


def impact_details(
    blocking: Mapping[str, Any], effects: Mapping[str, Any] | None = None
) -> dict[str, Any]:
    """`details` do 409: na raiz, o que impede; em `effects`, o que seria cancelado ou
    reorganizado, sem impedir. As contagens com valor zero sempre aparecem.

    Sem `effects`, a operacao nao informa efeito, como a exclusao do cargo.
    """

    details = dict(blocking)
    if effects is not None:
        details["effects"] = dict(effects)

    return details


@dataclass(frozen=True, slots=True)
class OperationImpact:
    """Se a operacao seria recusada, com que codigo e com que `details`."""

    blocked: bool
    code: str | None
    details: Mapping[str, Any]

    def __post_init__(self) -> None:
        if self.blocked != (self.code is not None):
            raise ValueError("O codigo existe se, e somente se, ha impedimento.")

    @classmethod
    def assess(
        cls,
        *,
        code: str,
        blocked: bool,
        blocking: Mapping[str, Any],
        effects: Mapping[str, Any] | None = None,
    ) -> OperationImpact:
        """Monta a avaliacao. `code` e o do 409 da operacao, guardado so quando `blocked`."""

        return cls(
            blocked=blocked,
            code=code if blocked else None,
            details=impact_details(blocking, effects),
        )
