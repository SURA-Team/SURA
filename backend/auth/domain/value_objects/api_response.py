"""Contratos de resposta usados pelo módulo `auth`.

Esses tipos documentam o envelope padronizado que o RF-A01 devolve em sucesso
e erro, deixando o formato explícito na tipagem.
"""

from __future__ import annotations

from typing import Any, TypedDict


class ErrorContent(TypedDict):
    """Estrutura interna do bloco de erro padronizado."""

    code: str
    message: str
    details: dict[str, Any]


class SuccessResponse(TypedDict):
    """Envelope padrão para respostas bem-sucedidas."""

    success: bool
    data: dict[str, Any]


class ErrorResponse(TypedDict):
    """Envelope padrão para respostas de falha."""

    success: bool
    error: ErrorContent
