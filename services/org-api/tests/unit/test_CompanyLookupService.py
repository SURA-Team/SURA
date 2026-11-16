"""Caso de uso da consulta de empresa por CNPJ (TASK-ORG-054, ADR-033)."""

from __future__ import annotations

from dataclasses import dataclass, field

import pytest

from org_api.application.company_lookup_service import CompanyLookupService
from org_api.application.errors import CompanyNotFoundError, PermissionDeniedError
from org_api.application.ports.company_lookup import CompanyProviderUnavailableError
from org_api.domain.company import CompanyLookup, normalize_company_document
from org_api.domain.permissions import (
    PROPERTIES_CREATE,
    PROPERTIES_READ,
    GrantedPermission,
    Principal,
)

CNPJ = "12345678000190"
EMPRESA = CompanyLookup(document=CNPJ, suggested_name="Hotel Exemplo")

CADASTRO = Principal(user_id="admin-1", permissions=(GrantedPermission(PROPERTIES_CREATE),))


@dataclass
class ProvedorFalso:
    company: CompanyLookup | None = EMPRESA
    unavailable: bool = False
    calls: list[tuple[str, str | None]] = field(default_factory=list)

    def find(self, document: str, correlation_id: str | None) -> CompanyLookup | None:
        self.calls.append((document, correlation_id))
        if self.unavailable:
            raise CompanyProviderUnavailableError
        return self.company


def test_DevolveAEmpresaERepassaACorrelacao() -> None:
    provider = ProvedorFalso()

    assert CompanyLookupService(provider).lookup(CADASTRO, CNPJ, "corr-1") == EMPRESA
    assert provider.calls == [(CNPJ, "corr-1")]


def test_EmpresaNaoEncontradaECompanyNotFound() -> None:
    with pytest.raises(CompanyNotFoundError):
        CompanyLookupService(ProvedorFalso(company=None)).lookup(CADASTRO, CNPJ)


def test_ProvedorIndisponivelTambemECompanyNotFound() -> None:
    # ADR-033: e um auxilio; o colaborador preenche o nome a mao.
    with pytest.raises(CompanyNotFoundError):
        CompanyLookupService(ProvedorFalso(unavailable=True)).lookup(CADASTRO, CNPJ)


@pytest.mark.parametrize(
    "principal",
    [
        Principal(user_id="leitor-1", permissions=(GrantedPermission(PROPERTIES_READ),)),
        # Permissao condicional ainda nao autoriza (fail closed, ADR-007).
        Principal(
            user_id="escopo-1",
            permissions=(GrantedPermission(PROPERTIES_CREATE, scope="property"),),
        ),
    ],
)
def test_SemPermissaoDeCadastroNaoConsultaOProvedor(principal: Principal) -> None:
    provider = ProvedorFalso()

    with pytest.raises(PermissionDeniedError) as exc:
        CompanyLookupService(provider).lookup(principal, CNPJ)

    assert exc.value.required_permission == PROPERTIES_CREATE
    assert provider.calls == []


@pytest.mark.parametrize("document", ["12.345.678/0001-90", "12345678/000190", "12345678000190"])
def test_NormalizaOCnpjComOuSemMascara(document: str) -> None:
    assert normalize_company_document(document) == CNPJ
