"""Builders de resposta usados pelos servicos legados do backend.

Este arquivo permanece enquanto o codigo pendente de `backend/auth` ainda nao
foi migrado integralmente para `services/auth-api`.
"""

from __future__ import annotations

from typing import Any

from backend.auth.domain.value_objects.api_response import ErrorResponse, SuccessResponse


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
