"""Representacao unica dos numeros que vem do Servico de Usuarios (SPEC-011, D3).

- valor calculado: o proprio valor, que pode ser 0;
- Usuarios fora ou lento: `None`, que a resposta leva como `null`;
- fora do alcance de quem consulta: `OMITTED`, e o campo nao vai na resposta.

Indisponivel e fora do alcance nunca viram zero nem total parcial (FR-004 e FR-009).
"""

from __future__ import annotations

from collections.abc import Callable
from enum import Enum
from typing import Any, Final

from org_api.application.ports.collaborator_aggregates import (
    AggregateOutOfReachError,
    AggregateUnavailableError,
)


class _Omitted(Enum):
    OMITTED = "omitted"


OMITTED: Final = _Omitted.OMITTED
type Omitted = _Omitted


def read_aggregate[ValueT](call: Callable[[], ValueT]) -> ValueT | None | Omitted:
    try:
        return call()
    except AggregateOutOfReachError:
        return OMITTED
    except AggregateUnavailableError:
        return None


def put_aggregate(body: dict[str, Any], name: str, value: object) -> None:
    """Escreve o campo na resposta, a nao ser que o numero esteja fora do alcance."""

    if value is not OMITTED:
        body[name] = value
