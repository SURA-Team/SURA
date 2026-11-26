"""Porta do vinculo oficial de quem faz a requisicao (SPEC-020, pesquisa D1).

O vinculo pertence ao Servico de Usuarios (ADR-016): Estrutura Organizacional o consulta
por `getUserOfficialLink`, so quando a permissao exigida veio apenas com escopo, e nao o
guarda.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


class OfficialLinkUnavailableError(Exception):
    """O Servico de Usuarios nao respondeu a consulta do vinculo (HTTP 503, fail closed)."""


@dataclass(frozen=True, slots=True)
class OfficialLink:
    """Identificadores do vinculo oficial, sem nomes e sem dados pessoais."""

    property_id: str
    sector_id: str
    job_title_id: str


class OfficialLinkReader(Protocol):
    def official_link(self, user_id: str) -> OfficialLink | None:
        """Vinculo oficial do usuario; None se ele nao tem vinculo ou nao existe.

        Lanca OfficialLinkUnavailableError quando a consulta falha.
        """
        ...
