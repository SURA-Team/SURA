"""Port da consulta de endereco por CEP (ADR-027, TASK-USER-016)."""

from __future__ import annotations

from typing import Protocol

from users_api.domain.address import Address


class AddressProviderUnavailableError(Exception):
    """O provedor nao respondeu no tempo limite, falhou ou esta com o circuito aberto."""


class AddressProvider(Protocol):
    def find(self, postal_code: str) -> Address | None:
        """Endereco do CEP (8 digitos), ou None quando o provedor nao o encontra.

        Lanca AddressProviderUnavailableError em timeout, falha ou circuito aberto.
        """
        ...
