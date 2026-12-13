"""Endereco devolvido pela consulta por CEP da propriedade, `lookupPropertyAddressByPostalCode`
(SPEC-005, D4; ADR-027 e DOC-058).

So logradouro, bairro, cidade e UF: o ViaCEP nao informa numero nem complemento. Nao e
gravado; serve so para preencher o formulario, e o endereco gravado e o que o colaborador
confirmar (FR-014).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class AddressLookup:
    """`PropertyAddressLookup` do contrato de Estrutura Organizacional."""

    postal_code: str
    # Logradouro e bairro vem vazios no CEP geral de cidade.
    street: str
    district: str
    city: str
    state_code: str
