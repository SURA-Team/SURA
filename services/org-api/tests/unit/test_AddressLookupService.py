"""Caso de uso da consulta de endereco por CEP da propriedade (SPEC-005, D4; ADR-027)."""

from __future__ import annotations

from dataclasses import dataclass, field

import pytest

from org_api.application.address_lookup_service import AddressLookupService
from org_api.application.errors import AddressNotFoundError, PermissionDeniedError
from org_api.application.ports.address_lookup import AddressProviderUnavailableError
from org_api.domain.address import AddressLookup
from org_api.domain.permissions import (
    PROPERTIES_CREATE,
    PROPERTIES_READ,
    PROPERTIES_UPDATE,
    GrantedPermission,
    Principal,
)

CEP = "80010000"
ENDERECO = AddressLookup(
    postal_code=CEP,
    street="Rua XV de Novembro",
    district="Centro",
    city="Curitiba",
    state_code="PR",
)


def _principal(*permissions: GrantedPermission) -> Principal:
    return Principal(user_id="user-1", permissions=permissions)


@dataclass
class ProvedorFalso:
    address: AddressLookup | None = ENDERECO
    unavailable: bool = False
    calls: list[tuple[str, str | None]] = field(default_factory=list)

    def find(self, postal_code: str, correlation_id: str | None) -> AddressLookup | None:
        self.calls.append((postal_code, correlation_id))
        if self.unavailable:
            raise AddressProviderUnavailableError
        return self.address


@pytest.mark.parametrize("permission", [PROPERTIES_CREATE, PROPERTIES_UPDATE])
def test_CadastroOuEdicaoBastamEARepassaACorrelacao(permission: str) -> None:
    """Cenario 6: `structures.properties.create` ou `structures.properties.update`."""

    provider = ProvedorFalso()

    address = AddressLookupService(provider).lookup(
        _principal(GrantedPermission(permission)), CEP, "corr-1"
    )

    assert address == ENDERECO
    assert provider.calls == [(CEP, "corr-1")]


def test_EnderecoNaoEncontradoEAddressNotFound() -> None:
    with pytest.raises(AddressNotFoundError):
        AddressLookupService(ProvedorFalso(address=None)).lookup(
            _principal(GrantedPermission(PROPERTIES_CREATE)), CEP
        )


def test_ProvedorIndisponivelTambemEAddressNotFound() -> None:
    # ADR-027: a consulta e uma ajuda; o colaborador preenche o endereco a mao (cenario 3).
    with pytest.raises(AddressNotFoundError):
        AddressLookupService(ProvedorFalso(unavailable=True)).lookup(
            _principal(GrantedPermission(PROPERTIES_UPDATE)), CEP
        )


@pytest.mark.parametrize(
    "principal",
    [
        _principal(GrantedPermission(PROPERTIES_READ)),
        # Permissao condicional ainda nao autoriza (fail closed, ADR-007).
        _principal(
            GrantedPermission(PROPERTIES_CREATE, scope="property"),
            GrantedPermission(PROPERTIES_UPDATE, scope="property"),
        ),
    ],
)
def test_SemCadastroNemEdicaoNaoConsultaOProvedor(principal: Principal) -> None:
    provider = ProvedorFalso()

    with pytest.raises(PermissionDeniedError) as exc:
        AddressLookupService(provider).lookup(principal, CEP)

    assert exc.value.required_permission == PROPERTIES_CREATE
    assert provider.calls == []
