"""Validacao HTTP estrita do auth-api, conforme o ADR-011 (TASK-AUTH-025).

Toda falha de validacao responde HTTP 400 no envelope padrao, com `VALIDATION_ERROR`,
identificando o campo recusado e a razao, sem devolver o valor recebido. Campos
desconhecidos no corpo sao recusados pelos schemas (`StrictRequestModel`), e parametros
de consulta desconhecidos, pela rota (`StrictQueryRoute`).
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Sequence
from typing import Any

from fastapi import Depends, FastAPI, Request, status
from fastapi.dependencies.models import Dependant
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from sura_common.responses import build_error_response

VALIDATION_ERROR_CODE = "VALIDATION_ERROR"
VALIDATION_ERROR_MESSAGE = "Um ou mais campos são inválidos."
UNKNOWN_FIELD_REASON = "extra_forbidden"

_LOCATION_PREFIXES = frozenset({"body", "query", "path", "header", "cookie"})


def validation_error_response(errors: Sequence[Any]) -> JSONResponse:
    """HTTP 400 `VALIDATION_ERROR` com o campo e a razao do primeiro erro, nunca o valor.

    Somente `loc` e `type` de cada erro sao lidos; `input`, `msg` e `ctx` podem conter o
    valor recebido e sao descartados.
    """

    details: dict[str, str] = {}

    for error in errors:
        field = _field_name(error.get("loc", ()))
        reason = error.get("type")

        if field:
            details["field"] = field

        if isinstance(reason, str) and reason:
            details["reason"] = reason

        if details:
            break

    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content=jsonable_encoder(
            build_error_response(VALIDATION_ERROR_CODE, VALIDATION_ERROR_MESSAGE, details or None)
        ),
    )


async def request_validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """Handler global: substitui o HTTP 422 do FastAPI em todas as rotas do app.

    Nao registra log, porque o erro original carrega o valor recebido.
    """

    del request

    return validation_error_response(list(exc.errors()))


def register_validation_error_handler(app: FastAPI) -> None:
    """Registra no app a conversao de toda falha de validacao em HTTP 400."""

    app.add_exception_handler(RequestValidationError, request_validation_exception_handler)


def reject_unknown_query_params(request: Request) -> None:
    """Recusa parametro de consulta que a rota nao declara, antes de processar a requisicao."""

    route = request.scope.get("route")

    if not isinstance(route, APIRoute):
        return

    declared = set(_declared_query_params(route.dependant))

    for name in request.query_params:
        if name not in declared:
            raise RequestValidationError(
                [
                    {
                        "type": UNKNOWN_FIELD_REASON,
                        "loc": ("query", name),
                        "msg": "Parametro de consulta desconhecido.",
                    }
                ]
            )


class StrictQueryRoute(APIRoute):
    """Rota que recusa parametros de consulta desconhecidos (ADR-011).

    A verificacao entra como a ultima dependencia da rota: as dependencias da propria rota,
    como a que esconde operacoes internas fora do ambiente local com HTTP 404, rodam antes.
    """

    def __init__(self, path: str, endpoint: Any, **kwargs: Any) -> None:
        dependencies = list(kwargs.pop("dependencies", None) or ())
        dependencies.append(Depends(reject_unknown_query_params))
        super().__init__(path, endpoint, dependencies=dependencies, **kwargs)


def has_strict_query_validation(route: APIRoute) -> bool:
    """Informa se a rota passa pela recusa de parametros de consulta desconhecidos."""

    return any(
        dependency.dependency is reject_unknown_query_params for dependency in route.dependencies
    )


def _declared_query_params(dependant: Dependant) -> Iterator[str]:
    for param in dependant.query_params:
        yield param.alias

    for sub_dependant in dependant.dependencies:
        yield from _declared_query_params(sub_dependant)


def _field_name(location: Iterable[Any]) -> str | None:
    names = [
        part for part in location if isinstance(part, str) and part not in _LOCATION_PREFIXES
    ]

    return names[-1] if names else None
