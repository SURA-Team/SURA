"""Builders de resposta usados pelos servicos Python.

As funcoes deste arquivo centralizam a montagem do envelope padronizado de
sucesso e erro. Isso reduz duplicacao e deixa explicito, em um unico lugar,
qual e o contrato retornado pelos servicos do monorepo.
"""

from __future__ import annotations

from typing import Any

from sura_common.responses.api_response import ErrorResponse, SuccessResponse


def build_success_response(data: dict[str, Any]) -> SuccessResponse:
    """Cria uma resposta de sucesso no formato padrao do projeto."""

    return {
        "success": True,
        "data": data,
    }


def build_error_response(
    code: str,
    message: str,
    details: dict[str, Any] | None = None,
) -> ErrorResponse:
    """Cria uma resposta de erro no formato padrao do projeto."""

    return {
        "success": False,
        "error": {
            "code": code,
            "message": message,
            "details": details or {},
        },
    }
