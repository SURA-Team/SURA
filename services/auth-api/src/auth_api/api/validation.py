"""Validacao HTTP estrita do auth-api, conforme o ADR-011 (TASK-AUTH-025).

Toda falha de validacao responde HTTP 400 no envelope padrao, com `VALIDATION_ERROR`,
identificando o campo recusado e a razao, sem devolver o valor recebido. Campos
desconhecidos no corpo sao recusados pelos schemas (`StrictRequestModel`), e parametros
de consulta desconhecidos, pela rota (`StrictQueryRoute`).
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from typing import Any

from fastapi import Depends, FastAPI, Request, status
from fastapi.dependencies.models import Dependant
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from pydantic import BaseModel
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
    declared = getattr(route, "declared_query_params", None)

    if declared is None:
        return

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

        # Versoes anteriores do FastAPI recriam a rota no include_router, ja com a dependencia.
        if not any(_is_query_check(dependency) for dependency in dependencies):
            dependencies.append(Depends(reject_unknown_query_params))

        super().__init__(path, endpoint, dependencies=dependencies, **kwargs)
        self.declared_query_params = frozenset(_declared_query_params(self.dependant))


def has_strict_query_validation(route: APIRoute) -> bool:
    """Informa se a rota passa pela recusa de parametros de consulta desconhecidos."""

    return any(_is_query_check(dependency) for dependency in route.dependencies)


def _is_query_check(dependency: Any) -> bool:
    return getattr(dependency, "dependency", None) is reject_unknown_query_params


def _declared_query_params(dependant: Dependant) -> Iterator[str]:
    for param in dependant.query_params:
        annotation = param.field_info.annotation

        # Modelo Pydantic declarado como Query(): os parametros sao os campos do modelo.
        if isinstance(annotation, type) and issubclass(annotation, BaseModel):
            for name, field in annotation.model_fields.items():
                yield field.alias or name
        else:
            yield param.alias

    for sub_dependant in dependant.dependencies:
        yield from _declared_query_params(sub_dependant)


def _field_name(location: Sequence[Any]) -> str | None:
    """Campo de nivel superior recusado.

    Os elementos seguintes de `loc` podem ser indice de lista, chave de dicionario ou o
    nome do tipo de uma uniao, e nao identificam o campo.
    """

    parts = list(location)

    if parts and parts[0] in _LOCATION_PREFIXES:
        parts = parts[1:]

    if parts and isinstance(parts[0], str):
        return parts[0]

    return None
