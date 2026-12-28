"""Erros da aplicacao do notifications-api, convertidos em HTTP por `api/errors.py`."""

from __future__ import annotations


class InvalidFieldError(Exception):
    """Campo recusado (HTTP 400 `VALIDATION_ERROR`); informa o campo, nunca o valor.

    `field` e o caminho do campo no corpo, como `events[1].params.reason` (ADR-011).
    """

    def __init__(self, field: str, reason: str | None = None) -> None:
        super().__init__(f"Campo invalido: {field}")
        self.field = field
        self.reason = reason


class DependencyUnavailableError(Exception):
    """Servico dependente indisponivel ou com resposta inesperada (HTTP 503)."""

    def __init__(self, dependency: str) -> None:
        super().__init__(f"Dependencia indisponivel: {dependency}")
        self.dependency = dependency
