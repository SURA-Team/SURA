"""Validacao HTTP estrita do auth-api, conforme o ADR-011 (TASK-AUTH-025).

Toda falha de validacao responde HTTP 400 no envelope padrao, com `VALIDATION_ERROR`,
identificando o campo recusado, sem devolver o valor recebido. A regra de senha nao
atendida tambem aparece na mensagem (ADR-006, TASK-AUTH-017). Campos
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
UNKNOWN_FIELD_ERROR_TYPE = "extra_forbidden"
# Erro de regra de senha levantado pelos schemas: a mensagem e um texto fixo do servico
# (`password_service`), nunca o valor recebido, e pode ir para a resposta (ADR-006).
PASSWORD_RULE_ERROR_TYPE = "password_rule"
_SAFE_MESSAGE_ERROR_TYPES = frozenset({PASSWORD_RULE_ERROR_TYPE})

_LOCATION_PREFIXES = frozenset({"body", "query", "path", "header", "cookie"})
# O nome do campo pode vir do cliente (chave desconhecida); a resposta nao o reflete inteiro.
_FIELD_MAX_LENGTH = 128


def validation_error_response(errors: Sequence[Any]) -> JSONResponse:
    """HTTP 400 `VALIDATION_ERROR` com o primeiro campo recusado, nunca o valor.

    Somente `loc` de cada erro e lido; `input`, `msg` e `ctx` podem conter o valor recebido
    e sao descartados. A excecao e o `msg` dos tipos em `_SAFE_MESSAGE_ERROR_TYPES`, texto
    fixo escrito pelo proprio servico. O tipo do erro do Pydantic fica fora da resposta,
    por ser detalhe tecnico, como no contrato e nos demais servicos.
    """

    error, field = next(
        (
            (error, name)
            for error in errors
            if (name := _field_name(error.get("loc", ())))
        ),
        (None, None),
    )
    message = VALIDATION_ERROR_MESSAGE

    if error is not None and error.get("type") in _SAFE_MESSAGE_ERROR_TYPES:
        message = str(error.get("msg") or VALIDATION_ERROR_MESSAGE)

    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content=jsonable_encoder(
            build_error_response(
                VALIDATION_ERROR_CODE,
                message,
                {"field": field[:_FIELD_MAX_LENGTH]} if field else None,
            )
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
                        "type": UNKNOWN_FIELD_ERROR_TYPE,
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

        # Versoes do FastAPI como a 0.115 recriam a rota no include_router, ja com a
        # dependencia; a 0.144 nao recria, mas o pyproject aceita as duas.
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
        # O FastAPI recusa na criacao da rota um modelo de consulta opcional.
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
