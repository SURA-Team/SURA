"""Empresa devolvida pela consulta por CNPJ, `lookupCompanyByDocument` (ADR-033, TASK-ORG-054).

So o CNPJ consultado e o nome sugerido: o endereco vem so da consulta por CEP, e o resto da
resposta do provedor, como o quadro de socios, nao sai do adaptador (ADR-033).
"""

from __future__ import annotations

from dataclasses import dataclass

# `document` de `lookupCompanyByDocument`: 14 digitos, com ou sem mascara.
COMPANY_DOCUMENT_PATTERN = r"^[0-9]{2}\.?[0-9]{3}\.?[0-9]{3}/?[0-9]{4}-?[0-9]{2}$"


@dataclass(frozen=True, slots=True)
class CompanyLookup:
    """`CompanyLookup` do contrato de Estrutura Organizacional."""

    document: str
    # Nome fantasia ou, sem ele, a razao social; None quando o provedor nao informa nenhum.
    suggested_name: str | None


def normalize_company_document(document: str) -> str:
    """CNPJ ja validado pelo `COMPANY_DOCUMENT_PATTERN`, so com os 14 digitos."""

    return document.replace(".", "").replace("/", "").replace("-", "")
