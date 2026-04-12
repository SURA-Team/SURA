from __future__ import annotations

from typing import Any

from backend.model.api_response import ErrorResponse, SuccessResponse


def build_success_response(data: dict[str, Any]) -> SuccessResponse:
    return {
        "success": True,
        "data": data,
    }


def build_error_response(
    code: str,
    message: str,
    details: dict[str, Any] | None = None,
) -> ErrorResponse:
    return {
        "success": False,
        "error": {
            "code": code,
            "message": message,
            "details": details or {},
        },
    }
