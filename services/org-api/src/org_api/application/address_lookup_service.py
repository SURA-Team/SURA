"""Consulta de endereco por CEP da propriedade, `lookupPropertyAddressByPostalCode`
(SPEC-005, D4; ADR-027 e DOC-058).

Exige `structures.properties.create` ou `structures.properties.update`, sem escopo: basta uma
das duas, porque a consulta serve ao cadastro e a edicao (Matriz de permissoes, secao 2).
Sem cache e sem limite proprio de consultas (ADR-027). A consulta e uma ajuda, e nao uma
validacao: CEP nao encontrado, tempo limite, falha, excesso de consultas, falta de internet
ou circuito aberto respondem `ADDRESS_NOT_FOUND`, e o colaborador preenche o endereco a mao.
"""

from __future__ import annotations

from org_api.application.errors import AddressNotFoundError, PermissionDeniedError
from org_api.application.ports.address_lookup import (
    AddressProvider,
    AddressProviderUnavailableError,
)
from org_api.domain.address import AddressLookup
from org_api.domain.permissions import PROPERTIES_CREATE, PROPERTIES_UPDATE, Principal


class AddressLookupService:
    def __init__(self, provider: AddressProvider) -> None:
        self._provider = provider

    def lookup(
        self,
        principal: Principal,
        postal_code: str,
        correlation_id: str | None = None,
    ) -> AddressLookup:
        """Endereco do CEP (8 digitos, ja validado). Sem endereco: AddressNotFoundError."""

        if not (
            principal.has_unrestricted(PROPERTIES_CREATE)
            or principal.has_unrestricted(PROPERTIES_UPDATE)
        ):
            # O 403 informa uma permissao so (ADR-019); a do cadastro, como na consulta de
            # CNPJ. Proposta registrada no PR da SPEC-005.
            raise PermissionDeniedError(PROPERTIES_CREATE)

        try:
            address = self._provider.find(postal_code, correlation_id)
        except AddressProviderUnavailableError as exc:
            # A falha ja foi registrada no log pelo provedor, sem o CEP.
            raise AddressNotFoundError from exc

        if address is None:
            raise AddressNotFoundError

        return address
