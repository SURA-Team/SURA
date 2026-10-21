"""Port de contagem de colaboradores com vinculo ativo nas propriedades."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Protocol


class CollaboratorCountUnavailableError(Exception):
    """O Servico de Usuarios nao respondeu a contagem de colaboradores."""


class CollaboratorCounter(Protocol):
    """Consulta ao Servico de Usuarios, dono dos vinculos (ADR-016)."""

    def count_active_collaborators(
        self, property_ids: Sequence[str], use_cache: bool = True
    ) -> Mapping[str, int]:
        """Devolve a contagem de cada propriedade informada, em uma unica consulta.

        Com `use_cache=False`, a contagem vem do Servico de Usuarios na hora, sem ler o
        cache; o resultado novo ainda atualiza o cache. Uma decisao que bloqueia escrita,
        como a inativacao, usa esse modo: o cache serve so para a contagem exibida.

        Lanca CollaboratorCountUnavailableError quando a contagem nao pode ser obtida.
        """
        ...
