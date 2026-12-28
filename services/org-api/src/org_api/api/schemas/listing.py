"""Parametros comuns das listagens (`sortOrder` e `pageSize`), conforme o contrato."""

from __future__ import annotations

from enum import Enum

from fastapi import Request
from fastapi.exceptions import RequestValidationError

PAGE_SIZE_MAX = 100


class SortOrder(str, Enum):
    """Sentido da ordenacao (`sortOrder`)."""

    ASC = "asc"
    DESC = "desc"


def reject_repeated_query_params(request: Request) -> None:
    """Recusa com 400 o parametro de consulta repetido, como `status=active&status=inactive`.

    Sem isso, `dict(request.query_params)` ficaria so com o ultimo valor, e o pedido de
    mais de uma situacao passaria em silencio (SPEC-019, research D2; ADR-011). O erro
    aponta so o nome do parametro, sem ecoar os valores.
    """

    seen: set[str] = set()
    for name, _value in request.query_params.multi_items():
        if name in seen:
            raise RequestValidationError(
                [{"type": "value_error", "loc": ("query", name), "msg": "repeated", "input": None}]
            )
        seen.add(name)
