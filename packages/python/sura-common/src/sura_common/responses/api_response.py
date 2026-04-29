"""Contratos tipados das respostas padronizadas dos servicos Python.

O RF-A01 pede retorno consistente tanto em sucesso quanto em erro. Este arquivo
define estruturas mínimas para documentar esse contrato na própria tipagem,
facilitando leitura do serviço e entendimento dos testes.
"""

from __future__ import annotations

from typing import Any, TypedDict


class ErrorContent(TypedDict):
    """Bloco de erro retornado pela API em respostas mal-sucedidas."""

    code: str
    message: str
    details: dict[str, Any]


class SuccessResponse(TypedDict):
    """Formato padronizado de sucesso.

    O conteúdo útil da operação fica em `data`, mantendo o envelope simples e
    previsível para quem consome o serviço.
    """

    success: bool
    data: dict[str, Any]


class ErrorResponse(TypedDict):
    """Formato padronizado de erro.

    O campo `error` agrupa código, mensagem e detalhes opcionais para evitar
    respostas heterogêneas entre cenários de falha.
    """

    success: bool
    error: ErrorContent
