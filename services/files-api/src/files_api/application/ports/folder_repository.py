"""Port de persistencia das pastas, concessoes, acessos de emergencia e historico (SPEC-002).

O historico funcional (ADR-029) e gravado pelo proprio repositorio, na transacao da
alteracao: por isso cada operacao que muda a pasta recebe o item do historico. A
leitura do historico fica em `folder_history.py`.

Conflitos levantam os erros de `application.errors`: `FolderNameAlreadyExistsError`,
`AccessGrantAlreadyExistsError` e `EmergencyAccessAlreadyOpenError`.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from sura_common.notifications import NotificationEvent

from files_api.application.ports.visibility import VisibilityScope
from files_api.domain.access import AccessGrant
from files_api.domain.emergency_access import EmergencyAccess
from files_api.domain.file import FileRecord
from files_api.domain.folder import Folder, FolderHistoryEntry


@dataclass(frozen=True, slots=True)
class FolderListQuery:
    """Nivel da arvore: com `parent_id`, as subpastas dela; sem, o inicio de Arquivos.

    No inicio vem tambem a pasta acessivel cuja pasta-mae a pessoa nao acessa
    (`sharedWithoutParent`, `DEC-081` q1). Com `include_locked_roots`, vem ainda a
    pasta da raiz sem acesso, marcada como trancada (FR-024: o `admin` ve o nome
    para chegar ao acesso de emergencia).
    """

    scope: VisibilityScope
    parent_id: str | None
    search_text: str | None
    offset: int
    limit: int
    include_locked_roots: bool = False


@dataclass(frozen=True, slots=True)
class FolderListItem:
    folder: Folder
    shared_without_parent: bool = False
    content_locked: bool = False


@dataclass(frozen=True, slots=True)
class FolderPage:
    items: tuple[FolderListItem, ...]
    total_items: int


@dataclass(frozen=True, slots=True)
class FolderDeletion:
    """Resultado da exclusao: com conteudo, nada e removido (FR-017)."""

    deleted: bool
    has_files: bool = False
    has_subfolders: bool = False
    revoked_grants: tuple[AccessGrant, ...] = ()


@dataclass(frozen=True, slots=True)
class FileAccessModeChange:
    """Troca do modo do arquivo, aplicada numa transacao so (FR-014; decisoes M2 e M4)."""

    record: FileRecord
    added: tuple[AccessGrant, ...] = ()
    revoked: tuple[AccessGrant, ...] = ()
    history: FolderHistoryEntry | None = None


# Recebe o arquivo e as concessoes nao retiradas da pasta e do arquivo, como estao no
# banco com o arquivo bloqueado, e devolve a troca, ou `None` para nao mudar nada.
DecideAccessMode = Callable[
    [FileRecord, tuple[AccessGrant, ...], tuple[AccessGrant, ...]],
    FileAccessModeChange | None,
]


class FolderRepository(Protocol):
    def get_folder(self, folder_id: str) -> Folder | None:
        """Pasta ativa; a excluida responde como inexistente."""
        ...

    def list_subfolder_ids(self, folder_id: str) -> frozenset[str]:
        """Subpastas ativas, em qualquer nivel, sem a propria pasta: o alcance da
        emergencia aberta nela (ADR-054, item 5)."""
        ...

    def list_folders(self, query: FolderListQuery) -> FolderPage:
        """Pastas visiveis no nivel, ordenadas pelo nome sem diferenciar maiusculas."""
        ...

    def create_folder(self, folder: Folder, history: FolderHistoryEntry) -> None:
        """Grava a pasta e o historico; nome repetido levanta `FolderNameAlreadyExistsError`."""
        ...

    def rename_folder(self, folder: Folder, history: FolderHistoryEntry) -> None: ...

    def delete_folder(
        self,
        folder_id: str,
        deleted_by_id: str,
        now: datetime,
        history: FolderHistoryEntry,
    ) -> FolderDeletion:
        """Exclusao logica so da pasta vazia, com a pasta bloqueada (pesquisa, R8).

        Conta toda subpasta ativa e todo arquivo nao `removed`, inclusive os que a
        pessoa nao ve. Excluida, as concessoes vigentes da pasta sao retiradas.
        """
        ...

    def save_file_in_folder(self, record: FileRecord) -> bool:
        """Grava o arquivo novo na pasta, com ela bloqueada; `False` se ela foi excluida."""
        ...

    def list_grants(
        self,
        folder_id: str | None = None,
        file_id: str | None = None,
    ) -> tuple[AccessGrant, ...]:
        """Concessoes nao retiradas da pasta ou do arquivo, inclusive as vencidas."""
        ...

    def get_grant(self, grant_id: str) -> AccessGrant | None: ...

    def add_grant(
        self,
        grant: AccessGrant,
        history: FolderHistoryEntry | None,
        now: datetime,
    ) -> None:
        """Grava a concessao; a mesma vigente levanta `AccessGrantAlreadyExistsError`."""
        ...

    def revoke_grant(self, grant: AccessGrant, history: FolderHistoryEntry | None) -> bool:
        """Grava a retirada; `False` se ela ja estava retirada (idempotente)."""
        ...

    def change_file_access_mode(
        self,
        file_id: str,
        decide: DecideAccessMode,
    ) -> FileAccessModeChange | None:
        """Troca o modo do arquivo com ele bloqueado: grava o registro, as copias e as
        retiradas e o historico na mesma transacao. `None` se nada mudou."""
        ...

    def list_active_emergencies(
        self,
        opened_by_id: str,
        now: datetime,
    ) -> tuple[EmergencyAccess, ...]: ...

    def open_emergency(
        self,
        access: EmergencyAccess,
        notifications: Sequence[NotificationEvent] = (),
    ) -> None:
        """Grava a abertura e, na mesma transacao, os pedidos de aviso (SPEC-040, D3); com
        outra vigente da mesma pessoa na pasta, levanta `EmergencyAccessAlreadyOpenError`
        e nada e gravado."""
        ...

    def get_emergency(self, emergency_id: str) -> EmergencyAccess | None: ...

    def pending_grant_expirations(self, now: datetime) -> tuple[AccessGrant, ...]:
        """Individuais vencidas, nao retiradas e com o vencimento ainda nao auditado."""
        ...

    def pending_emergency_ends(self, now: datetime) -> tuple[EmergencyAccess, ...]: ...

    def mark_grant_expiry_recorded(self, grant_id: str, now: datetime) -> bool:
        """Marca uma unica vez; `False` se outra passagem ja marcou."""
        ...

    def mark_emergency_end_recorded(self, emergency_id: str, now: datetime) -> bool: ...
