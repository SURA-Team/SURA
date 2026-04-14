"""Builders de resposta usados pelos serviços do backend.

As funções deste arquivo centralizam a montagem do envelope padronizado de
sucesso e erro. Isso reduz duplicação e deixa explícito, em um único lugar,
qual é o contrato retornado pelo fluxo de autenticação.
"""

from __future__ import annotations

from typing import Any

from backend.auth.domain.value_objects.api_response import ErrorResponse, SuccessResponse


def build_success_response(data: dict[str, Any]) -> SuccessResponse:
    """Cria uma resposta de sucesso no formato padrão do projeto."""

    return {
        "success": True,
        "data": data,
    }


def build_error_response(
    code: str,
    message: str,
    details: dict[str, Any] | None = None,
) -> ErrorResponse:
    """Cria uma resposta de erro no formato padrão do projeto.

    `details` permanece opcional para permitir respostas enxutas quando não há
    necessidade de expor informação adicional ao consumidor do serviço.
    """

    return {
        "success": False,
        "error": {
            "code": code,
            "message": message,
            "details": details or {},
        },
    }
