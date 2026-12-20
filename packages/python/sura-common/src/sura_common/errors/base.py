"""Erros base para respostas e fluxos compartilhados."""

from __future__ import annotations

from typing import Any


class SuraError(Exception):
    """Erro base com codigo, mensagem segura e detalhes opcionais."""

    def __init__(
        self,
        code: str,
        message: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or {}

    def to_dict(self) -> dict[str, Any]:
        """Representa o erro no formato usado pelo envelope padronizado."""

        return {
            "code": self.code,
            "message": self.message,
            "details": self.details,
        }
