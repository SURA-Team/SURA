"""Response contracts used by the auth domain."""

from __future__ import annotations

from typing import Any, TypedDict


class ErrorContent(TypedDict):
    code: str
    message: str
    details: dict[str, Any]


class SuccessResponse(TypedDict):
    success: bool
    data: dict[str, Any]


class ErrorResponse(TypedDict):
    success: bool
    error: ErrorContent
