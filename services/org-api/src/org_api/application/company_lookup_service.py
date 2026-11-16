"""Consulta de empresa por CNPJ, `lookupCompanyByDocument` (ADR-033, TASK-ORG-054).

Exige `structures.properties.create`, porque so serve ao cadastro de propriedade (ADR-033).
Sem cache e sem limite proprio de consultas: vale so o limite da BrasilAPI (ADR-033). A
consulta e um auxilio, e nao uma validacao (decisao DOC-061 de Eduardo Kipper de
2026-11-06): CNPJ nao encontrado, tempo limite, falha, excesso de consultas, falta de internet
ou circuito aberto respondem `COMPANY_NOT_FOUND`, e o colaborador preenche o nome a mao.
"""

from __future__ import annotations

from org_api.application.errors import CompanyNotFoundError, PermissionDeniedError
from org_api.application.ports.company_lookup import (
    CompanyProvider,
    CompanyProviderUnavailableError,
)
from org_api.domain.company import CompanyLookup
from org_api.domain.permissions import PROPERTIES_CREATE, Principal


class CompanyLookupService:
    def __init__(self, provider: CompanyProvider) -> None:
        self._provider = provider

    def lookup(
        self,
        principal: Principal,
        document: str,
        correlation_id: str | None = None,
    ) -> CompanyLookup:
        """Empresa do CNPJ (14 digitos, ja validado). Sem empresa: CompanyNotFoundError."""

        if not principal.has_unrestricted(PROPERTIES_CREATE):
            raise PermissionDeniedError(PROPERTIES_CREATE)

        try:
            company = self._provider.find(document, correlation_id)
        except CompanyProviderUnavailableError as exc:
            # A falha ja foi registrada no log pelo provedor, sem o CNPJ.
            raise CompanyNotFoundError from exc

        if company is None:
            raise CompanyNotFoundError

        return company
