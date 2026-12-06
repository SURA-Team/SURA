"""Port dos vinculos de colaboradores de uma propriedade no Servico de Usuarios."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


class PropertyUserLinksUnavailableError(Exception):
    """O Servico de Usuarios nao respondeu a consulta dos vinculos."""


@dataclass(frozen=True, slots=True)
class PropertyUserLink:
    """Vinculo oficial vigente de um colaborador (`UserLink` do contrato de Usuarios).

    `name` e None enquanto o colaborador nao concluiu o autocadastro.
    """

    user_id: str
    email: str
    sector_id: str
    job_title_id: str
    name: str | None = None


@dataclass(frozen=True, slots=True)
class PropertyUserLinkPage:
    """Pagina de vinculos, com a paginacao calculada pelo Servico de Usuarios."""

    items: tuple[PropertyUserLink, ...]
    page: int
    page_size: int
    total_items: int
    total_pages: int


class PropertyUserLinks(Protocol):
    """Consulta a `listPropertyUserLinks`, do Servico de Usuarios (ADR-016, TASK-ORG-056).

    Os vinculos pertencem ao Servico de Usuarios; nada e replicado no banco de Estrutura
    Organizacional (ADR-001).
    """

    def list_links(
        self,
        property_id: str,
        page: int,
        page_size: int,
        sector_id: str | None = None,
        search: str | None = None,
    ) -> PropertyUserLinkPage:
        """Devolve a pagina pedida, na ordem do servico.

        `sector_id` restringe aos vinculos no setor, e `search` procura no nome, sem
        diferenciar maiusculas e acentos; o total e o dos itens filtrados (SPEC-009, D5).

        Lanca PropertyUserLinksUnavailableError quando a consulta nao pode ser feita.
        """
        ...
