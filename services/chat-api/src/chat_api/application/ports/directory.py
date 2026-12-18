"""Portas das consultas a outros servicos usadas para mostrar e validar colaboradores.

O Chat nao guarda nome, foto, cargo nem propriedade (pesquisa da SPEC-022, R4): consulta
Usuarios (`listUserDirectory` e `lookupUserDirectory`), Estrutura Organizacional
(`lookupPropertiesByIds` e `lookupJobTitlesByIds`) e Arquivos (`issueFileReadUrl`).
Cada consulta por identificador vai de 1 a 100 identificadores.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

LOOKUP_MAX_IDS = 100


@dataclass(frozen=True, slots=True)
class DirectoryEntry:
    """`UserDirectoryEntry` do contrato de Usuarios: nunca e-mail, telefone ou CPF."""

    id: str
    status: str
    name: str | None = None
    photo_file_id: str | None = None
    property_id: str | None = None
    job_title_id: str | None = None
    # Codigos `chat.*` sem escopo (`chatPermissions`, SPEC-023, ADR-045); vazio se ausente.
    chat_permissions: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class DirectoryPage:
    items: tuple[DirectoryEntry, ...]
    page: int
    page_size: int
    total_items: int
    total_pages: int


@dataclass(frozen=True, slots=True)
class StructureRef:
    """Propriedade ou cargo devolvido por Estrutura Organizacional, em qualquer situacao."""

    id: str
    name: str
    status: str
    # So nas propriedades: `headquarters` ou `hotel` (`PropertyType`, SPEC-023, R10).
    type: str | None = None


class UserDirectory(Protocol):
    """Diretorio de colaboradores do Servico de Usuarios. Indisponivel: HTTP 503."""

    def list_active(
        self,
        *,
        search: str | None,
        page: int,
        page_size: int,
        correlation_id: str | None,
        exclude_chat_permission: str | None = None,
    ) -> DirectoryPage:
        """`exclude_chat_permission` tira, antes da paginacao, quem tem o codigo `chat.*`
        sem escopo (SPEC-023, R9)."""
        ...

    def lookup(self, ids: Sequence[str], correlation_id: str | None) -> list[DirectoryEntry]: ...


class StructureLookup(Protocol):
    """Nomes e situacao de propriedades e cargos em Estrutura Organizacional."""

    def lookup_properties(
        self, ids: Sequence[str], correlation_id: str | None
    ) -> list[StructureRef]: ...

    def lookup_job_titles(
        self, ids: Sequence[str], correlation_id: str | None
    ) -> list[StructureRef]: ...


class FileReadUrls(Protocol):
    """URL assinada de leitura da foto no Servico de Arquivos (ADR-015)."""

    def issue_read_url(
        self, file_id: str, access_token: str | None, correlation_id: str | None
    ) -> str | None:
        """None quando o arquivo nao tem conteudo a servir (404 ou 409 no contrato)."""
        ...
