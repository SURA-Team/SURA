"""Consulta de CEP sem cache nem limite proprio (TASK-USER-016, decisao de 2026-10-23)."""

from __future__ import annotations

from dataclasses import dataclass, field

import pytest

from users_api.application.address_lookup_service import AddressLookupService
from users_api.application.errors import AddressNotFoundError
from users_api.application.ports.address_lookup import AddressProviderUnavailableError
from users_api.domain.address import Address

ADDRESS = Address("80010000", "Rua XV de Novembro", "Centro", "Curitiba", "PR")


@dataclass
class FakeProvider:
    addresses: dict[str, Address] = field(default_factory=lambda: {"80010000": ADDRESS})
    available: bool = True
    calls: list[str] = field(default_factory=list)

    def find(self, postal_code: str) -> Address | None:
        self.calls.append(postal_code)
        if not self.available:
            raise AddressProviderUnavailableError
        return self.addresses.get(postal_code)


def test_EncontradoDevolveOEnderecoECadaConsultaChamaOProvedor() -> None:
    provider = FakeProvider()
    service = AddressLookupService(provider)

    assert service.lookup("80010000") == ADDRESS
    assert service.lookup("80010000") == ADDRESS

    # Sem cache: cada consulta vai ao provedor.
    assert provider.calls == ["80010000", "80010000"]


def test_NaoEncontradoEhAddressNotFound() -> None:
    with pytest.raises(AddressNotFoundError):
        AddressLookupService(FakeProvider()).lookup("99999999")


def test_IndisponibilidadeEhAddressNotFound() -> None:
    with pytest.raises(AddressNotFoundError):
        AddressLookupService(FakeProvider(available=False)).lookup("80010000")
