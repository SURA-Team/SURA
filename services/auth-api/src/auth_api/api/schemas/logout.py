"""Schemas HTTP para logout."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class LogoutRequest(BaseModel):
    """Payload recebido pelo endpoint de logout."""

    refresh_token: str = Field(..., min_length=1)


class LogoutData(BaseModel):
    """Dados retornados quando o logout e concluido."""

    message: str


class LogoutSuccessResponse(BaseModel):
    """Envelope HTTP de sucesso do logout."""

    success: Literal[True]
    data: LogoutData


class LogoutErrorContent(BaseModel):
    """Conteudo padronizado de erro do logout."""

    code: str
    message: str
    details: dict[str, Any]


class LogoutErrorResponse(BaseModel):
    """Envelope HTTP de erro do logout."""

    success: Literal[False]
    error: LogoutErrorContent
