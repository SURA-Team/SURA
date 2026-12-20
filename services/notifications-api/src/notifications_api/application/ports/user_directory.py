"""Porta do diretorio de colaboradores do Servico de Usuarios (D4, passo 2, e D5).

O notifications-api nao guarda a situacao nem o nome de ninguem: consulta
`lookupUserDirectory` no despacho. Indisponivel: `DependencyUnavailableError`, e o evento
volta para a espera.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

LOOKUP_MAX_IDS = 100
INACTIVE_STATUS = "inactive"


@dataclass(frozen=True, slots=True)
class DirectoryEntry:
    """Parte de `UserDirectoryEntry` que o despacho usa: o nome e a situacao."""

    id: str
    status: str
    name: str | None = None

    @property
    def inactive(self) -> bool:
        """So `inactive` deixa de receber; as outras situacoes recebem (D5)."""

        return self.status == INACTIVE_STATUS


class UserDirectory(Protocol):
    def lookup(self, ids: Sequence[str], correlation_id: str | None) -> list[DirectoryEntry]:
        """Colaboradores em qualquer situacao; o identificador sem usuario nao volta.

        Mais de `LOOKUP_MAX_IDS` identificadores viram varias chamadas.
        """
        ...
