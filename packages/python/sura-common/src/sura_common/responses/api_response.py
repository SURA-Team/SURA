"""Contratos tipados das respostas padronizadas dos servicos Python.

Este pacote compartilhado define apenas o envelope padrao de sucesso e erro.
Ele nao deve depender de regras ou tipos especificos de um microservico.
"""

from __future__ import annotations

from typing import Any, TypedDict


class ErrorContent(TypedDict):
    """Bloco de erro retornado pela API em respostas malsucedidas."""

    code: str
    message: str
    details: dict[str, Any]


class SuccessResponse(TypedDict):
    """Envelope padrao para respostas bem-sucedidas."""

    success: bool
    data: dict[str, Any]


class ErrorResponse(TypedDict):
    """Envelope padrao para respostas de falha."""

    success: bool
    error: ErrorContent
