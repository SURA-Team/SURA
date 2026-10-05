"""Erros de aplicacao das operacoes de propriedade.

Cada erro corresponde a um codigo do catalogo do ADR-019 e e convertido em resposta
HTTP pela camada de API.
"""

from __future__ import annotations


class PermissionDeniedError(Exception):
    """O usuario nao possui a permissao exigida (HTTP 403, `FORBIDDEN`)."""

    def __init__(self, required_permission: str) -> None:
        super().__init__(required_permission)
        self.required_permission = required_permission


class PropertyNotFoundError(Exception):
    """Propriedade inexistente (HTTP 404, `PROPERTY_NOT_FOUND`)."""


class PropertyAlreadyExistsError(Exception):
    """CNPJ ja cadastrado em outra propriedade (HTTP 409, `PROPERTY_ALREADY_EXISTS`)."""


class InvalidStatusChangeError(Exception):
    """A edicao tentou uma mudanca de situacao que tem rota propria ou esta fora do
    escopo (HTTP 400, `VALIDATION_ERROR` no campo `status`).

    A inativacao usa `POST /properties/{id}/inactivate`, e a reativacao depende de
    decisao registrada na FEAT-ORG-001.
    """
