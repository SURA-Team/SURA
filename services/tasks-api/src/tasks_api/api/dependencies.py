"""Dependencias FastAPI do tasks-api.

Por enquanto so o identificador de correlacao; o usuario autenticado, as permissoes e os
servicos de aplicacao entram nas fases seguintes da SPEC-035.
"""

from __future__ import annotations

from fastapi import Request
from sura_common.tracing import CORRELATION_ID_HEADER, get_or_create_correlation_id

CORRELATION_ID_STATE = "correlation_id"


def get_correlation_id(request: Request) -> str:
    """Identificador de correlacao da requisicao.

    Usa o `X-Correlation-ID` recebido quando valido; senao, gera um novo. O valor fica na
    requisicao, para os logs, as dependencias e a resposta usarem o mesmo.
    """

    correlation_id = getattr(request.state, CORRELATION_ID_STATE, None)
    if correlation_id is None:
        correlation_id = get_or_create_correlation_id(request.headers.get(CORRELATION_ID_HEADER))
        setattr(request.state, CORRELATION_ID_STATE, correlation_id)

    return correlation_id
