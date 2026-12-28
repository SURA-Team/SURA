"""Consulta de endereco por CEP, `lookupAddressByPostalCode` (ADR-027, TASK-USER-016).

Sem cache e sem limite proprio de consultas: vale so o limite do proprio ViaCEP (decisao
de Eduardo Kipper de 2026-10-23). O ViaCEP e opcional: CEP nao encontrado, tempo limite,
falha, falta de internet ou circuito aberto respondem `ADDRESS_NOT_FOUND`, e o cliente so
nao preenche o endereco automaticamente, sem bloquear o cadastro (ADR-027).
"""

from __future__ import annotations

from users_api.application.errors import AddressNotFoundError
from users_api.application.ports.address_lookup import (
    AddressProvider,
    AddressProviderUnavailableError,
)
from users_api.domain.address import Address


class AddressLookupService:
    def __init__(self, provider: AddressProvider) -> None:
        self._provider = provider

    def lookup(self, postal_code: str) -> Address:
        """Endereco do CEP (8 digitos, ja validado). Sem endereco: AddressNotFoundError."""

        try:
            address = self._provider.find(postal_code)
        except AddressProviderUnavailableError as exc:
            # A falha ja foi registrada no log pelo provedor, sem o CEP.
            raise AddressNotFoundError from exc

        if address is None:
            raise AddressNotFoundError

        return address
