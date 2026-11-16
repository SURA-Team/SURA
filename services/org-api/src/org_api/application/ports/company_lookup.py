"""Port da consulta de empresa por CNPJ (ADR-033, TASK-ORG-054)."""

from __future__ import annotations

from typing import Protocol

from org_api.domain.company import CompanyLookup


class CompanyProviderUnavailableError(Exception):
    """O provedor nao respondeu no tempo limite, falhou, recusou por excesso de consultas ou
    esta com o circuito aberto."""


class CompanyProvider(Protocol):
    def find(self, document: str, correlation_id: str | None) -> CompanyLookup | None:
        """Empresa do CNPJ (14 digitos), ou None quando o provedor nao a encontra.

        Lanca CompanyProviderUnavailableError em timeout, falha ou circuito aberto.
        """
        ...
