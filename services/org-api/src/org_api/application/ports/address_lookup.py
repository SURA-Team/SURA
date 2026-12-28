"""Port da consulta de endereco por CEP da propriedade (SPEC-005, D4; ADR-027)."""

from __future__ import annotations

from typing import Protocol

from org_api.domain.address import AddressLookup


class AddressProviderUnavailableError(Exception):
    """O provedor nao respondeu no tempo limite, falhou, recusou a consulta ou esta com o
    circuito aberto."""


class AddressProvider(Protocol):
    def find(self, postal_code: str, correlation_id: str | None) -> AddressLookup | None:
        """Endereco do CEP (8 digitos), ou None quando o provedor nao o encontra.

        Lanca AddressProviderUnavailableError em timeout, falha ou circuito aberto.
        """
        ...
