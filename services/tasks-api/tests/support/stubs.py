"""Dubles em memoria das dependencias do tasks-api (SPEC-035, T024).

Servico de Usuarios (`lookupUserDirectory` e `listUserDirectory`), cargos e gestor em
Estrutura Organizacional, fotos em Arquivos e a publicacao de avisos no Servico de
Notificacoes (SPEC-037). Cada duble pode ser posto fora do ar com `down = True`, que vira
`DependencyUnavailableError`, como nos clientes reais; o de Notificacoes devolve `retry`,
como o cliente comum quando o servico nao responde.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass, field

from sura_common.notifications import (
    EventPublishResult,
    NotificationEvent,
    PublishOutcome,
)

from tasks_api.application.errors import DependencyUnavailableError
from tasks_api.application.ports.job_titles import JobTitleRef
from tasks_api.application.ports.managed_units import ManagedUnitRef
from tasks_api.application.ports.organizational_manager import ManagerResolution
from tasks_api.application.ports.user_directory import DirectoryEntry, DirectoryPage


@dataclass
class FakeUsers:
    """Servico de Usuarios em memoria."""

    entries: dict[str, DirectoryEntry] = field(default_factory=dict)
    down: bool = False
    lookups: list[list[str]] = field(default_factory=list)
    listings: list[str] = field(default_factory=list)
    # (propriedade, setores) de cada `list_in_sectors` (SPEC-038).
    team_listings: list[tuple[str, tuple[str, ...]]] = field(default_factory=list)

    def put(
        self,
        user_id: str,
        status: str = "active",
        property_id: str | None = None,
        sector_id: str | None = None,
        *,
        name: str | None = None,
        photo_file_id: str | None = None,
        job_title_id: str | None = None,
    ) -> None:
        self.entries[user_id] = DirectoryEntry(
            id=user_id,
            status=status,
            name=name or f"Nome {user_id}",
            photo_file_id=photo_file_id,
            property_id=property_id,
            sector_id=sector_id,
            job_title_id=job_title_id,
        )

    def lookup(self, ids: Sequence[str], correlation_id: str | None) -> list[DirectoryEntry]:
        self.lookups.append(list(ids))
        if self.down:
            raise DependencyUnavailableError("users-api")
        return [self.entries[i] for i in dict.fromkeys(ids) if i in self.entries]

    def list_by_property(
        self,
        property_id: str,
        *,
        search: str | None,
        page: int,
        page_size: int,
        correlation_id: str | None,
    ) -> DirectoryPage:
        self.listings.append(property_id)
        if self.down:
            raise DependencyUnavailableError("users-api")
        active = sorted(
            (
                entry
                for entry in self.entries.values()
                if entry.active
                and entry.property_id == property_id
                and (search is None or _fold(search) in _fold(entry.name))
            ),
            key=lambda entry: (_fold(entry.name), entry.id),
        )
        total_pages = -(-len(active) // page_size) if active else 0
        start = (page - 1) * page_size
        return DirectoryPage(
            items=tuple(active[start : start + page_size]),
            page=page,
            page_size=page_size,
            total_items=len(active),
            total_pages=total_pages,
        )


    def list_in_sectors(
        self, property_id: str, sector_ids: Sequence[str], correlation_id: str | None
    ) -> list[DirectoryEntry]:
        self.team_listings.append((property_id, tuple(sector_ids)))
        if self.down:
            raise DependencyUnavailableError("users-api")
        wanted = set(sector_ids)
        return [
            entry
            for entry in self.entries.values()
            if entry.active and entry.property_id == property_id and entry.sector_id in wanted
        ]


@dataclass
class FakeManagedUnits:
    """Unidades do gestor em Estrutura Organizacional (`getOrganizationalManagerUnits`, SPEC-038)."""

    units: dict[str, list[ManagedUnitRef]] = field(default_factory=dict)
    down: bool = False
    calls: list[str] = field(default_factory=list)

    def give(
        self,
        manager_id: str,
        property_id: str,
        sector_id: str,
        *,
        property_name: str | None = None,
        sector_name: str | None = None,
        source: str = "property",
        only_user_id: str | None = None,
    ) -> None:
        self.units.setdefault(manager_id, []).append(
            ManagedUnitRef(
                property_id,
                property_name or f"Propriedade {property_id}",
                sector_id,
                sector_name or f"Setor {sector_id}",
                source,
                only_user_id,
            )
        )

    def units_of(self, user_id: str, correlation_id: str | None) -> tuple[ManagedUnitRef, ...]:
        self.calls.append(user_id)
        if self.down:
            raise DependencyUnavailableError("org-api")
        return tuple(self.units.get(user_id, ()))


@dataclass
class FakeJobTitles:
    """Cargos em Estrutura Organizacional: o nome e `Cargo <id>`."""

    down: bool = False
    lookups: list[list[str]] = field(default_factory=list)

    def lookup(self, ids: Sequence[str], correlation_id: str | None) -> list[JobTitleRef]:
        self.lookups.append(list(ids))
        if self.down:
            raise DependencyUnavailableError("org-api")
        return [JobTitleRef(i, f"Cargo {i}", "active") for i in dict.fromkeys(ids)]


@dataclass
class FakePhotoUrls:
    """URLs de leitura de Arquivos; `missing` simula o arquivo sem conteudo."""

    down: bool = False
    missing: set[str] = field(default_factory=set)
    # Arquivo e access token de cada pedido, na ordem em que chegaram.
    calls: list[tuple[str, str | None]] = field(default_factory=list)

    def issue_read_url(
        self, file_id: str, access_token: str | None, correlation_id: str | None
    ) -> str | None:
        self.calls.append((file_id, access_token))
        if self.down:
            raise DependencyUnavailableError("files-api")
        if file_id in self.missing:
            return None
        return f"https://arquivos.local/{file_id}?assinatura=x"


@dataclass
class FakeManagers:
    """Gestor organizacional por (propriedade, setor) ou so pela propriedade."""

    by_sector: dict[tuple[str, str], str] = field(default_factory=dict)
    by_property: dict[str, str] = field(default_factory=dict)
    down: bool = False
    # (propriedade, setor, de quem se procura o gestor) de cada consulta.
    calls: list[tuple[str, str | None, str | None]] = field(default_factory=list)

    def resolve(
        self,
        property_id: str,
        sector_id: str | None,
        user_id: str | None,
        correlation_id: str | None,
    ) -> ManagerResolution:
        self.calls.append((property_id, sector_id, user_id))
        if self.down:
            raise DependencyUnavailableError("org-api")
        primary = self.by_sector.get((property_id, sector_id or ""))
        # O principal do setor nao e gestor de si mesmo (DEC-093).
        if primary is not None and primary != user_id:
            return ManagerResolution(primary, "sector")
        if property_id in self.by_property:
            return ManagerResolution(self.by_property[property_id], "property")
        return ManagerResolution(None, None)


def _fold(value: str | None) -> str:
    """Sem acento e sem diferenca de maiusculas, como a busca do Servico de Usuarios."""

    normalized = unicodedata.normalize("NFKD", value or "")
    return "".join(c for c in normalized if not unicodedata.combining(c)).casefold()


@dataclass
class FakeNotificationPublisher:
    """`publishNotifications` em memoria: guarda os eventos aceitos, pela chave.

    A chave ja aceita volta `duplicate`, como no Servico de Notificacoes. Com `down`, todos
    voltam `retry`, e nada e guardado.
    """

    published: dict[str, NotificationEvent] = field(default_factory=dict)
    calls: int = 0
    down: bool = False

    def publish(
        self, events: Sequence[NotificationEvent], correlation_id: str | None = None
    ) -> list[EventPublishResult]:
        self.calls += 1
        if self.down:
            return [
                EventPublishResult(event.event_key, PublishOutcome.RETRY, "network_error")
                for event in events
            ]
        results = []
        for event in events:
            outcome = (
                PublishOutcome.DUPLICATE
                if event.event_key in self.published
                else PublishOutcome.ACCEPTED
            )
            self.published.setdefault(event.event_key, event)
            results.append(EventPublishResult(event.event_key, outcome))
        return results

    def of_type(self, notification_type: str) -> list[NotificationEvent]:
        return [event for event in self.published.values() if event.type == notification_type]
