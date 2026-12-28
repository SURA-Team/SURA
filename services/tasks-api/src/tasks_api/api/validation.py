"""Validacao estrita da entrada HTTP (ADR-011).

Campo desconhecido no corpo e parametro desconhecido ou repetido na consulta sao recusados
com HTTP 400 `VALIDATION_ERROR`, que pode apontar o campo, mas nunca devolve o valor.
Copiado do chat-api, que segue o desenho do users-api.
"""

from __future__ import annotations

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict, ValidationError


class StrictModel(BaseModel):
    """Base das entradas do contrato: campos em camelCase e nenhum campo desconhecido."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)


class NoQuery(StrictModel):
    """Operacao sem parametros de consulta: qualquer parametro e desconhecido."""


def validate_query[ModelT: BaseModel](
    model: type[ModelT], request: Request, *, repeatable: frozenset[str] = frozenset()
) -> ModelT:
    """Valida os parametros de consulta; o repetido e recusado, em vez de valer o ultimo.

    Os nomes de `repeatable` sao os que o contrato declara como lista (`explode: true`, como
    `status` em `searchTasks`): chegam sempre como lista, mesmo com um valor so.
    """

    names = [name for name, _ in request.query_params.multi_items()]
    for name in names:
        if name not in repeatable and names.count(name) > 1:
            raise RequestValidationError(
                [{"loc": ("query", name), "msg": "Parametro repetido.", "type": "value_error"}]
            )

    params: dict[str, object] = dict(request.query_params)
    for name in repeatable & set(names):
        params[name] = request.query_params.getlist(name)
    try:
        return model.model_validate(params)
    except ValidationError as exc:
        raise RequestValidationError(_query_errors(exc)) from exc


def validate_list_query[ModelT: BaseModel](model: type[ModelT], request: Request) -> ModelT:
    """Valida parametros que o contrato permite repetir: cada um chega como lista."""

    params = {name: request.query_params.getlist(name) for name in request.query_params}
    try:
        return model.model_validate(params)
    except ValidationError as exc:
        raise RequestValidationError(_query_errors(exc)) from exc


def _query_errors(exc: ValidationError) -> list[dict[str, object]]:
    """Erros com a origem `query`, sem o valor recebido (`input`)."""

    return [
        {"loc": ("query", *error["loc"]), "msg": error["msg"], "type": error["type"]}
        for error in exc.errors()
    ]
