"""Empresa devolvida pela consulta por CNPJ, `lookupCompanyByDocument` (ADR-033, TASK-ORG-054).

So o CNPJ consultado e o nome sugerido: o endereco vem so da consulta por CEP, e o resto da
resposta do provedor, como o quadro de socios, nao sai do adaptador (ADR-033).

A validacao e a normalizacao do CNPJ consultado sao as do cadastro, no schema HTTP, com o
`sura_common.formats` (SPEC-021, pesquisa D7).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CompanyLookup:
    """`CompanyLookup` do contrato de Estrutura Organizacional."""

    document: str
    # Nome fantasia ou, sem ele, a razao social; None quando o provedor nao informa nenhum.
    suggested_name: str | None
